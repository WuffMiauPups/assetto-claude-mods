"""Rohtelemetrie des Flugschreibers ansehen: Runden auflisten, zwei Runden abschnittsweise vergleichen.

  py -3.11 telemetrie.py <datei_tel.csv.gz>                         Runden je Auto auflisten
  py -3.11 telemetrie.py <datei> --a 0 --b 3                        beste vollständige Runde von Auto 0 gegen Auto 3
  py -3.11 telemetrie.py <datei> --a 3:5 --b 3:9 --abschnitte 50    Auto 3, Runde 5 gegen Runde 9
  py -3.11 telemetrie.py <datei> --a 0 --b 3 --png vergleich.png    zusätzlich als Bild
  py -3.11 telemetrie.py <datei> --aero 0                           Abtrieb und Luftwiderstand von Auto 0 nach Tempo

Spalten der Datei: t, i (Auto), runde (beendete Runden), rz (laufende Rundenzeit s), sp (Position auf der Strecke
0 bis 1), kmh, gas, bremse, lenk (Lenkradwinkel in Grad), gang, rpm, glat, glang (g), gier (rad/s), schwimm
(Schwimmwinkel in Grad), tc, abs, drs, je Rad 0 bis 3 (vorn links, vorn rechts, hinten links, hinten rechts):
sr (Schlupfverhältnis), nd (normierter Schlupf, über 1 = über dem Haftlimit), sa (Schräglaufwinkel), wr
(Radgeschwindigkeit km/h); wenn "Erweitert" an war, zusätzlich fw (Federweg mm), last (Radlast N), fx, fy (Reifenkraft
längs, quer in N), sprit, kers, turbo. Mit "Reifen": tk (Kerntemperatur), ti, tm, ta (Oberfläche innen, mitte, außen,
Grad C), p (Druck psi), tb (Bremse Grad C), dy (Wert des Reifenmodells quer, im SDK nicht beschrieben), wd (größte
Wasserdicke unter einem Rad, mm). Mit "Aero": bf0, bf1 (Bodenfreiheit vorn, hinten in mm), alv, alh, ad (Beiwerte des
Autos, roh), rho (Luftdichte), wcl0 bis wcl7 und wcd0 bis wcd7 (Auftriebs- und Widerstandsbeiwert je Flügel aus aero.ini,
Fläche eingerechnet, wcl negativ = Abtrieb; leer, wenn das Auto weniger Flügel hat). Welcher Flügel welcher ist, steht
in der .jsonl in der Zeile "aero". Runde n in der Datei ist die Runde, die läuft, während n Runden beendet sind.

--aero rechnet auf zwei Wegen, die sich gegenseitig prüfen:
  Flügel:   Kraft = 0,5 x rho x v² x Beiwert, über alle Flügel summiert (Formel ist Annahme aus der SDK-Beschreibung,
            Wind bleibt unberücksichtigt)
  Radlast:  Summe der vier Radlasten gegen den Staudruck 0,5 x rho x v², Gerade durch die ruhigen Messpunkte
            (Quer- und Längsbeschleunigung unter 0,3 g). Achsabschnitt = Gewicht, Steigung = wirksamer Abtriebsbeiwert.
            Kuppen, Senken und Überhöhung verfälschen einzelne Punkte, der Spritverbrauch das Gewicht.
"""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path

NAN = float("nan")


def lade(pfad):
    p = Path(pfad)
    roh = gzip.open(p, "rt", encoding="utf8") if p.suffix == ".gz" else open(p, encoding="utf8")
    with roh as f:
        zeilen = list(csv.DictReader(io.StringIO(f.read())))
    runden = defaultdict(list)
    for z in zeilen:
        try:
            runden[(int(z["i"]), int(z["runde"]))].append({k: float(v) if v != "" else NAN for k, v in z.items() if k})
        except (ValueError, TypeError):
            continue
    return runden


