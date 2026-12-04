"""Reifenkrieg je Rennen aus F1DB: Wie stark weicht ein Reifenhersteller von seiner Saisonform ab? (Plan Phase 7)

  py -3.11 reifenkrieg.py --f1db <Ordner mit f1db-*.csv> [--jahre 2001 2002] [--bericht bericht.json]

Rechnung (gleiche Basis wie quali_f1db.py):
  1. Je Rennen und Team beste Quali-Zeit beider Fahrer, Abstand zum schnellsten Team in Prozent.
     2003/2004: nur die erste Quali-Sitzung (f1db-races-qualifying-1-results.csv, Rennen ohne Daten entfallen),
     weil die gewertete Runde der zweiten Sitzung mit Rennsprit lief. 2006: Mittel aus "nur Q1" und "bestes aus Q1/Q2".
     Sonst die eine Quali-Zeit. Teams mit weniger als 5 Rennen in der Saison werden nicht gewertet.
  2. Rest = Abstand minus Saison-Median des Teams. Positiv = langsamer als sonst.
  3. Je Rennen und Hersteller: Mittel der Reste seiner Teams. Effekt des Herstellers = minus Mittel (positiv = schneller
     als seine Saisonform). Reifeneffekt des Rennens = Effekt(Bridgestone) minus Effekt(Gegner), in Prozent der Rundenzeit.
  4. Rauschen: gepoolte Streuung der Teams innerhalb desselben Herstellers (alle Rennen der Saison) mal
     sqrt(1/nA + 1/nB) = Standardfehler; dazu Permutationstest (Reifenlabels der Teams im Rennen mischen).
  5. Gegenprobe Ferrari: dieselbe Rechnung ohne das beste Team je Hersteller und nur mit den besten Teams.
  6. Wiederholbarkeit: Korrelation des Effekts je Strecke zwischen den Jahren.
Nasse Quali: Polezeit gegen den Median der Polezeiten derselben Streckenvariante (alle Jahre der Rechnung) und Streuung
der Reste gegen die Saison.

Schreibt ../data/reifen_<jahr>.json fuer die Jahre mit Satz (1997, 1998, 2001 bis 2004, 2006). 2005 wird nur fuer die
Wiederholbarkeit gerechnet, nicht geschrieben. Die Umrechnung in Grip ist eine Schaetzung (siehe GRIP_PRO_ZEIT).
"""
import argparse
import csv
import itertools
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
JAHRE_ANALYSE = [1997, 1998, 2001, 2002, 2003, 2004, 2005, 2006]
JAHRE_AUSGABE = [1997, 1998, 2001, 2002, 2003, 2004, 2006]
MIN_RENNEN_TEAM = 5
MIN_TEAMS_RENNEN = 6
# Regel "belastbar" (siehe research/reifenkrieg.md)
R_MIN_TEAMS = 2          # je Hersteller mindestens so viele Teams im Rennen
R_MIN_EFFEKT = 0.20      # Prozent Rundenzeit
R_MIN_Z = 2.0
R_MAX_P = 0.10
R_MIN_ANTEIL_OHNE_TOP = 0.5   # Differenz ohne Top-Teams muss gleiches Vorzeichen und mindestens diesen Anteil haben
NASS_POLE = 1.06         # Polezeit mehr als 6 % ueber dem Median der Strecke
NASS_STREUUNG = 2.0      # Streuung der Reste mehr als das Doppelte der Saison-Median-Streuung
# Schaetzung: Rundenzeit-Prozent je Grip-Prozent. v ~ sqrt(mu) in Kurven, etwa 60 % der Runde grip-begrenzt -> 0,3.
GRIP_PRO_ZEIT = 0.3
# Schaetzung: 0,12 s je Prozent Abtrieb (Projektwert) auf 85-s-Runde = 0,14 % Rundenzeit je Prozent Abtrieb
ZEIT_PRO_ABTRIEB = 0.12 / 85 * 100


def lade(f1db, datei):
    rennen = defaultdict(list)
    with open(Path(f1db) / datei, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["year"]) in JAHRE_ANALYSE:
                rennen[(int(r["year"]), int(r["round"]))].append(r)
    return rennen


