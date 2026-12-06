"""Saisonstufen aus echten Quali-Daten bauen: data/stufen_<satz>.json für saison_stufen.py (Plan_technik, Phase 1).

  py -3.11 stufen_bauen.py --f1db <Ordner mit f1db-*.csv> [--satz 1997 2006_cim 2019]

Je Satz und Stichtag (Runde, ab der eine Regel- oder Technikänderung galt) werden die Quali-Abstände der Runden davor
(Stufe 1) und ab dem Stichtag (Stufe 2) getrennt gerechnet. Rechnung wie quali_f1db.py (importiert `lade` und
`median_abstand`): je Rennen beste Teamrunde zur besten Runde in Prozent, Q1/Q2 nur, wo es die Spalten gibt (Mittel aus
"nur Q1" und "bestes aus Q1/Q2", Q3 zählt nicht), sonst die eine Quali-Zeit, Median über die Rennen der Stufe.
Der Abstand jeder Stufe ist relativ zum besten Team DIESER Stufe. Maßgeblich ist die ÄNDERUNG gegenüber dem Abstand
der ganzen Saison, denn darauf ist das Auto schon eingestellt (teams_<satz>.json, Abstände aus quali_f1db.py):
    änderung = Abstand(Stufe) - Abstand(Saison)           in Prozentpunkten, positiv = Team relativ langsamer
Regeln: mindestens 5 Rennen je Seite und Team, sonst Faktor 1,0 in beiden Stufen; |änderung| < 0,4 Prozentpunkte
zählt als 0 (Faktor 1,0). Die Schwelle kommt aus einer Gegenprobe (2026-12-04, 26 Saisons 1996 bis 2021): mischt man die
Rennen einer Saison zufällig auf zwei Hälften, schwankt der Median-Abstand eines Teams mit RMS 0,19 und in 95 % der
Fälle unter 0,40 Prozentpunkten. Mit der alten Schwelle 0,1 hätte fast jede zweite Zufallsteilung eine "Stufe" ergeben.

Geprüft und verworfen: 2013 ab Deutschland (Pirelli), 2014 ab Deutschland (FRIC) und 2018 ab Kanada (Motorstufen).
Die Verschiebungen dort (RMS 0,29, 0,23 und 0,21) liegen im Rauschen; 2018 traf es nicht einmal das Zielteam.
Behalten: 1997 (RMS 0,54; Williams war früh stärker, nicht nur McLaren holte auf) und 2006 (RMS 0,32; alle verlieren ab
der Türkei auf Ferrari, das ist eher Ferraris Schlussspurt als nur der Mass Damper, Stufe 2 hat nur fünf Rennen).

Umrechnung wie in team_staerke.py (Modus "absolut" und Standardmodus rechnen beide so, Sekunden = Prozent x 0,85):
    Δs = änderung x 0,85                                   (Schätzung: 85-Sekunden-Runde)
    Abtrieb:   Faktor auf CL_GAIN = 1 - Δs / s_pro_prozent_abtrieb / 100        (team_staerke: rel = 1 - (...) / s / 100)
    Leistung:  Faktor auf Gesamtleistung p = 1 - Δs / s_pro_prozent_leistung / 100   (team_staerke: s_motor = minus_ps% x s)
               Faktor auf power.lut = 1 + (p - 1) x PS / (PS - ers_ps), weil nur der Verbrenneranteil skaliert
               wird und der Elektroanteil bleibt (wie f_lut dort ohne "ers_mitskalieren"); PS aus dem Plan (Schätzung)
Die Empfindlichkeiten stammen aus teams_<satz>.json des Satzes. Alles sind Schätzungen.

Ordner und F1DB-Schlüssel je Team: wie plaene_bauen.py (SAETZE), für die Team-Autos 2018/2019 aus <quelle>_<schluessel>.
Sonderfall 2019 ist fest (keine Daten, nur drei Rennen), siehe FEST_2019.
"""
import argparse
import csv
import json
import statistics as st
from pathlib import Path