def aero(runden, auto):
    import numpy as np
    rs = [r for (i, _), x in sorted(runden.items()) if i == auto for r in x]
    if not rs:
        raise SystemExit(f"Auto {auto}: keine Zeilen in der Datei")
    if "rho" not in rs[0]:
        raise SystemExit("Die Datei hat keinen Aero-Block (im Fenster der App abgeschaltet oder Version vor 0.4)")
    sp = lambda k: np.array([r.get(k, NAN) for r in rs])
    kmh, rho = sp("kmh"), sp("rho")
    q = 0.5 * rho * (kmh / 3.6) ** 2
    cl = np.array([[r.get(f"wcl{k}", NAN) for k in range(8)] for r in rs])
    cd = np.array([[r.get(f"wcd{k}", NAN) for k in range(8)] for r in rs])
    if not np.isfinite(cl).any() or not (rho > 0).any():
        raise SystemExit(f"Auto {auto}: Aero-Spalten leer. CSP hat keine Physikwerte geliefert, siehe 'fehler'-Zeilen in der .jsonl")
    nfl = int(np.isfinite(cl).any(axis=0).sum())
    scl, scd = -np.nansum(cl, axis=1), np.nansum(cd, axis=1)
    ruhig = (np.abs(sp("glat")) < 0.3) & (np.abs(sp("glang")) < 0.3) & (kmh > 60) & (rho > 0)
    print(f"Auto {auto}: {len(rs)} Zeilen, {int(ruhig.sum())} ruhige (geradeaus, kaum Beschleunigung), {nfl} Flügel mit Werten")
    fit = None
    if "last0" in rs[0] and ruhig.sum() > 50 and np.ptp(q[ruhig]) > 500:
        vorn, hinten = sp("last0") + sp("last1"), sp("last2") + sp("last3")
        (bv, av), (bh, ah) = np.polyfit(q[ruhig], vorn[ruhig], 1), np.polyfit(q[ruhig], hinten[ruhig], 1)
        fit = (av, ah, bv, bh)
        print(f"Aus den Radlasten: Gewicht {(av + ah) / 9.81:.0f} kg (vorn {100 * av / (av + ah):.1f} %), wirksamer "
              f"Abtriebsbeiwert {bv + bh:.3f} m², davon vorn {100 * bv / (bv + bh):.1f} %")
        print(f"Aus den Flügeln:   mittlerer Abtriebsbeiwert {np.mean(scl[ruhig]):.3f} m², Widerstandsbeiwert {np.mean(scd[ruhig]):.3f} m², "
              f"Verhältnis {np.mean(scl[ruhig]) / max(np.mean(scd[ruhig]), 1e-9):.2f}")
    else:
        print("Kein Abgleich über Radlasten: Block 'Erweitert' fehlt oder zu wenige ruhige Messpunkte bei verschiedenem Tempo")
    print()
    print("  km/h  Punkte  Abtrieb kg  Abtrieb kg  Widerstand  Boden mm      Abtrieb je Flügel in kg")
    print("                 (Flügel)   (Radlast)        N     vorn hinten   " + " ".join(f"{k:6d}" for k in range(nfl)))
    for lo in range(50, 400, 25):
        m = (kmh >= lo) & (kmh < lo + 25) & (rho > 0)
        if m.sum() < 5:
            continue
        ab = np.mean(q[m] * scl[m]) / 9.81
        mr = m & ruhig
        last = f"{(np.mean(sp('last0')[mr] + sp('last1')[mr] + sp('last2')[mr] + sp('last3')[mr]) - fit[0] - fit[1]) / 9.81:10.0f}" if fit and mr.sum() >= 5 else "         –"
        je = " ".join(f"{np.nanmean(-q[m] * cl[m, k]) / 9.81:6.0f}" for k in range(nfl))
        print(f"{lo:3d}-{lo + 25:3d} {int(m.sum()):6d} {ab:10.0f}  {last}  {np.mean(q[m] * scd[m]):10.0f}  "
              f"{np.nanmean(sp('bf0')[m]):6.1f} {np.nanmean(sp('bf1')[m]):6.1f}   {je}")


def vollstaendig(rs):
    return rs and min(r["sp"] for r in rs) < 0.03 and max(r["sp"] for r in rs) > 0.97


def dauer(rs):
    return max(r["rz"] for r in rs)


def waehle(runden, text):
    if ":" in text:
        i, n = map(int, text.split(":"))
        return (i, n)
    i = int(text)
    kand = [(dauer(rs), k) for k, rs in runden.items() if k[0] == i and vollstaendig(rs)]
    if not kand:
        raise SystemExit(f"Auto {i}: keine vollständige Runde in der Datei")
    return min(kand)[1]