def lade_rennen(f1db):
    out = {}
    with open(Path(f1db) / "f1db-races.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["year"]) in JAHRE_ANALYSE:
                out[(int(r["year"]), int(r["round"]))] = r
    return out


def team_zeiten(res, spalten):
    """{team: (beste Zeit, Reifen der besten Zeit)} ueber die Spalten."""
    best = {}
    for q in res:
        t = [int(q[s]) for s in spalten if q.get(s)]
        if t and q["tyreManufacturerId"]:
            m = min(t)
            if q["constructorId"] not in best or m < best[q["constructorId"]][0]:
                best[q["constructorId"]] = (m, q["tyreManufacturerId"])
    return best


def rennen_abstaende(res, jahr):
    """{team: (Abstand %, Reifen)}, Polezeit in ms."""
    if jahr == 2006:
        a = team_zeiten(res, ["q1Millis"])
        b = team_zeiten(res, ["q1Millis", "q2Millis"])
        teams = [c for c in a if c in b]
        if not teams:
            return {}, None
        ta, tb = min(a[c][0] for c in teams), min(b[c][0] for c in teams)
        gap = {c: ((a[c][0] / ta - 1) * 100 + (b[c][0] / tb - 1) * 100) / 2 for c in teams}
        return {c: (gap[c], b[c][1]) for c in teams}, tb
    best = team_zeiten(res, ["timeMillis"])
    if not best:
        return {}, None
    top = min(v[0] for v in best.values())
    return {c: ((v[0] / top - 1) * 100, v[1]) for c, v in best.items()}, top


def sammle(f1db):
    haupt = lade(f1db, "f1db-races-qualifying-results.csv")
    erste = lade(f1db, "f1db-races-qualifying-1-results.csv")
    rennen = lade_rennen(f1db)
    daten = defaultdict(dict)  # jahr -> rnd -> dict
    for (y, rd), res in sorted(haupt.items()):
        quelle, sitzung = res, "Quali"
        if y in (2003, 2004):
            quelle, sitzung = erste.get((y, rd), []), "Quali-1 (Freitag)"
        gaps, pole = rennen_abstaende(quelle, y)
        if len(gaps) < MIN_TEAMS_RENNEN:
            continue
        info = rennen[(y, rd)]
        daten[y][rd] = dict(gaps=gaps, pole=pole, gp=info["grandPrixId"], circuit=info["circuitId"],
                            layout=info["circuitLayoutId"], sitzung=sitzung)
    return daten


def permutationstest(res, tyres, ref, rng, n_max=20000):
    """Zweiseitiger p-Wert der Differenz Effekt(ref) - Effekt(Gegner); Labels der Teams mischen."""
    teams = list(res)
    nA = sum(1 for t in teams if tyres[t] == ref)
    vals = np.array([res[t] for t in teams])
    obs = abs(-(vals[[tyres[t] == ref for t in teams]].mean()) + vals[[tyres[t] != ref for t in teams]].mean())
    n = len(teams)
    from math import comb
    if comb(n, nA) <= n_max:
        sets = itertools.combinations(range(n), nA)
    else:
        sets = (tuple(rng.sample(range(n), nA)) for _ in range(n_max))
    cnt = tot = 0
    for s in sets:
        m = np.zeros(n, bool); m[list(s)] = True
        d = vals[~m].mean() - vals[m].mean()
        tot += 1
        cnt += abs(d) >= obs - 1e-12
    return cnt / tot


def pole_referenz(daten):
    pole_je = defaultdict(list)
    for y, rds in daten.items():
        for rd, d in rds.items():
            if d["pole"]:
                pole_je[d["layout"]].append(d["pole"])
    return pole_je


def saison_median(rd_daten, ausser=()):
    verl = defaultdict(list)
    for rd, d in rd_daten.items():
        if rd in ausser:
            continue
        for c, (g, _) in d["gaps"].items():
            verl[c].append(g)
    return {c: st.median(v) for c, v in verl.items() if len(v) >= MIN_RENNEN_TEAM}


def reste(rd_daten, med):
    return {rd: {c: (d["gaps"][c][0] - med[c], d["gaps"][c][1]) for c in d["gaps"] if c in med}
            for rd, d in rd_daten.items()}


def analysiere_jahr(jahr, rd_daten, rng, pole_je):
    # Durchgang 1: Median ueber alle Rennen, daraus Nass-Verdacht; Durchgang 2: Median nur aus trockenen Rennen
    med = saison_median(rd_daten)
    res_r = reste(rd_daten, med)
    streu = {rd: float(np.std([x for x, _ in r.values()])) for rd, r in res_r.items()}
    streu_median = st.median(streu.values())
    nass = {}
    for rd, d in rd_daten.items():
        ref = pole_je[d["layout"]]
        grund = []
        if len(ref) >= 3 and d["pole"] / st.median(ref) > NASS_POLE:
            grund.append(f"Pole {d['pole'] / st.median(ref) * 100 - 100:+.1f} % gegen Streckenmedian")
        if streu[rd] > NASS_STREUUNG * streu_median:
            grund.append(f"Streuung {streu[rd]:.2f} gegen Median {streu_median:.2f}")
        nass[rd] = grund
    med = saison_median(rd_daten, ausser={rd for rd, g in nass.items() if g})
    res_r = reste(rd_daten, med)
    streu = {rd: float(np.std([x for x, _ in r.values()])) for rd, r in res_r.items()}
    # Hersteller je Team (haeufigster) und Top-Team je Hersteller (kleinster Median)
    tyre_count = defaultdict(lambda: defaultdict(int))
    for d in rd_daten.values():
        for c, (_, ty) in d["gaps"].items():
            tyre_count[c][ty] += 1
    haupt_tyre = {c: max(tyre_count[c], key=tyre_count[c].get) for c in med}
    makers = sorted({t for c in med for t in tyre_count[c]})
    top = {}
    for m in makers:
        cand = [c for c in med if haupt_tyre[c] == m]
        if cand:
            top[m] = min(cand, key=lambda c: med[c])
    ref = "bridgestone"
    gegner = [m for m in makers if m != ref]
    gegner = gegner[0] if gegner else None
    # gepoolte Streuung innerhalb Hersteller, nur trockene Rennen
    ss = dof = 0
    for rd, r in res_r.items():
        if nass[rd]:
            continue
        for m in (ref, gegner):
            v = [x for x, ty in r.values() if ty == m]
            if len(v) >= 2:
                ss += sum((a - np.mean(v)) ** 2 for a in v); dof += len(v) - 1
    sigma_w = (ss / dof) ** 0.5 if dof else float("nan")
    out = {}
    for rd, r in sorted(res_r.items()):
        d = rd_daten[rd]
        A = {c: x for c, (x, ty) in r.items() if ty == ref}
        B = {c: x for c, (x, ty) in r.items() if ty == gegner}
        tyres = {c: ty for c, (x, ty) in r.items() if ty in (ref, gegner)}
        e = dict(round=rd, gp=d["gp"], circuit=d["circuit"], layout=d["layout"], sitzung=d["sitzung"], pole=d["pole"],
                 nA=len(A), nB=len(B), streuung=streu[rd], nass=nass[rd])
        if len(A) >= 1 and len(B) >= 1:
            eA, eB = -float(np.mean(list(A.values()))), -float(np.mean(list(B.values())))
            diff = eA - eB
            se = sigma_w * (1 / len(A) + 1 / len(B)) ** 0.5
            e.update(effekt={ref: eA, gegner: eB}, diff=diff, se=se, z=diff / se if se else 0.0,
                     p=permutationstest({c: r[c][0] for c in tyres}, tyres, ref, rng),
                     teams={ref: sorted(A), gegner: sorted(B)})
            A2 = [x for c, x in A.items() if c != top.get(ref)]
            B2 = [x for c, x in B.items() if c != top.get(gegner)]
            e["diff_ohne_top"] = (-float(np.mean(A2)) + float(np.mean(B2))) if A2 and B2 else None
            ta, tb = top.get(ref), top.get(gegner)
            e["diff_nur_top"] = (-A[ta] + B[tb]) if ta in A and tb in B else None
            e["res_top_ref"] = A.get(top.get(ref))
        out[rd] = e
    return dict(med=med, haupt_tyre=haupt_tyre, top=top, sigma_w=sigma_w, ref=ref, gegner=gegner, rennen=out,
                streu_median=streu_median)


def belastbar(e, nass):
    if "diff" not in e or nass:
        return False
    if min(e["nA"], e["nB"]) < R_MIN_TEAMS or abs(e["diff"]) < R_MIN_EFFEKT:
        return False
    if abs(e["z"]) < R_MIN_Z or e["p"] > R_MAX_P:
        return False
    o = e["diff_ohne_top"]
    if o is None or o * e["diff"] <= 0 or abs(o) < R_MIN_ANTEIL_OHNE_TOP * abs(e["diff"]):
        return False
    return True


def korrelation(x, y, rng, n=5000):
    x, y = np.array(x), np.array(y)
    if len(x) < 4:
        return None, None
    r = float(np.corrcoef(x, y)[0, 1])
    cnt = sum(abs(np.corrcoef(x, rng.permutation(y))[0, 1]) >= abs(r) for _ in range(n))
    return r, (cnt + 1) / (n + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--f1db", required=True)
    ap.add_argument("--jahre", nargs="*", type=int, help="nur diese Jahre schreiben (Standard alle mit Satz)")
    ap.add_argument("--bericht", help="Zusatzauswertung als JSON ablegen (Wiederholbarkeit, Nullvergleich)")
    ap.add_argument("--keine-ausgabe", action="store_true", help="nur rechnen und drucken")
    a = ap.parse_args()
    rng = random.Random(1)
    nrng = np.random.default_rng(1)
    daten = sammle(a.f1db)
    pole_je = pole_referenz(daten)
    ergebnis = {y: analysiere_jahr(y, daten[y], rng, pole_je) for y in JAHRE_ANALYSE if y in daten}
    bericht = {}
    for y, an in ergebnis.items():
        rs = [e for e in an["rennen"].values() if "diff" in e]
        for e in rs:
            e["belastbar"] = belastbar(e, bool(e["nass"]))
        trocken = [e for e in rs if not e["nass"]]
        d = np.array([e["diff"] for e in trocken]); se2 = np.mean([e["se"] ** 2 for e in trocken])
        z2 = np.mean([e["z"] ** 2 for e in trocken])
        p01 = np.mean([e["p"] <= 0.10 for e in trocken])
        tau = max(0.0, float(np.var(d, ddof=1) - se2)) ** 0.5
        du = [e["diff_ohne_top"] for e in trocken if e["diff_ohne_top"] is not None]
        dm = [e["diff"] for e in trocken if e["diff_ohne_top"] is not None]
        res_top = [e["res_top_ref"] for e in trocken if e.get("res_top_ref") is not None]
        dtop = [(e["diff"], -e["res_top_ref"]) for e in trocken if e.get("res_top_ref") is not None]
        b = dict(rennen=len(rs), trocken=len(trocken), nass=len(rs) - len(trocken), sigma_w=an["sigma_w"],
                 sd_diff=float(np.std(d, ddof=1)), se_mittel=float(se2 ** 0.5), mittel_z2=float(z2),
                 anteil_p10=float(p01), tau=tau, belastbar=sum(e["belastbar"] for e in rs),
                 top=an["top"], gegner=an["gegner"])
        if len(du) >= 4:
            b["r_voll_ohne_top"] = float(np.corrcoef(dm, du)[0, 1])
            b["sd_ohne_top"] = float(np.std(du, ddof=1))
        if len(dtop) >= 4:
            b["r_diff_ferrari"] = float(np.corrcoef(*zip(*dtop))[0, 1])
        nt = [e for e in trocken if e["diff_nur_top"] is not None]
        if len(nt) >= 4:
            b["r_voll_nur_top"] = float(np.corrcoef([e["diff"] for e in nt], [e["diff_nur_top"] for e in nt])[0, 1])
        # Saisonverlauf: Entwicklungs-/Formeffekt statt Streckeneffekt? Lag-1-Autokorrelation und Trend ueber die Runde
        dd = [(e["round"], e["diff"]) for e in sorted(trocken, key=lambda e: e["round"])]
        if len(dd) >= 6:
            v = [x for _, x in dd]
            b["autokorr_lag1"] = float(np.corrcoef(v[:-1], v[1:])[0, 1])
            b["r_runde"] = float(np.corrcoef([r for r, _ in dd], v)[0, 1])
            # lineare Entwicklung ueber die Saison abziehen (Reifenentwicklung/Teamform ist keine Streckeneigenschaft)
            k, c0 = np.polyfit([r for r, _ in dd], v, 1)
            for e in trocken:
                e["diff_tf"] = e["diff"] - (k * e["round"] + c0)
            rest = [e["diff_tf"] for e in trocken]
            b["steigung_pro_runde"] = float(k)
            b["tau_trendfrei"] = max(0.0, float(np.var(rest, ddof=2) - se2)) ** 0.5
            b["mittel_z2_trendfrei"] = float(np.mean([(e["diff_tf"] / e["se"]) ** 2 for e in trocken]))
        bericht[y] = b
        print(y, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in b.items()})
    # Wiederholbarkeit je Strecke
    wh = {}
    for variante, schluessel in (("voll", "diff"), ("ohne_top", "diff_ohne_top"), ("trendfrei", "diff_tf")):
        je = {}
        for y, an in ergebnis.items():
            je[y] = {e["circuit"]: e[schluessel] for e in an["rennen"].values()
                     if e.get(schluessel) is not None and not e["nass"]}
        for y1, y2 in itertools.combinations(sorted(je), 2):
            gem = sorted(set(je[y1]) & set(je[y2]))
            r, p = korrelation([je[y1][c] for c in gem], [je[y2][c] for c in gem], nrng)
            wh[f"{variante} {y1}-{y2}"] = dict(n=len(gem), r=r, p=p)
    for k, v in wh.items():
        print(k, v["n"], None if v["r"] is None else round(v["r"], 2), None if v["p"] is None else round(v["p"], 3))
    # Zusammenfassung ueber aufeinanderfolgende Jahre
    bericht["wiederholbarkeit"] = wh
    if a.bericht:
        Path(a.bericht).write_text(json.dumps(bericht, indent=1, default=str), encoding="utf-8")
    if a.keine_ausgabe:
        return
    for y in a.jahre or JAHRE_AUSGABE:
        an = ergebnis[y]
        rl = []
        for rd, e in sorted(an["rennen"].items()):
            if "diff" not in e:
                continue
            rl.append(dict(
                runde=rd, grand_prix=e["gp"], strecke=e["circuit"], streckenvariante=e["layout"], sitzung=e["sitzung"],
                effekt_pct={m: round(v, 3) for m, v in e["effekt"].items()},
                differenz_pct=round(e["diff"], 3),
                grip_pct_schaetzung=round(e["diff"] / GRIP_PRO_ZEIT, 2),
                teams_anzahl={m: len(t) for m, t in e["teams"].items()},
                teams=e["teams"],
                differenz_ohne_top_pct=None if e["diff_ohne_top"] is None else round(e["diff_ohne_top"], 3),
                rauschen=dict(se_pct=round(e["se"], 3), z=round(e["z"], 2), p_permutation=round(e["p"], 3)),
                nass_verdacht=e["nass"],
                belastbar=e["belastbar"]))
        doc = {
            "_quelle": "F1DB (CC BY 4.0), tools/reifenkrieg.py. Alle Werte in Prozent der Quali-Rundenzeit.",
            "_lesen": f"effekt_pct je Hersteller = minus mittlerer Rest seiner Teams gegen ihren Saison-Median (positiv = schneller als sonst). "
                      f"differenz_pct = Effekt {an['ref']} minus Effekt {an['gegner']}. grip_pct_schaetzung = differenz / {GRIP_PRO_ZEIT}: SCHAETZUNG, "
                      f"keine Messung (Kurvengeschwindigkeit ~ Wurzel aus Grip, etwa 60 % der Runde gripbegrenzt).",
            "_regel_belastbar": f"nicht nass; je Hersteller mindestens {R_MIN_TEAMS} Teams; |Differenz| mindestens {R_MIN_EFFEKT} %; "
                                f"|z| mindestens {R_MIN_Z} (Standardfehler aus gepoolter Streuung innerhalb Hersteller); Permutationstest p höchstens {R_MAX_P}; "
                                f"Differenz ohne das beste Team je Hersteller gleiches Vorzeichen und mindestens {R_MIN_ANTEIL_OHNE_TOP:.0%} der vollen Differenz.",
            "jahr": y,
            "referenz_hersteller": an["ref"], "gegner": an["gegner"],
            "top_team_je_hersteller": an["top"],
            "gepoolte_streuung_innerhalb_pct": round(an["sigma_w"], 3),
            "team_saison_median_abstand_pct": {c: round(v, 3) for c, v in sorted(an["med"].items(), key=lambda kv: kv[1])},
            "kennzahlen": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in bericht[y].items()},
            "rennen": rl,
        }
        (HERE.parent / "data" / f"reifen_{y}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        print("geschrieben", y, len(rl), "Rennen,", sum(r["belastbar"] for r in rl), "belastbar")


if __name__ == "__main__":
    main()
