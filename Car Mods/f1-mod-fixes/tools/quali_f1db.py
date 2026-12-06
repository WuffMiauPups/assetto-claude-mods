"""Echte Quali-Abstände je Team für alle Saisons aus F1DB (https://github.com/f1db/f1db, f1db-csv.zip, CC BY 4.0).

  py -3.11 quali_f1db.py --f1db <Ordner mit f1db-*.csv> [--jahre 1988 1993] [--runden 1 8]

Ergänzt quali_abstaende.py: die API dort hat vor 2003 kaum Quali-Zeiten. Gleiche Rechnung: je Rennen beste Runde des
Teams zur besten Runde aller Teams in Prozent, Median über die Saison, mal 0,85 (85-Sekunden-Runde).
Mit Q1/Q2/Q3-Spalten (ab 2006): Mittel aus "nur Q1" und "bestes aus Q1/Q2", Q3 zählt nicht (Rennsprit 2006 bis 2009).
Sonst die eine Quali-Zeit der Tabelle. 2005 wurde die gewertete Runde mit Rennsprit gefahren, die Abstände dieses
Jahres enthalten deshalb die Spritstrategie und sind unsicherer.
2003 gilt die gewertete Runde (Rennsprit, rund 0,3 s je 10 kg) nicht: dort nimmt das Skript die Freitagssitzung mit wenig
Sprit aus f1db-races-qualifying-1-results.csv. 2004 ist bewusst ausgenommen: der erste Samstagslauf wurde von der Spitze
nicht voll gefahren (Williams 0,61 s vor Ferrari trotz Ferrari-Dominanz), 2004 rechnet wie 2005 mit der gewerteten Runde. Rennen, in
denen der Median aller Autos in dieser Sitzung mehr als 3 % hinter der Bestzeit liegt (nass oder abtrocknend, Abbruch),
fallen heraus. Der Median über die Saison und die bessere der zwei Team-Zeiten dämpfen absichtlich langsame Runden.
Siehe research/quali_sprit_2003_2004.md. Alle anderen Jahre rechnen unverändert aus f1db-races-qualifying-results.csv.
Schreibt alle Jahre nach ../data/quali_abstaende.json.
"""
import argparse
import csv
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent


NIEDRIGSPRIT_JAHRE = (2003,)   # Jahre, in denen die gewertete Quali-Runde mit Rennsprit gefahren wurde
NASS_SCHWELLE = 3.0                 # Prozent: Median aller Autos hinter der Bestzeit => Rennen fällt heraus


def lade(f1db, niedrigsprit=False):
    """Quali-Zeilen je (Jahr, Runde). Mit niedrigsprit=True ersetzt die Sitzung 1 (wenig Sprit) die Zeilen von 2003/2004."""
    rennen = {}
    with open(Path(f1db) / "f1db-races-qualifying-results.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if niedrigsprit and int(r["year"]) in NIEDRIGSPRIT_JAHRE: continue
            rennen.setdefault((int(r["year"]), int(r["round"])), []).append(r)
    if niedrigsprit:
        with open(Path(f1db) / "f1db-races-qualifying-1-results.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if int(r["year"]) in NIEDRIGSPRIT_JAHRE:
                    rennen.setdefault((int(r["year"]), int(r["round"])), []).append(r)
    return rennen


def ohne_nasse_rennen(rennen, jahr, schwelle=NASS_SCHWELLE):
    """Entfernt Rennen von jahr, in denen der Median aller Zeiten mehr als schwelle % hinter der Bestzeit liegt."""
    aus = set()
    for (y, rd), res in rennen.items():
        t = [int(r["timeMillis"]) for r in res if r.get("timeMillis")]
        if y == jahr and t and (st.median(t) / min(t) - 1) * 100 > schwelle: aus.add((y, rd))
    return {k: v for k, v in rennen.items() if k not in aus}


def median_abstand(rennen, jahr, spalten, runden=None):
    gaps = {}
    for (y, rd), res in rennen.items():
        if y != jahr or (runden and not runden[0] <= rd <= runden[1]):
            continue
        best = {}
        for q in res:
            t = [int(q[s]) for s in spalten if q.get(s)]
            if t: best[q["constructorId"]] = min(best.get(q["constructorId"], 10 ** 9), min(t))
        if best:
            top = min(best.values())
            for c, t in best.items(): gaps.setdefault(c, []).append((t / top - 1) * 100)
    return {c: (st.median(v), len(v)) for c, v in gaps.items()}


def abstaende(rennen, jahr, runden=None, niedrigsprit=False):
    if niedrigsprit and jahr in NIEDRIGSPRIT_JAHRE:
        rennen = ohne_nasse_rennen(rennen, jahr)
    q1 = median_abstand(rennen, jahr, ["q1Millis"], runden)
    if len(q1) >= 5:
        both = median_abstand(rennen, jahr, ["q1Millis", "q2Millis"], runden)
        mean = {c: ((both[c][0] + q1[c][0]) / 2, both[c][1]) for c in both if c in q1}
    else:
        mean = median_abstand(rennen, jahr, ["timeMillis"], runden)
    if not mean: return {}
    base = min(v[0] for v in mean.values())
    return {c: [round((v[0] - base) * 0.85, 2), v[1]] for c, v in sorted(mean.items(), key=lambda kv: kv[1][0])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--f1db", required=True); ap.add_argument("--jahre", nargs="*", type=int)
    ap.add_argument("--runden", nargs=2, type=int, help="nur Rennen von bis (Saisonphase), schreibt keine Datei")
    a = ap.parse_args()
    rennen = lade(a.f1db, niedrigsprit=True)
    alle = {str(j): abstaende(rennen, j, a.runden, True) for j in sorted({y for y, _ in rennen}) if j >= 1980}
    if not a.runden:
        (HERE.parent / "data" / "quali_abstaende.json").write_text(json.dumps(
            {"_quelle": "F1DB, tools/quali_f1db.py. Je Team [Abstand zum besten Team in s auf einer 85-s-Runde, Zahl der Rennen].", **alle},
            indent=1), encoding="utf-8")
    for j in a.jahre or []:
        print(j, "  ".join(f"{c} {v[0]:.2f}" for c, v in alle[str(j)].items()))


if __name__ == "__main__":
    main()
