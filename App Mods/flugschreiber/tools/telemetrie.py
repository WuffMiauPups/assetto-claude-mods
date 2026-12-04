"""Rohtelemetrie des Flugschreibers ansehen: Runden auflisten, zwei Runden abschnittsweise vergleichen.

  py -3.11 telemetrie.py <datei_tel.csv.gz>                         Runden je Auto auflisten
  py -3.11 telemetrie.py <datei> --a 0 --b 3                        beste vollständige Runde von Auto 0 gegen Auto 3
  py -3.11 telemetrie.py <datei> --a 3:5 --b 3:9 --abschnitte 50    Auto 3, Runde 5 gegen Runde 9
  py -3.11 telemetrie.py <datei> --a 0 --b 3 --png vergleich.png    zusätzlich als Bild

Spalten der Datei: t, i (Auto), runde (beendete Runden), rz (laufende Rundenzeit s), sp (Position auf der Strecke
0 bis 1), kmh, gas, bremse, lenk (Lenkradwinkel in Grad), gang, rpm, glat, glang (g), gier (rad/s), schwimm
(Schwimmwinkel in Grad), tc, abs, drs, je Rad 0 bis 3 (vorn links, vorn rechts, hinten links, hinten rechts):
sr (Schlupfverhältnis), nd (normierter Schlupf, über 1 = über dem Haftlimit), sa (Schräglaufwinkel), wr
(Radgeschwindigkeit km/h); wenn "Erweitert" an war, zusätzlich fw (Federweg mm), last (Radlast N), fx, fy (Reifenkraft
längs, quer in N), sprit, kers, turbo. Runde n in der Datei ist die Runde, die läuft, während n Runden beendet sind.
"""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path


def lade(pfad):
    p = Path(pfad)
    roh = gzip.open(p, "rt", encoding="utf8") if p.suffix == ".gz" else open(p, encoding="utf8")
    with roh as f:
        zeilen = list(csv.DictReader(io.StringIO(f.read())))
    runden = defaultdict(list)
    for z in zeilen:
        try:
            runden[(int(z["i"]), int(z["runde"]))].append({k: float(v) for k, v in z.items()})
        except (ValueError, TypeError):
            continue
    return runden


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
    a = ap.parse_args()
    runden = lade(a.datei)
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
