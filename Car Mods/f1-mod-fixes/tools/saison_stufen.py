"""Abtrieb und/oder Leistung aller Autos eines Jahrgangs auf die Werte einer Saisonphase setzen.

  python saison_stufen.py --ac <AC> --plan ../data/stufen_2009.json                     (zeigt die aktive Stufe)
  python saison_stufen.py --ac <AC> --plan ../data/stufen_2009.json --stufe 2 --apply

Die Faktoren der Plan-Datei gelten gegenüber den Basis-Kopien im Autoordner: aero.ini.basis für den Abtrieb, <Kurve>.basis
(meist power.lut.basis, Name aus POWER_CURVE in engine.ini) für die Leistung. Diese Kopien entstehen beim ersten Schreiben
aus der aktuellen Datei, das Hin- und Herschalten summiert deshalb keine Rundungsfehler auf. Ohne --apply wird nur angezeigt.
Wird die Teamstärke danach mit team_staerke.py neu gesetzt, die .basis-Dateien der Autos vorher löschen (sonst gilt der
alte Stand als Basis).

Format je Auto und Stufe unter "stufen":
  "<Autoordner>": 1.0349                          nur Abtrieb: Faktor auf CL_GAIN aller Flügel (Format von stufen_2009.json)
  "<Autoordner>": {"cl": 1.02, "leistung": 0.98}  Objekt, jeder Schlüssel ist optional
"leistung" ist ein Faktor auf die Drehmomentkurve (power.lut, der Verbrenneranteil). kers_torque.lut bleibt, wie bei
team_staerke.py ohne "ers_mitskalieren". stufen_bauen.py rechnet den Faktor aus dem Gesamtleistungsfaktor um.
"""
import argparse
import json
import re
from pathlib import Path

from acdini import CarData, get_value, set_value
from team_staerke import ZEILE


def wings(text):
    return re.findall(r"^\[(WING_\d+)\]", text, re.M)


def read_basis(path):
    return path.read_bytes().decode("latin1") if path.is_file() else None


def scale(text, basis, factor):
    for sec in wings(basis):
        v = float(get_value(basis, sec, "CL_GAIN") or 0)
        if v: text, _ = set_value(text, sec, "CL_GAIN", f"{v * factor:.4f}")
    return text


def active(text, basis):
    for sec in wings(basis):
        v = float(get_value(basis, sec, "CL_GAIN") or 0)
        if v: return float(get_value(text, sec, "CL_GAIN")) / v


def lut_name(cd):
    """Name der Leistungskurve laut engine.ini (wie team_staerke.py), sonst power.lut."""
    m = re.search(r"(?im)^\s*POWER_CURVE\s*=\s*([^;\r\n]+)", cd.read("engine.ini") or "")
    return m.group(1).strip() if m else "power.lut"


def scale_power(basis, factor):
    """Drehmoment je Zeile mal Faktor; bei 1.0 die Basis unverändert (Hin und Zurück gibt die Datei genau zurück)."""
    if factor == 1.0: return basis
    return ZEILE.sub(lambda m: m.group(1) + f"{float(m.group(2)) * factor:.4f}", basis)


def active_power(text, basis):
    for a, b in zip(ZEILE.findall(text), ZEILE.findall(basis)):
        if float(b[1]): return float(a[1]) / float(b[1])


def norm(v):
    """Eintrag einer Stufe als {"cl": ..., "leistung": ...}; eine Zahl ist wie bisher der Faktor auf CL_GAIN."""
    return {"cl": v} if isinstance(v, (int, float)) else dict(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ac", required=True); ap.add_argument("--plan", required=True)
    ap.add_argument("--stufe"); ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    stufen = {s: {c: norm(v) for c, v in cars.items()} for s, cars in json.load(open(a.plan, encoding="utf-8"))["stufen"].items()}
    root = Path(a.ac) / "content" / "cars"
    autos = list(dict.fromkeys(c for cars in stufen.values() for c in cars))
    hebel = lambda car: {h for cars in stufen.values() for h in cars.get(car, {})}
    if a.stufe is None:
        passt = set(stufen)
        for car in autos:
            cd, teile = CarData(root / car), []
            if "cl" in hebel(car):
                basis = read_basis(root / car / "aero.ini.basis")
                if basis is None:
                    print(f"{car}: noch keine Basis"); passt = set(); continue
                f = active(cd.read("aero.ini"), basis)
                passt &= {s for s in stufen if abs(stufen[s].get(car, {}).get("cl", 1.0) - f) < 0.0006}
                teile.append(f"Faktor {f:.4f}")
            if "leistung" in hebel(car):
                lut = lut_name(cd)
                basis = read_basis(root / car / (lut + ".basis"))
                if basis is None:
                    print(f"{car}: noch keine Basis"); passt = set(); continue
                f = active_power(cd.read(lut), basis)
                passt &= {s for s in stufen if abs(stufen[s].get(car, {}).get("leistung", 1.0) - f) < 0.0006}
                teile.append(f"Leistung {f:.4f}")
            print(f"{car}: " + ", ".join(teile))
        print("Aktive Stufe:", ", ".join(sorted(passt)) or "keine")
        return
    for car in autos:
        eintrag, cd, teile = stufen[a.stufe].get(car, {}), CarData(root / car), []
        if "cl" in eintrag:
            factor, path = eintrag["cl"], root / car / "aero.ini.basis"
            text = cd.read("aero.ini")
            basis = read_basis(path)
            if basis is None:
                basis = text
                if a.apply: path.write_bytes(text.encode("latin1"))
            new = scale(text, basis, factor)
            if a.apply and new != text: cd.write("aero.ini", new)
            teile.append(f"Faktor {factor:.4f}")
        if "leistung" in eintrag:
            factor, lut = eintrag["leistung"], lut_name(cd)
            path, text = root / car / (lut + ".basis"), cd.read(lut)
            basis = read_basis(path)
            if basis is None:
                basis = text
                if a.apply: path.write_bytes(text.encode("latin1"))
            new = scale_power(basis, factor)
            if a.apply and new != text: cd.write(lut, new)
            teile.append(f"Leistung {factor:.4f} ({lut})")
        print(f"{car}: Stufe {a.stufe}, " + ", ".join(teile) + ("" if a.apply else "  [Trockenlauf]"))


if __name__ == "__main__":
    main()
