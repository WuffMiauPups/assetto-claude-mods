"""Bestandsaufnahme für das Regen-Projekt: Reifenmischungen, erweiterte Physik und RARE-/CSP-Einstellungen.

  py -3.11 reifen_bestand.py --ac <AC>                      alle Autos mit Brand "F1 ..." oder "Formula ..."
  py -3.11 reifen_bestand.py --ac <AC> --prefix cim_2010_ rss_formula_hybrid_2018_
  py -3.11 reifen_bestand.py --ac <AC> --alle               alle Autos unter content\\cars

Liest nur, ändert nichts im Spielordner. Schreibt eine Markdown-Datei (Vorgabe:
AI Mods/04-lua-behaviour/research/bestand_nutzer.md im Repo), die ins Repo committet werden kann.

Je Auto: car.ini VERSION (extended-N = erweiterte Physik), alle Mischungen aus tyres.ini mit Index, Kurzname,
Name, TYPE_HINT, DY0 vorn und allen Schlüsseln, die nach Regen aussehen (TREAD, RAIN, WET).
Die Spalte "Art" ist nur aus dem Namen geraten (wet/rain -> Regen, inter -> Inter), keine Aussage von CSP.
Dazu: RARE-Version, RARE-Einstellungen, RARE-Konfigurationen je Auto und die Regen-Abschnitte der CSP-Konfiguration.
Pfade werden relativ zum Spielordner ausgegeben, damit kein Benutzername in der Datei landet.
"""
import argparse
import re
from collections import Counter
from pathlib import Path

from acdini import CarData, get_value, section

HERE = Path(__file__).resolve().parent
STANDARD_AUS = HERE.parents[2] / "AI Mods" / "04-lua-behaviour" / "research" / "bestand_nutzer.md"
REGEN_SCHLUESSEL = re.compile(r"(?mi)^[ \t]*([A-Z0-9_]*(?:TREAD|RAIN|WET)[A-Z0-9_]*)[ \t]*=[ \t]*([^;\r\n]*)")
CSP_ABSCHNITTE = {  # Datei -> Abschnitte, die vollständig ausgegeben werden
    "new_behaviour.ini": ["RAIN", "AI_RACE_RETIREMENT"],
    "rain_fx.ini": ["BASIC", "MISCELLANEOUS", "PHYSICS"],
    "weather_fx.ini": ["BASIC", "CONTROLLER", "IMPLEMENTATION"],
    "general.ini": ["PHYSICS_EXPERIMENTS"],
}


def art(name, kurz):
    """Nur aus dem Namen geraten, zur schnellen Übersicht."""
    t = f"{name} {kurz}".lower()
    if re.search(r"\b(wet|rain|regen|monsoon|extreme)", t):
        return "Regen?"
    if re.search(r"\binter|\bint\b", t) or kurz.strip().lower() in ("i", "int", "inter"):
        return "Inter?"
    return "trocken?"


def brand(cardir):
    p = cardir / "ui" / "ui_car.json"
    if not p.is_file():
        return ""
    m = re.search(r'"brand"\s*:\s*"([^"]*)"', p.read_text(encoding="utf8", errors="ignore"))
    return m.group(1) if m else ""


def mischungen(ty):
    """Liste (index, kurz, name, type_hint, dy0, regen-schlüssel) aus den Abschnitten [FRONT], [FRONT_1] ..."""
    aus = []
    for m in re.finditer(r"(?mi)^\[FRONT(?:_(\d+))?\]", ty):
        sec = "FRONT" + (f"_{m.group(1)}" if m.group(1) else "")
        block = section(ty, sec) or ""
        extra = [f"{k}={v.strip()}" for k, v in REGEN_SCHLUESSEL.findall(block)]
        aus.append((int(m.group(1) or 0), get_value(ty, sec, "SHORT_NAME") or "", get_value(ty, sec, "NAME") or "",
                    get_value(ty, sec, "TYPE_HINT") or "", get_value(ty, sec, "DY0") or get_value(ty, sec, "DY_REF") or "",
                    extra))
    return sorted(aus)


def auto(cardir):
    try:
        cd = CarData(cardir)
        car, ty = cd.read("car.ini") or "", cd.read("tyres.ini") or ""
    except Exception as e:  # beschädigte oder fremd verschlüsselte data.acd
        return None, f"nicht lesbar ({type(e).__name__})"
    version = get_value(car, "HEADER", "VERSION") or "?"
    return (version, mischungen(ty), get_value(ty, "COMPOUND_DEFAULT", "INDEX") or ""), None


def familie(name):
    m = re.match(r"(.*?_(?:19|20)\d\d)", name)
    return m.group(1) if m else name


def lies(p):
    try:
        return p.read_text(encoding="utf8", errors="ignore")
    except OSError:
        return None


