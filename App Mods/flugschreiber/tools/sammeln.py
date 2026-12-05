"""Testdaten einsammeln und ins Repo legen, damit sie ausgewertet werden können.

  py -3.11 sammeln.py --name "T1 Stufe 1" [--notiz "KI-Autos wirkten schneller"] [--push]
  py -3.11 sammeln.py --name "Regen mit RARE" --ac <AC> --doku "<Dokumente>\\Assetto Corsa"

Was eingesammelt wird (nur Neues, was noch in keinem Ordner unter Testlogs/ liegt):
- Flugschreiber-Dateien aus Dokumente\\Assetto Corsa\\logs\\flugschreiber (.jsonl und _csplog.txt)
- Rohtelemetrie (_tel.csv, auch in Teildateien) je Session zusammengefügt und gepackt als _tel.csv.gz; über
  45 MB gepackt bleibt sie lokal liegen (--telemetrie-immer nimmt sie trotzdem mit)
- die markierten Zeilen des aktuellen CSP-Logs ([technik], [reliability], [flugschreiber], Zeilen mit "error")
- out\\race_out.json (Ergebnis der letzten Session, wie AC es schreibt), wenn es sich geändert hat
- zustand.md: was im Spielordner installiert ist (Apps, RARE-Version, je Auto der Session: Gewicht, erweiterte
  Physik, Sicherung vorhanden, Technik-Script und dessen technik.ini)
- auswertung.md: Ergebnis von auswerten.py

Ziel: Testlogs/<Datum_Uhrzeit>_<name>/ im Repo. Mit --push wird der Ordner committet und gepusht.
Der Pfad des Benutzerordners wird durch <nutzer> ersetzt, der Name des Spielers durch "Spieler" (--namen-behalten
lässt ihn stehen). Im Spielordner wird nichts geändert.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ZIEL = REPO / "Testlogs"
AC_STANDARD = r"E:\SteamLibrary\steamapps\common\assettocorsa"
TEL_GRENZE_MB = 45   # GitHub warnt ab 50 MB je Datei, bei 100 MB ist Schluss
TAGS = ("[technik]", "[reliability]", "[flugschreiber]", "[failures]", "[dirty")
sys.path.insert(0, str(REPO / "Car Mods" / "f1-mod-fixes" / "tools"))


def dokumente():
    """Ordner 'Assetto Corsa' unter Dokumente finden, auch wenn Dokumente nach OneDrive umgeleitet ist."""
    kandidaten = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            kandidaten.append(Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0])))
    except Exception:
        pass
    home = Path.home()
    kandidaten += [home / "Documents", home / "Dokumente", home / "OneDrive" / "Documents", home / "OneDrive" / "Dokumente"]
    for k in kandidaten:
        if (k / "Assetto Corsa" / "logs").is_dir():
            return k / "Assetto Corsa"
    return None


def saeubern(text):
    home = str(Path.home())
    for form in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}:
        if len(form) > 3:
            text = re.sub(re.escape(form), "<nutzer>", text, flags=re.I)
    return text


def spieler_ersetzen(text):
    aus = []
    for zeile in text.splitlines():
        if zeile.startswith('{"e":"auto"') and '"ki":false' in zeile:
            zeile = re.sub(r'"fahrer":"(?:[^"\\]|\\.)*"', '"fahrer":"Spieler"', zeile)
        aus.append(zeile)
    return "\n".join(aus) + "\n"


def schon_da():
    namen, hashes = set(), set()
    if ZIEL.is_dir():
        for p in ZIEL.rglob("*"):
            if p.is_file():
                namen.add(p.name)
                if p.name == "race_out.json":
                    hashes.add(hashlib.sha1(p.read_bytes()).hexdigest())
    return namen, hashes


def zustand(ac, autos):
    z = ["# Zustand des Spielordners beim Einsammeln", ""]
    lua = ac / "apps" / "lua"
    if lua.is_dir():
        z.append("Lua-Apps: " + ", ".join(sorted(p.name for p in lua.iterdir() if p.is_dir())))
        man = lua / "RARE" / "manifest.ini"
        if man.is_file():
            m = re.search(r"(?mi)^\s*VERSION\s*=\s*(.+)$", man.read_text(encoding="utf8", errors="ignore"))
            z.append(f"RARE-Version: {m.group(1).strip() if m else '?'}")
    else:
        z.append(f"Spielordner nicht gefunden: {ac.name}")
        return z
    z += ["Streckenkopien von RARE (`*_rare`): " + (", ".join(sorted(p.name for p in (ac / "content" / "tracks").glob("*/*_rare"))[:30]) or "keine"),
          "", "| Auto | data.acd | Sicherung | car.ini VERSION | Gewicht | Technik-Script | Ausfall-Script | technik.ini |", "|---|---|---|---|---|---|---|---|"]
    try:
        from acdini import CarData, get_value
    except Exception as e:
        return z + [f"acdini nicht ladbar: {e}"]
    for name in sorted(autos):
        d = ac / "content" / "cars" / name
        if not d.is_dir():
            z.append(f"| {name} | Ordner fehlt | | | | | | |")
            continue
        try:
            cd = CarData(d)
            car, script, tini = cd.read("car.ini") or "", cd.read("script.lua") or "", cd.read("technik.ini") or ""
            kurz = " ".join(x.strip() for x in tini.splitlines() if x.strip() and not x.strip().startswith(";"))[:400]
            z.append(f"| {name} | {'ja' if (d / 'data.acd').is_file() else 'offen'} | {'ja' if (d / 'data.acd.bak').is_file() else 'nein'} | "
                     f"{get_value(car, 'HEADER', 'VERSION')} | {get_value(car, 'BASIC', 'TOTALMASS')} | "
                     f"{'ja' if '[technik-block]' in script else 'nein'} | {'ja' if '[mechanical-failures]' in script else 'nein'} | {kurz} |")
        except Exception as e:
            z.append(f"| {name} | nicht lesbar ({type(e).__name__}) | | | | | | |")
    return z


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="kurzer Name des Tests, wird Teil des Ordnernamens")
    ap.add_argument("--notiz", default="", help="freie Beobachtung, landet in notiz.md")
    ap.add_argument("--ac", default=AC_STANDARD)
    ap.add_argument("--doku", help="Ordner 'Assetto Corsa' unter Dokumente (wird sonst gesucht)")
    ap.add_argument("--push", action="store_true", help="Ordner committen und pushen")
    ap.add_argument("--telemetrie-immer", action="store_true", help="Rohtelemetrie auch über der Größengrenze mitnehmen")
    ap.add_argument("--namen-behalten", action="store_true", help="Spielernamen nicht durch 'Spieler' ersetzen")
    a = ap.parse_args()
    doku = Path(a.doku) if a.doku else dokumente()
    if not doku or not doku.is_dir():
        raise SystemExit("Ordner 'Dokumente\\Assetto Corsa' nicht gefunden, bitte mit --doku angeben")
    namen, hashes = schon_da()
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", a.name).strip("-")[:60] or "test"
    ziel = ZIEL / f"{dt.datetime.now():%Y-%m-%d_%H%M}_{slug}"

    neu, autos = [], set()
    quelle = doku / "logs" / "flugschreiber"
    for p in sorted(quelle.glob("*")) if quelle.is_dir() else []:
        if p.is_file() and p.suffix in (".jsonl", ".txt") and p.name not in namen:
            text = saeubern(p.read_text(encoding="utf8", errors="replace"))
            if p.suffix == ".jsonl":
                if not a.namen_behalten:
                    text = spieler_ersetzen(text)
                autos |= set(re.findall(r'"e":"auto".*?"id":"([^"]+)"', text))
            neu.append((p.name, text))
    tel = defaultdict(list)
    for p in sorted(quelle.glob("*_tel*.csv")) if quelle.is_dir() else []:
        m = re.match(r"(.*)_tel(?:_p\d+)?\.csv$", p.name)
        if m:
            tel[m.group(1)].append(p)
    for base, teile in tel.items():
        name = base + "_tel.csv.gz"
        if name in namen:
            continue
        kopf, zeilen = None, []
        for p in teile:
            inhalt = p.read_text(encoding="utf8", errors="replace").splitlines()
            if inhalt and kopf is None:
                kopf = inhalt[0]
            zeilen += [x for x in inhalt if x and not x.startswith("t,")]
        if not zeilen:
            continue
        roh = gzip.compress(("\n".join([kopf] + zeilen) + "\n").encode("utf8"), mtime=0)
        if len(roh) > TEL_GRENZE_MB * 1e6 and not a.telemetrie_immer:
            print(f"Rohtelemetrie {name}: {len(roh) / 1e6:.0f} MB gepackt, bleibt lokal (--telemetrie-immer nimmt sie mit)")
            continue
        neu.append((name, roh))
    csp = doku / "logs" / "custom_shaders_patch.log"
    if csp.is_file():
        zeilen = csp.read_text(encoding="utf8", errors="replace").splitlines()
        kopf = zeilen[:15]
        wahl = [x for x in zeilen if any(t in x for t in TAGS) or "error" in x.lower()]
        neu.append(("csplog_aktuell.txt", saeubern("\n".join(kopf + ["...", *wahl[:3000]]) + "\n")))
    out = doku / "out" / "race_out.json"
    if out.is_file():
        roh = out.read_bytes()
        try:
            daten = json.loads(roh.decode("utf8", errors="replace"))
            if not a.namen_behalten and isinstance(daten.get("players"), list) and daten["players"]:
                daten["players"][0]["name"] = "Spieler"
            roh = json.dumps(daten, ensure_ascii=False, indent=1).encode("utf8")
        except (json.JSONDecodeError, AttributeError, TypeError):
            pass
        if hashlib.sha1(roh).hexdigest() not in hashes:
            neu.append(("race_out.json", roh))

    sessions = [n for n, _ in neu if n.endswith(".jsonl")]
    if not sessions:
        print("Keine neuen Flugschreiber-Dateien gefunden, nichts angelegt. Läuft die App (im Spiel einmal öffnen)? "
              f"Gesucht in {saeubern(str(quelle))}")
        return
    ziel.mkdir(parents=True, exist_ok=True)
    for name, inhalt in neu:
        if isinstance(inhalt, bytes):
            (ziel / name).write_bytes(inhalt)
        else:
            (ziel / name).write_text(inhalt, encoding="utf8")
    (ziel / "notiz.md").write_text(f"# {a.name}\n\nEingesammelt {dt.datetime.now():%Y-%m-%d %H:%M}.\n\n{a.notiz}\n", encoding="utf8")
    (ziel / "zustand.md").write_text(saeubern("\n".join(zustand(Path(a.ac), autos)) + "\n"), encoding="utf8")
    subprocess.run([sys.executable, str(HERE / "auswerten.py"), str(ziel), "--out", str(ziel / "auswertung.md")], check=False)
    print(f"{len(sessions)} Sessions, {len(neu)} Dateien nach {ziel.relative_to(REPO)}")

    if a.push:
        git("add", "--", str(ziel.relative_to(REPO)))
        c = git("commit", "-m", f"Testlogs: {a.name}", "--", str(ziel.relative_to(REPO)))
        if c.returncode != 0:
            print("Commit fehlgeschlagen:\n" + c.stdout + c.stderr)
            return
        p = git("push")
        print("gepusht" if p.returncode == 0 else "Push fehlgeschlagen, bitte von Hand pushen:\n" + p.stdout + p.stderr)


if __name__ == "__main__":
    main()
