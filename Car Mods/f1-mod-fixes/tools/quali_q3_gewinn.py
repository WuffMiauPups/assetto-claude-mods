"""Wie viel gewinnt ein Team von Q2 auf Q3 gegenüber einem anderen? Maß für den Quali-Modus ("Party Mode").

  py -3.11 quali_q3_gewinn.py --f1db <Ordner mit f1db-*.csv> [--ref mercedes] [--jahre 2017 2020] [--runden 1 7]

Je Rennen: Abstand des Teams zum Referenzteam in Q2 und in Q3 (beste Runde je Team, Prozent). Ausgegeben wird der
Median der Differenz Q3 minus Q2 über die Saison; positiv heißt, das Referenzteam legt in Q3 mehr zu.
Grenzen: nur Teams, die Q3 erreichen. Q2 auf härteren Reifen (Startreifen-Regel bis 2021) vergrößert den Wert zugunsten
des Referenzteams. 2021, ohne Quali-Modi, liegt der Wert trotzdem bei 0,07 bis 0,27: das ist das Rauschen der Methode.
"""
import argparse
import csv
import statistics as st
from pathlib import Path


def gewinn(rows, jahr, team, ref, runden=None):
    diff = []
    for rd in sorted({int(r["round"]) for r in rows if int(r["year"]) == jahr}):
        if runden and not runden[0] <= rd <= runden[1]:
            continue
        rr = [r for r in rows if int(r["year"]) == jahr and int(r["round"]) == rd]

        def best(c, k):
            t = [int(r[k]) for r in rr if r["constructorId"] == c and r[k]]
            return min(t) if t else None

        a2, b2, a3, b3 = best(team, "q2Millis"), best(ref, "q2Millis"), best(team, "q3Millis"), best(ref, "q3Millis")
        if all((a2, b2, a3, b3)):
            g2, g3 = (a2 / b2 - 1) * 100, (a3 / b3 - 1) * 100
            if abs(g2) < 3 and abs(g3) < 3:   # Regen und Ausreißer
                diff.append(g3 - g2)
    return (round(st.median(diff), 3), len(diff)) if diff else (None, 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--f1db", required=True)
    ap.add_argument("--ref", default="mercedes")
    ap.add_argument("--teams", nargs="+", default=["ferrari", "red-bull"])
    ap.add_argument("--jahre", nargs=2, type=int, default=[2016, 2021])
    ap.add_argument("--runden", nargs=2, type=int)
    a = ap.parse_args()
    with open(Path(a.f1db) / "f1db-races-qualifying-results.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for jahr in range(a.jahre[0], a.jahre[1] + 1):
        for t in a.teams:
            g, n = gewinn(rows, jahr, t, a.ref, a.runden)
            print(f"{jahr} {t:10s} {a.ref} gewinnt in Q3 {g} % ({n} Rennen)")