def abschnitte(text, namen):
    return "\n".join(s.rstrip() for s in (section(text, n) for n in namen) if s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ac", required=True, help="Spielordner von Assetto Corsa")
    ap.add_argument("--prefix", nargs="*", default=[], help="nur Autos, deren Ordnername so beginnt")
    ap.add_argument("--alle", action="store_true", help="alle Autos statt nur Brand 'F1 ...' / 'Formula ...'")
    ap.add_argument("--cfg", help="Ordner mit eigenen CSP-Einstellungen (Dokumente\\Assetto Corsa\\cfg\\extension), optional")
    ap.add_argument("--out", default=str(STANDARD_AUS))
    a = ap.parse_args()
    ac = Path(a.ac)
    cars = sorted(p for p in (ac / "content" / "cars").iterdir() if p.is_dir())
    if a.prefix:
        cars = [p for p in cars if any(p.name.lower().startswith(x.lower()) for x in a.prefix)]
    elif not a.alle:
        cars = [p for p in cars if re.match(r"(?i)(F1 |Formula)", brand(p))]

    z = ["# Bestand im Spielordner: Reifen, erweiterte Physik, RARE, CSP-Regen", "",
         "Erzeugt mit `tools/reifen_bestand.py`, nur gelesen. Spalte Art ist aus dem Namen geraten.", ""]
    fam = {}
    zeilen = []
    for c in cars:
        daten, fehler = auto(c)
        if fehler:
            zeilen.append(f"| {c.name} | {fehler} | | |")
            continue
        version, mi, default = daten
        arten = Counter(art(n, k) for _, k, n, _, _, _ in mi)
        ext = version.lower().startswith("extended")
        f = fam.setdefault(familie(c.name), Counter())
        f["autos"] += 1
        f["extended"] += ext
        f["mit Inter"] += arten["Inter?"] > 0
        f["mit Regen"] += arten["Regen?"] > 0
        f["ohne Mischung"] += not mi
        text = "; ".join(f"{i}:{k or '-'} ({n}{', ' + h if h else ''}, DY0 {d}{', ' + ' '.join(x) if x else ''}) {art(n, k)}"
                         for i, k, n, h, d, x in mi) or "keine tyres.ini gefunden"
        zeilen.append(f"| {c.name} | {version} | {default} | {text} |")

    z += ["## Übersicht je Familie", "", "| Familie | Autos | erweiterte Physik | mit Inter | mit Regen | ohne tyres.ini |",
          "|---|---|---|---|---|---|"]
    z += [f"| {k} | {v['autos']} | {v['extended']} | {v['mit Inter']} | {v['mit Regen']} | {v['ohne Mischung']} |"
          for k, v in sorted(fam.items())]
    z += ["", "## Autos", "", "| Auto | car.ini VERSION | Standard-Index | Mischungen (Index:Kurz (Name, TYPE_HINT, DY0 vorn, Regen-Schlüssel) Art) |",
          "|---|---|---|---|"] + zeilen

    rare = ac / "apps" / "lua" / "RARE"
    z += ["", "## RARE", ""]
    if rare.is_dir():
        man = lies(rare / "manifest.ini") or ""
        z.append(f"- Version laut manifest.ini: `{get_value(man, 'ABOUT', 'VERSION') or '?'}`")
        for p in sorted(rare.rglob("*.ini")):
            rel = p.relative_to(rare).as_posix()
            if rel == "manifest.ini":
                continue
            text = lies(p) or ""
            if len(text) > 6000:
                z.append(f"- `{rel}`: {len(text)} Zeichen, nicht ausgegeben")
                continue
            z += [f"", f"`{rel}`:", "", "```ini", text.strip(), "```"]
        andere = sorted(p.relative_to(rare).as_posix() for p in rare.rglob("*") if p.is_file() and p.suffix.lower() in (".json", ".cfg", ".txt"))
        if andere:
            z += ["", "Weitere Dateien (nur Namen): " + ", ".join(f"`{x}`" for x in andere[:80])]
    else:
        z.append("Ordner `apps/lua/RARE` nicht gefunden.")

    z += ["", "## CSP-Konfiguration (Regen und KI)", ""]
    for ort, basis in (("extension/config (Vorgaben)", ac / "extension" / "config"), ("eigene Einstellungen (--cfg)", Path(a.cfg) if a.cfg else None)):
        if basis is None or not basis.is_dir():
            z.append(f"- {ort}: nicht angegeben oder nicht gefunden")
            continue
        for datei, namen in CSP_ABSCHNITTE.items():
            text = lies(basis / datei)
            teil = abschnitte(text, namen) if text else ""
            if teil:
                z += ["", f"`{datei}`, {ort}:", "", "```ini", teil, "```"]
    aus = Path(a.out)
    aus.parent.mkdir(parents=True, exist_ok=True)
    aus.write_text("\n".join(z) + "\n", encoding="utf8")
    print(f"{len(cars)} Autos gelesen, geschrieben nach {aus}")
    for k, v in sorted(fam.items()):
        print(f"  {k:40s} Autos {v['autos']:3d}  erweitert {v['extended']:3d}  Inter {v['mit Inter']:3d}  Regen {v['mit Regen']:3d}")


if __name__ == "__main__":
    main()
