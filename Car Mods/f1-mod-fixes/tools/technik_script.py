"""Technik-Script (Quali-Modus, F-Duct, Tests) in Auto-Daten einbauen.

  py -3.11 technik_script.py --ac "E:/SteamLibrary/steamapps/common/assettocorsa" --plan ../data/technik_2018.json            (Trockenlauf)
  py -3.11 technik_script.py --ac <AC> --plan ../data/technik_2020.json --stufe 2 --apply
  py -3.11 technik_script.py --ac <AC> --plan ../data/technik_2018.json --entfernen --apply
  py -3.11 technik_script.py --ac <AC> --tc aus --auto cim_2008_bmw_sauber --apply       (nur Test T3: Traktionskontrolle schalten)
  py -3.11 technik_script.py --selbsttest

Je Auto des Plans (Ordner unter content/cars):
  - data.acd einmalig als data.acd.bak sichern (liegt kein data.acd vor, aber ein offener data-Ordner: Dateien einzeln als <datei>.bak)
  - technik.ini schreiben (Werte der gewählten Stufe), script/technik.lua als Block in script.lua einbauen:
      * Auto ohne script.lua: script.lua besteht nur aus unserem Block
      * Auto mit script.lua (auch mit dem Hook von mechanical-failures/tools/install.py): Block wird angehängt,
        eigene Markierung "-- [technik-block] BEGIN/END" und eigenes lokales Modul __technik; das Fremd-Script bleibt unverändert
      * erneutes Ausführen ersetzt den Block (idempotent)
  - car.ini: VERSION=extended-N, falls noch nicht gesetzt (Voraussetzung für Auto-Scripts, wie in install.py); alter Wert
    steht in technik.ini unter [_INSTALL] und wird beim Entfernen zurückgesetzt, wenn kein anderes Script das Auto braucht
  - data.acd wird über eine Temporärdatei neu geschrieben (os.replace). Das löst einen Hardlink: ein Team-Auto, dessen
    data.acd mit einem anderen Auto geteilt wäre, ändert das andere nicht mit.
  - Stufe ohne Wirkung (alles 0, kein F-Duct): ist das Script schon eingebaut, wird es entfernt, sonst nichts getan.

Plan-Format (data/technik_<satz>.json):
  "autos": { "<ordner>": { "team":..., "motor":..., "stufen": { "1": {"quali_ps": 20, "f_duct": {...}|true, "test_ps": 0, "nur_ki": 1, "_hinweis": ...}, "2": {...} } } }
  Fehlt für die gewählte Stufe ein Eintrag, gilt der mit der nächstkleineren Nummer; gibt es keinen, ist das Auto ohne Wirkung.
  "f_duct": true nimmt "f_duct_standard" des Plans. Flügel: "fluegel": [3, 7] fest oder "auto" (Standard): Heckflügel nach NAME
  in aero.ini, wie mechanical-failures/script/dirty_air.lua (REAR im Namen), ohne Diffusor, Boden, Monkey-Seat, Finne.
Alle PS- und Faktor-Werte der Pläne sind Schätzungen (siehe Hinweise im Plan).
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from acdini import acd_read, acd_write, get_value, section, set_value

HERE = Path(__file__).resolve().parent
LUA = HERE.parent / "script" / "technik.lua"
BEGIN = "-- [technik-block] BEGIN (von technik_script.py erzeugt, nicht von Hand ändern)"
END = "-- [technik-block] END"
BLOCK_RE = re.compile(r"\n*-- \[technik-block\] BEGIN[^\n]*\n.*?-- \[technik-block\] END[^\n]*\n?", re.S)
AUSSCHLUSS = ("DIFF", "FLOOR", "BEAM", "MONKEY", "FIN", "FRONT", "SPLITTER")   # keine Hauptheckflügel


# ---------------------------------------------------------------- Zugriff auf die Daten eines Autos
class Auto:
    """Dateien eines Autos als Name -> Bytes, aus data.acd (hat Vorrang, so lädt AC) oder offenem data-Ordner."""

    def __init__(self, cardir):
        self.dir = Path(cardir)
        self.acd = self.dir / "data.acd"
        if self.acd.is_file():
            self.modus = "acd"
            self.header, entries, self.key = acd_read(self.acd)
            self.files = {n: c for n, c in entries}
        elif (self.dir / "data").is_dir():
            self.modus = "ordner"
            self.files = {p.name: p.read_bytes() for p in sorted((self.dir / "data").iterdir()) if p.is_file() and not p.name.endswith((".bak", ".orig"))}
        else:
            raise FileNotFoundError(f"weder data.acd noch data-Ordner in {self.dir}")
        self.orig = dict(self.files)

    def finde(self, name):
        return next((n for n in self.files if n.lower() == name.lower()), None)

    def text(self, name):
        n = self.finde(name)
        return self.files[n].decode("latin1") if n else None

    def setze(self, name, text):
        self.files[self.finde(name) or name] = text.encode("latin1")

    def loesche(self, name):
        n = self.finde(name)
        if n: del self.files[n]

    def geaendert(self):
        return self.files != self.orig

    def speichern(self):
        if not self.geaendert(): return
        if self.modus == "acd":
            bak = self.dir / "data.acd.bak"
            if not bak.exists(): shutil.copy2(self.acd, bak)        # Kopie, kein Hardlink
            tmp = self.acd.with_name("data.acd.tmp")
            acd_write(tmp, self.header, [[n, c] for n, c in self.files.items()], self.key)
            os.replace(tmp, self.acd)                               # neue Datei: ein Hardlink auf die alte bleibt unberührt
        else:
            d = self.dir / "data"
            for n in set(self.orig) | set(self.files):
                if self.orig.get(n) == self.files.get(n): continue
                p = d / n
                if p.exists() and not Path(str(p) + ".bak").exists(): shutil.copy2(p, str(p) + ".bak")
                if n in self.files:
                    tmp = p.with_name(p.name + ".tmp"); tmp.write_bytes(self.files[n]); os.replace(tmp, p)
                else:
                    p.unlink()
        self.orig = dict(self.files)


# ---------------------------------------------------------------- Plan
def lade_plan(pfad):
    return json.load(open(pfad, encoding="utf-8"))


def stufe_von(auto_plan, stufe):
    """Eintrag der gewählten Stufe, sonst der nächstkleineren; None, wenn es keinen gibt."""
    nr = [int(k) for k in auto_plan.get("stufen", {}) if int(k) <= stufe]
    return auto_plan["stufen"][str(max(nr))] if nr else None


def konfig(plan, auto_plan, stufe):
    """Wirksame Einstellungen als dict (quali_ps, test_ps, nur_ki, f_duct) oder None, wenn nichts zu tun ist."""
    s = stufe_von(auto_plan, stufe)
    if not s: return None
    fd = s.get("f_duct")
    if fd is True: fd = plan.get("f_duct_standard")
    c = {"quali_ps": float(s.get("quali_ps", 0) or 0), "test_ps": float(s.get("test_ps", 0) or 0), "nur_ki": int(s.get("nur_ki", 1)),
         "f_duct": dict(fd) if fd else None, "log": bool(s.get("log"))}
    return c if (c["quali_ps"] > 0 or c["test_ps"] > 0 or c["f_duct"]) else None


def fluegel_erkennen(aero_text, regeln=None):
    """Heckflügel anhand der NAME-Einträge: [(index, name)]. Wie dirty_air.lua classifyWings, aber nur Hauptflügel."""
    out = []
    for i in range(64):
        sec = section(aero_text or "", f"WING_{i}")
        if sec is None: break
        name = get_value(aero_text, f"WING_{i}", "NAME") or ""
        u = name.upper()
        if "REAR" in u and not any(x in u for x in (regeln or AUSSCHLUSS)):
            out.append((i, name))
    return out


# ---------------------------------------------------------------- Dateiinhalte
def ini_text(cfg, fluegel, plan_name, stufe, version_vorher):
    z = [f"; technik.ini, von technik_script.py erzeugt (Plan {plan_name}, Stufe {stufe}). Alle Werte Schätzungen."]
    if cfg["quali_ps"] > 0: z += ["[QUALI_MODUS]", f"PS={cfg['quali_ps']:g}", ""]
    if cfg["test_ps"] > 0 or cfg.get("log"):      # LOG=1: Diagnosezeilen alle 2 s (Tests T1 und T4)
        z += ["[TEST]", f"EXTRA_PS={cfg['test_ps']:g}", f"NUR_KI={cfg['nur_ki']}", f"LOG={1 if cfg.get('log') else 0}", ""]
    fd = cfg["f_duct"]
    if fd:
        z += ["[F_DUCT]", "WINGS=" + ",".join(str(i) for i in fluegel), f"CD_FAKTOR={fd['cd_faktor']}", f"CL_FAKTOR={fd['cl_faktor']}",
              f"MIN_KMH={fd.get('min_kmh', 200)}", f"GAS_MIN={fd.get('gas_min', 0.95)}", f"LENK_MAX={fd.get('lenk_max', 15)}", ""]
    z += ["[_INSTALL]", f"VERSION_VORHER={version_vorher or ''}"]
    return "\r\n".join(z) + "\r\n"


def bundle():
    src = LUA.read_text(encoding="utf-8")
    assert "[technik-block]" not in src, "technik.lua enthält eine Block-Markierung"
    return (f"{BEGIN}\ndo\n  local __technik = (function()\n{src.rstrip()}\n  end)()\n"
            "  local __u, __r = script.update, script.reset\n"
            "  function script.update(dt)\n    if __u then __u(dt) end\n    __technik.update(dt)\n  end\n"
            "  function script.reset()\n    if __r then __r() end\n    __technik.reset()\n  end\n"
            f"end\n{END}\n")


def block_entfernen(text):
    return BLOCK_RE.sub("\n", text).rstrip() if BLOCK_RE.search(text) else text


def script_mit_block(text):
    basis = block_entfernen(text or "").rstrip("\r\n ")
    block = bundle().encode("utf-8").decode("latin1")
    return (basis + "\n\n" if basis else "") + block


# ---------------------------------------------------------------- Einbauen und Entfernen
def einbauen(auto, cfg, plan_name, stufe, auto_plan):
    """Ändert die Dateien im Speicher, gibt eine Beschreibung zurück."""
    fd = cfg["f_duct"]
    fluegel, fl_info = [], ""
    if fd:
        fest = fd.get("fluegel", "auto")
        if fest == "auto":
            erk = fluegel_erkennen(auto.text("aero.ini"), fd.get("ausschliessen"))
            fluegel = [i for i, _ in erk]
            fl_info = " Flügel (nach NAME): " + (", ".join(f"{i}={n}" for i, n in erk) or "KEINE gefunden")
        else:
            fluegel = [int(x) for x in fest]; fl_info = f" Flügel (Plan): {fluegel}"
        if not fluegel:
            return None, "F-Duct: keine Heckflügel gefunden (aero.ini ohne NAME?), Flügel im Plan angeben" + fl_info
        if "cd_faktor" not in fd or "cl_faktor" not in fd:
            return None, "F-Duct: cd_faktor/cl_faktor fehlen im Plan"
        # dirty_air.lua (mechanical-failures) setzt setWingGain jeden Frame und würde den F-Duct überschreiben
        if "[mechanical-failures]" in (auto.text("script.lua") or "") or auto.finde("failures.ini") is not None:
            return None, "F-Duct nicht eingebaut: Auto trägt den mechanical-failures-Hook (Dirty Air steuert dieselben Flügel)"
    car_ini = auto.text("car.ini") or ""
    ver = get_value(car_ini, "HEADER", "VERSION")
    vorher = None
    alt = auto.text("technik.ini")
    if alt:
        m = re.search(r"VERSION_VORHER=([^\r\n]*)", alt)
        vorher = m.group(1) if m else None
    if ver is not None and not ver.lower().startswith("extended"):
        vorher = ver
        auto.setze("car.ini", set_value(car_ini, "HEADER", "VERSION", "extended-" + re.search(r"\d+", ver).group(0) if re.search(r"\d", ver) else "extended-1")[0])
    elif ver is None:
        return None, "car.ini ohne [HEADER] VERSION, Auto übersprungen"
    auto.setze("technik.ini", ini_text(cfg, fluegel, plan_name, stufe, vorher))
    auto.setze("script.lua", script_mit_block(auto.text("script.lua")))
    teile = []
    if cfg["quali_ps"] > 0: teile.append(f"Quali +{cfg['quali_ps']:g} PS")
    if cfg["test_ps"] > 0: teile.append(f"Test +{cfg['test_ps']:g} PS (nur KI={cfg['nur_ki']})")
    if fd: teile.append(f"F-Duct CD x{fd['cd_faktor']} CL x{fd['cl_faktor']}")
    return True, ", ".join(teile) + fl_info + (f", VERSION {vorher} -> extended" if vorher else "")


def entfernen(auto):
    """Nimmt Block und technik.ini heraus. True, wenn etwas geändert wurde."""
    ini = auto.text("technik.ini")
    skript = auto.text("script.lua")
    if ini is None and (skript is None or not BLOCK_RE.search(skript)): return False
    rest = None
    if skript is not None:
        rest = block_entfernen(skript)
        if rest.strip() == "": auto.loesche("script.lua"); rest = None
        else: auto.setze("script.lua", rest.rstrip("\n") + "\n")
    auto.loesche("technik.ini")
    m = re.search(r"VERSION_VORHER=([^\r\n]*)", ini or "")
    if m and m.group(1) and rest is None and auto.finde("failures.ini") is None:     # kein anderes Script mehr: VERSION zurück
        auto.setze("car.ini", set_value(auto.text("car.ini"), "HEADER", "VERSION", m.group(1))[0])
    return True


# ---------------------------------------------------------------- Plan abarbeiten
def lauf(ac, plan, plan_name, stufe, apply, weg, ausgabe=print):
    cars = Path(ac) / "content" / "cars"
    suffix = "" if apply else "  [Trockenlauf]"
    for ordner, ap in plan["autos"].items():
        d = cars / ordner
        if not d.is_dir():
            ausgabe(f"{ordner}: Ordner fehlt"); continue
        try: auto = Auto(d)
        except FileNotFoundError as e:
            ausgabe(f"{ordner}: {e}"); continue
        cfg = None if weg else konfig(plan, ap, stufe)
        if cfg is None:
            if entfernen(auto):
                auto.speichern() if apply else None
                ausgabe(f"{ordner}: Technik-Script entfernt ({'--entfernen' if weg else 'Stufe ' + str(stufe) + ' ohne Wirkung'}){suffix}")
            else:
                ausgabe(f"{ordner}: nichts zu tun (Stufe {stufe})")
            continue
        ok, info = einbauen(auto, cfg, plan_name, stufe, ap)
        if ok is None:
            ausgabe(f"{ordner}: {info}"); continue
        if not auto.geaendert():
            ausgabe(f"{ordner}: schon aktuell ({info})"); continue
        if apply: auto.speichern()
        ausgabe(f"{ordner}: {info}{suffix}")


# ---------------------------------------------------------------- Test T3: Traktionskontrolle
def tc_schalten(cardir, an, apply, ausgabe=print):
    auto = Auto(cardir)
    text = auto.text("electronics.ini")
    if text is None or section(text, "TRACTION_CONTROL") is None:
        ausgabe(f"{Path(cardir).name}: electronics.ini ohne [TRACTION_CONTROL]"); return
    wert = "1" if an else "0"
    alt = (get_value(text, "TRACTION_CONTROL", "PRESENT"), get_value(text, "TRACTION_CONTROL", "ACTIVE"))
    for key in ("PRESENT", "ACTIVE"): text = set_value(text, "TRACTION_CONTROL", key, wert)[0]
    auto.setze("electronics.ini", text)
    if apply: auto.speichern()
    ausgabe(f"{Path(cardir).name}: [TRACTION_CONTROL] PRESENT/ACTIVE {alt[0]}/{alt[1]} -> {wert}/{wert}" + ("" if apply else "  [Trockenlauf]"))


# ---------------------------------------------------------------- Selbsttest
def selbsttest():
    import importlib.util
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        ac = tmp / "ac"; cars = ac / "content" / "cars"

        def baue(basis, name, script=None):
            d = basis / name; d.mkdir(parents=True)
            files = {"car.ini": "[HEADER]\r\nVERSION=2\r\n[INFO]\r\nSCREEN_NAME=x\r\n",
                     "aero.ini": "[WING_0]\r\nNAME=FRONT_WING\r\n[WING_1]\r\nNAME=REAR_WING\r\n[WING_2]\r\nNAME=REAR_DIFFUSER\r\n[WING_3]\r\nNAME=Monkey_Rear\r\n",
                     "electronics.ini": "[TRACTION_CONTROL]\r\nPRESENT=1\r\nACTIVE=1\r\n"}
            if script is not None: files["script.lua"] = script
            key = __import__("acdini").generate_key(name.lower()).encode()
            acd_write(d / "data.acd", b"", [[n, t.encode("latin1")] for n, t in files.items()], key)
            return d
        fremd = "function script.update(dt)\n  fremd = (fremd or 0) + dt\nend\n"
        a = baue(cars, "rss_test_mercedes", fremd)
        b = baue(cars, "rss_test_ferrari")            # ohne eigenes Script
        spiegel = baue(tmp / "spiegel", "rss_test_mercedes", fremd)   # gleicher Ordnername, gleicher Schlüssel
        os.remove(spiegel / "data.acd"); os.link(a / "data.acd", spiegel / "data.acd")   # Hardlink wie bei geteilten Dateien
        assert os.path.samefile(a / "data.acd", spiegel / "data.acd")
        original = (a / "data.acd").read_bytes()
        plan = {"f_duct_standard": {"cd_faktor": 0.9, "cl_faktor": 0.85},
                "autos": {"rss_test_mercedes": {"stufen": {"1": {"quali_ps": 15, "f_duct": True}, "2": {"quali_ps": 0}}},
                          "rss_test_ferrari": {"stufen": {"1": {"quali_ps": 20}}}}}
        meldungen = []
        # 1. Trockenlauf ändert nichts
        lauf(ac, plan, "test", 1, False, False, meldungen.append)
        assert (a / "data.acd").read_bytes() == original and not (a / "data.acd.bak").exists()
        # 2. Einbauen, Hardlink darf nicht durchschlagen
        lauf(ac, plan, "test", 1, True, False, meldungen.append)
        assert not os.path.samefile(a / "data.acd", spiegel / "data.acd"), "Hardlink wurde durchgeschrieben"
        assert (spiegel / "data.acd").read_bytes() == original, "Hardlink-Partner wurde verändert"
        assert (a / "data.acd.bak").read_bytes() == original
        A, B = Auto(a), Auto(b)
        sk = A.text("script.lua")
        assert sk.count("[technik-block] BEGIN") == 1 and sk.startswith(fremd.rstrip()) and "fremd = (fremd or 0)" in sk
        assert B.text("script.lua").startswith("-- [technik-block] BEGIN")
        ini = A.text("technik.ini")
        assert "PS=15" in ini and "WINGS=1\r\n" in ini and "CD_FAKTOR=0.9" in ini and "VERSION_VORHER=2" in ini, ini   # nur REAR_WING, nicht Diffusor/Monkey
        assert "extended-2" in A.text("car.ini") and "extended-2" in B.text("car.ini")
        assert "[F_DUCT]" not in B.text("technik.ini")
        try:
            from luaparser import ast
            ast.parse(sk); ast.parse(B.text("script.lua").encode("latin1").decode("utf-8"))
        except ImportError:
            print("(luaparser fehlt, Lua-Syntax nicht geprüft)")
        # 3. Idempotenz
        vorher = (a / "data.acd").read_bytes()
        n0 = len(meldungen); lauf(ac, plan, "test", 1, True, False, meldungen.append)
        assert (a / "data.acd").read_bytes() == vorher and all("aktuell" in m for m in meldungen[n0:]), meldungen[n0:]
        # 4. Koexistenz mit dem Hook von mechanical-failures/tools/install.py
        pfad = HERE.parents[1] / "Gameplay Mods" / "mechanical-failures" / "tools" / "install.py"
        if pfad.is_file():
            spec = importlib.util.spec_from_file_location("mf_install", pfad); mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)
            hook = mf.hook("local __failures = { update = function() end, reset = function() end }\n")
            A = Auto(a); A.setze("script.lua", A.text("script.lua") + hook); A.setze("failures.ini", "[GLOBAL]\r\n"); A.speichern()
            lauf(ac, plan, "test", 1, True, False, meldungen.append)
            A = Auto(a); s = A.text("script.lua")
            assert "__failures.update(dt)" in s and s.count("[technik-block] BEGIN") == 1 and s.index("__failures") < s.index("[technik-block] BEGIN")
            lauf(ac, plan, "test", 1, True, True, meldungen.append)     # --entfernen lässt den fremden Hook stehen
            A = Auto(a); s = A.text("script.lua")
            assert "technik" not in s.lower() and "__failures.update(dt)" in s and A.text("technik.ini") is None
            A.setze("script.lua", fremd); A.loesche("failures.ini"); A.speichern()
            lauf(ac, plan, "test", 1, True, False, meldungen.append)
        # 5. Stufe 2 ohne Wirkung entfernt, Ferrari (nur Stufe 1) bleibt dank "nächstkleinere Stufe"
        lauf(ac, plan, "test", 2, True, False, meldungen.append)
        A, B = Auto(a), Auto(b)
        assert A.text("technik.ini") is None and A.text("script.lua") == fremd and "extended-2" in A.text("car.ini")   # VERSION bleibt, weil failures.ini zwischendurch da war
        assert "PS=20" in B.text("technik.ini")
        # 6. Entfernen: Auto ohne eigenes Script bekommt script.lua nicht zurück
        lauf(ac, plan, "test", 1, True, True, meldungen.append)
        B = Auto(b)
        assert B.finde("script.lua") is None and B.finde("technik.ini") is None and "VERSION=2" in B.text("car.ini")
        assert (spiegel / "data.acd").read_bytes() == original
        # 7. Traktionskontrolle
        tc_schalten(a, False, True, meldungen.append)
        assert "PRESENT=0" in Auto(a).text("electronics.ini") and "ACTIVE=0" in Auto(a).text("electronics.ini")
        tc_schalten(a, True, True, meldungen.append)
        assert "ACTIVE=1" in Auto(a).text("electronics.ini")
        # 8. offener data-Ordner
        o = cars / "rss_test_offen"; (o / "data").mkdir(parents=True)
        (o / "data" / "car.ini").write_text("[HEADER]\nVERSION=2\n"); (o / "data" / "aero.ini").write_text("[WING_0]\nNAME=REAR_WING\n")
        lauf(ac, {"autos": {"rss_test_offen": {"stufen": {"1": {"quali_ps": 5}}}}}, "test", 1, True, False, meldungen.append)
        assert (o / "data" / "technik.ini").is_file() and (o / "data" / "car.ini.bak").is_file() and "extended-2" in (o / "data" / "car.ini").read_text()
        lauf(ac, {"autos": {"rss_test_offen": {"stufen": {"1": {"quali_ps": 5}}}}}, "test", 1, True, True, meldungen.append)
        assert not (o / "data" / "technik.ini").exists() and not (o / "data" / "script.lua").exists()
        print("\n".join(meldungen))
    print("Selbsttest bestanden")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ac"); ap.add_argument("--plan"); ap.add_argument("--stufe", type=int, default=1)
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--entfernen", action="store_true")
    ap.add_argument("--tc", choices=["an", "aus"]); ap.add_argument("--auto", help="Auto-Ordner für --tc")
    ap.add_argument("--selbsttest", action="store_true")
    a = ap.parse_args()
    if a.selbsttest: return selbsttest()
    if not a.ac: ap.error("--ac fehlt")
    if a.tc:
        if not a.auto: ap.error("--tc braucht --auto <Ordner>")
        return tc_schalten(Path(a.ac) / "content" / "cars" / a.auto, a.tc == "an", a.apply)
    if not a.plan: ap.error("--plan fehlt")
    plan = lade_plan(a.plan)
    lauf(a.ac, plan, Path(a.plan).stem, a.stufe, a.apply, a.entfernen)


if __name__ == "__main__":
    main()