from plaene_bauen import SAETZE
from quali_f1db import lade, median_abstand

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
MIN_RENNEN = 5          # je Seite und Team
MIN_PP = 0.4            # kleinere Verschiebungen zählen als null: 95-%-Grenze des Stichprobenrauschens (siehe Docstring)
LAUF_S = 0.85           # Sekunden je Prozent (85-s-Runde), wie quali_f1db.py

# satz: (Jahr, Stichtagsrunde, Grund, Hebel). Runden gegen f1db-races.csv geprüft (siehe pruefe_runde).
STUFEN = {
    "1997": (1997, 7, "McLaren Brake-Steer ab Kanada (Newey: rund 0,3 s)", "abtrieb"),
    "2006_cim": (2006, 14, "Mass-Damper-Verbot ab Türkei", "abtrieb"),
}
ERWARTET = {"1997": "canada", "2006_cim": "turkey", "2013": "germany", "2014": "germany", "2018": "canada", "2019": "united-states"}
FID = {"redbull": "red-bull", "forceindia": "force-india", "tororosso": "toro-rosso", "alfaromeo": "alfa-romeo", "racingpoint": "racing-point"}

# Nutzerentscheidung 2026-12-04: Ferrari-Werksteam ab Austin (R19) minus 20 PS, nicht aus Daten (nur drei Rennen).
FEST_2019 = {"jahr": 2019, "runde": 19, "ps": -20, "teams": ["ferrari"]}