def abschnitte(rs, n):
    aus = [defaultdict(list) for _ in range(n)]
    for r in rs:
        b = min(int(r["sp"] * n), n - 1)
        for k in ("kmh", "gas", "bremse", "nd0", "nd1", "nd2", "nd3"):
            aus[b][k].append(r[k])
        aus[b]["lenk"].append(abs(r["lenk"]))
        vorn, hinten = min(r["wr0"], r["wr1"]), max(r["wr2"], r["wr3"])
        aus[b]["block"].append(1.0 if r["bremse"] > 0.1 and r["kmh"] > 40 and vorn < 0.8 * r["kmh"] else 0.0)
        aus[b]["spin"].append(1.0 if r["gas"] > 0.2 and r["kmh"] > 20 and hinten > 1.2 * r["kmh"] else 0.0)
    return [{k: sum(v) / len(v) for k, v in a.items()} for a in aus]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datei")
    ap.add_argument("--a", help="Auto oder Auto:Runde")
    ap.add_argument("--b", help="Auto oder Auto:Runde zum Vergleich")
    ap.add_argument("--abschnitte", type=int, default=40)
    ap.add_argument("--png")
    ap.add_argument("--aero", type=int, metavar="AUTO", help="Abtrieb und Luftwiderstand dieses Autos nach Tempo")
    a = ap.parse_args()
    runden = lade(a.datei)
    if a.aero is not None:
        aero(runden, a.aero)
        return
    if not a.a:
        print("Auto Runde  Zeilen  Dauer s  vollständig  Vmax  Vollgas %")
        for (i, n), rs in sorted(runden.items()):
            print(f"{i:4d} {n:5d} {len(rs):7d} {dauer(rs):8.2f}  {'ja' if vollstaendig(rs) else 'nein':11s} "
                  f"{max(r['kmh'] for r in rs):5.0f} {100 * sum(r['gas'] >= 0.98 for r in rs) / len(rs):9.1f}")
        return
    ka = waehle(runden, a.a)
    kb = waehle(runden, a.b) if a.b else None
    A = abschnitte(runden[ka], a.abschnitte)
    B = abschnitte(runden[kb], a.abschnitte) if kb else None
    print(f"A = Auto {ka[0]} Runde {ka[1]} ({dauer(runden[ka]):.2f} s)" + (f", B = Auto {kb[0]} Runde {kb[1]} ({dauer(runden[kb]):.2f} s)" if kb else ""))
    kopf = "Strecke %   kmh A  Gas A  Bremse A  Lenk A  Block A  Spin A"
    print(kopf + ("   kmh B  Gas B  Bremse B  Lenk B  Block B  Spin B   kmh A-B" if B else ""))
    for n, x in enumerate(A):
        if not x:
            continue
        s = f"{100 * n / a.abschnitte:5.1f}-{100 * (n + 1) / a.abschnitte:5.1f} {x['kmh']:6.0f} {x['gas']:6.2f} {x['bremse']:9.2f} {x['lenk']:7.0f} {x['block']:8.2f} {x['spin']:7.2f}"
        if B and B[n]:
            y = B[n]
            s += f"  {y['kmh']:6.0f} {y['gas']:6.2f} {y['bremse']:9.2f} {y['lenk']:7.0f} {y['block']:8.2f} {y['spin']:7.2f}  {x['kmh'] - y['kmh']:+8.0f}"
        print(s)
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, achsen = plt.subplots(4, 1, figsize=(14, 10), sharex=True)
        for k, farbe, name in ((ka, "tab:blue", "A"), (kb, "tab:orange", "B")):
            if not k:
                continue
            rs = sorted(runden[k], key=lambda r: r["sp"])
            x = [r["sp"] * 100 for r in rs]
            achsen[0].plot(x, [r["kmh"] for r in rs], color=farbe, label=f"{name}: Auto {k[0]} Runde {k[1]}")
            achsen[1].plot(x, [r["gas"] for r in rs], color=farbe)
            achsen[1].plot(x, [-r["bremse"] for r in rs], color=farbe, linestyle="--")
            achsen[2].plot(x, [r["lenk"] for r in rs], color=farbe)
            achsen[3].plot(x, [max(r["nd0"], r["nd1"]) for r in rs], color=farbe)
            achsen[3].plot(x, [-max(r["nd2"], r["nd3"]) for r in rs], color=farbe, linestyle="--")
        for ax, titel in zip(achsen, ("km/h", "Gas (oben), Bremse (unten, gestrichelt)", "Lenkradwinkel in Grad",
                                      "Schlupf über Haftlimit: vorn (oben), hinten (unten, gestrichelt); 1 = Limit")):
            ax.set_title(titel, loc="left", fontsize=9)
            ax.grid(alpha=0.3)
        achsen[0].legend()
        achsen[3].set_xlabel("Strecke in %")
        fig.tight_layout()
        fig.savefig(a.png, dpi=110)
        print(f"Bild geschrieben: {a.png}")


if __name__ == "__main__":
    main()