def pruefe_runde(f1db, satz, jahr, runde):
    """Gibt (Grand Prix der Runde, Datum) aus f1db-races.csv zurück und warnt, wenn es nicht der erwartete ist."""
    with open(Path(f1db) / "f1db-races.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["year"]) == jahr and int(r["round"]) == runde:
                ok = "" if r["grandPrixId"] == ERWARTET[satz] else f"  <-- ERWARTET {ERWARTET[satz]}, Runde korrigieren!"
                print(f"{satz}: Stichtag {jahr} R{runde} = {r['grandPrixId']} ({r['date']}){ok}")
                return r["grandPrixId"], r["date"]
    raise SystemExit(f"{satz}: {jahr} R{runde} nicht in f1db-races.csv")


def luecken(rennen, jahr, runden=None):
    """Abstand je Team in Prozent zum besten Team des Zeitraums und Zahl der Rennen. Dieselbe Rechnung wie
    quali_f1db.abstaende, nur ohne Umrechnung in Sekunden und ohne Runden der Werte."""
    q1 = median_abstand(rennen, jahr, ["q1Millis"], runden)
    if len(q1) >= 5:
        both = median_abstand(rennen, jahr, ["q1Millis", "q2Millis"], runden)
        mean = {c: ((both[c][0] + q1[c][0]) / 2, both[c][1]) for c in both if c in q1}
    else:
        mean = median_abstand(rennen, jahr, ["timeMillis"], runden)
    if not mean: return {}
    base = min(v[0] for v in mean.values())
    return {c: (v[0] - base, v[1]) for c, v in mean.items()}


def plan_teams(satz):
    """(plan, [(schluessel, ordner, f1db-id)]) aus teams_<satz>.json."""
    plan = json.loads((DATA / f"teams_{satz}.json").read_text(encoding="utf-8"))
    out = []
    for k, t in plan["teams"].items():
        if "abstand" not in t: continue                  # Wunschautos ohne echten Abstand (mclaren_fantasy)
        ordner = t.get("ordner") or f"{plan['quelle']}_{k}"
        fid = SAETZE[satz][5][k][1] if satz in SAETZE and k in SAETZE[satz][5] else FID.get(k, k)
        out.append((k, ordner, fid))
    return plan, out


def faktor(hebel, aenderung_pp, e, ps=None):
    """Faktor für die Stufe aus der Änderung des Abstands (Prozentpunkte). Rückgabe (Faktor, Gesamtleistungsfaktor|None)."""
    ds = aenderung_pp * LAUF_S
    if hebel == "abtrieb":
        return 1 - ds / e["s_pro_prozent_abtrieb"] / 100, None
    p = 1 - ds / e["s_pro_prozent_leistung"] / 100
    ers = e.get("ers_ps", 0)
    return 1 + (p - 1) * ps / (ps - ers), p


def bauen(f1db, rennen, satz):
    jahr, runde, grund, hebel = STUFEN[satz]
    gp, datum = pruefe_runde(f1db, satz, jahr, runde)
    plan, teams = plan_teams(satz)
    e = plan["empfindlichkeit"]
    s1, s2, ss = luecken(rennen, jahr, (1, runde - 1)), luecken(rennen, jahr, (runde, 99)), luecken(rennen, jahr)
    stufen, roh = {"1": {}, "2": {}}, {}
    for k, ordner, fid in teams:
        r = {"ordner": ordner, "f1db": fid}
        ok = fid in s1 and fid in s2 and fid in ss and s1[fid][1] >= MIN_RENNEN and s2[fid][1] >= MIN_RENNEN
        r["rennen_stufe1"], r["rennen_stufe2"] = (s1.get(fid, (0, 0))[1], s2.get(fid, (0, 0))[1])
        r["rennen_saison"] = ss.get(fid, (0, 0))[1]
        if fid in ss: r["abstand_saison_prozent"] = round(ss[fid][0], 3)
        if fid in s1: r["abstand_stufe1_prozent"] = round(s1[fid][0], 3)
        if fid in s2: r["abstand_stufe2_prozent"] = round(s2[fid][0], 3)
        for n, s in (("1", s1), ("2", s2)):
            d = (s[fid][0] - ss[fid][0]) if ok else 0.0
            if abs(d) < MIN_PP: d = 0.0
            f, p = faktor(hebel, d, e, plan["teams"][k]["ps"]) if d else (1.0, None)
            r[f"aenderung_stufe{n}_pp"], r[f"faktor_stufe{n}"] = round(d, 3), round(f, 4)
            stufen[n][ordner] = round(f, 4) if hebel == "abtrieb" else {"leistung": round(f, 4)}
            if p is not None: r[f"gesamtleistung_stufe{n}"] = round(p, 4)
        if not ok: r["hinweis"] = f"weniger als {MIN_RENNEN} Rennen je Seite oder keine Daten: Faktor 1,0"
        roh[k] = r
    d = {"_quelle": (f"F1DB (CC BY 4.0), tools/stufen_bauen.py. Schätzung. {grund}. Stufe 1 = Runden 1 bis {runde - 1}, Stufe 2 = Runden {runde} "
                     f"({gp}, {datum}) bis Saisonende. Abstand je Stufe = Median der Rennen (Q1/Q2, wo vorhanden) zum besten Team der Stufe, "
                     f"in Prozent; maßgeblich ist die Änderung gegenüber dem Saisonabstand, auf den das Auto eingestellt ist. Mindestens "
                     f"{MIN_RENNEN} Rennen je Seite, Änderungen unter {MIN_PP} Prozentpunkten zählen als 0. Umrechnung wie team_staerke.py "
                     f"(0,85 s je Prozent, s_pro_prozent_{hebel} {e['s_pro_prozent_' + hebel]}). Faktoren gelten gegenüber dem Stand der "
                     f"Autos (Saisonwert), siehe .basis in saison_stufen.py."),
         "satz": satz, "jahr": jahr, "stichtag_runde": runde, "hebel": hebel,
         "stufen": stufen, "teams": roh}
    schreibe(satz, d)
    tabelle(satz, roh)


def fest_2019():
    plan, teams = plan_teams("2019")
    e = plan["empfindlichkeit"]
    pruefe_runde(ARGS.f1db, "2019", 2019, FEST_2019["runde"])
    stufen, roh = {"1": {}, "2": {}}, {}
    for k, ordner, fid in teams:
        if k not in FEST_2019["teams"]: continue
        ps = plan["teams"][k]["ps"]
        f = 1 + FEST_2019["ps"] / (ps - e["ers_ps"])        # nur power.lut skaliert, Elektroanteil bleibt (wie team_staerke)
        stufen["1"][ordner], stufen["2"][ordner] = {"leistung": 1.0}, {"leistung": round(f, 4)}
        roh[k] = {"ordner": ordner, "f1db": fid, "ps_plan": ps, "aenderung_ps_stufe2": FEST_2019["ps"], "faktor_stufe1": 1.0,
                  "faktor_stufe2": round(f, 4), "gesamtleistung_stufe2": round(1 + FEST_2019["ps"] / ps, 4)}
    d = {"_quelle": "Feste Stufe, keine Daten (Nutzerentscheidung 2026-12-04, Schätzung): Ferrari-Werksteam ab Runde 19 (USA, Austin) 20 PS weniger. "
                    "Stufe 1 = Stand der Autos. Nur drei Rennen (R19 bis R21), deshalb nicht aus Quali-Daten. Faktor auf power.lut = 1 - 20 / (PS - ers_ps), "
                    "weil nur der Verbrenneranteil skaliert wird (wie team_staerke.py).",
         "_hinweis": "Die Quali-Daten von R19 bis R21 (F1DB) zeigen bei Ferrari keinen Einbruch (in Q2 sogar vor Mercedes); der Einbruch betraf vor allem "
                     "die Rennpace in Austin. Die Stufe ist also eine Annahme für Rennen, keine Quali-Beobachtung.",
         "_offen": "Ferrari-Kundenteams (Haas, Alfa Romeo) sind NICHT enthalten (Standard). Offene Frage: Sollen sie dieselben 20 PS verlieren? "
                   "Die Kundenteams hatten dieselbe Motorspezifikation; dann zwei Einträge in FEST_2019['teams'] ergänzen (haas, alfaromeo).",
         "satz": "2019", "jahr": 2019, "stichtag_runde": FEST_2019["runde"], "hebel": "leistung", "stufen": stufen, "teams": roh}
    schreibe("2019", d)
    print("2019:", {k: v["faktor_stufe2"] for k, v in roh.items()})


def schreibe(satz, d):
    (DATA / f"stufen_{satz}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"stufen_{satz}.json geschrieben")


def tabelle(satz, roh):
    print(f"  {'Team':12s} {'Saison%':>8s} {'S1%':>7s} {'S2%':>7s} {'n1/n2':>6s} {'dS1pp':>7s} {'dS2pp':>7s} {'F1':>7s} {'F2':>7s}")
    for k, r in sorted(roh.items(), key=lambda kv: kv[1].get("abstand_saison_prozent", 99)):
        print(f"  {k:12s} {r.get('abstand_saison_prozent', float('nan')):8.2f} {r.get('abstand_stufe1_prozent', float('nan')):7.2f} "
              f"{r.get('abstand_stufe2_prozent', float('nan')):7.2f} {r['rennen_stufe1']:2d}/{r['rennen_stufe2']:<3d}"
              f"{r['aenderung_stufe1_pp']:+7.2f} {r['aenderung_stufe2_pp']:+7.2f} {r['faktor_stufe1']:7.4f} {r['faktor_stufe2']:7.4f}")


ARGS = None


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--f1db", required=True)
    ap.add_argument("--satz", nargs="*", help=f"Standard: alle ({', '.join(list(STUFEN) + ['2019'])})")
    ARGS = ap.parse_args()
    rennen = lade(ARGS.f1db)
    for satz in ARGS.satz or list(STUFEN) + ["2019"]:
        if satz == "2019": fest_2019()
        else: bauen(ARGS.f1db, rennen, satz)


if __name__ == "__main__":
    main()
