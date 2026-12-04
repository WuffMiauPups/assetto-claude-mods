"""Flugschreiber-Dateien auswerten: je Session eine Tabelle je Auto, Vergleich mit dem Teamstärke-Plan, Ereignisse.

  py -3.11 auswerten.py <Ordner oder .jsonl-Dateien> [--out auswertung.md] [--mit-spieler]

Saubere Runde: Zeit > 0, gültig, kein Boxenbesuch, höchstens 3 % über der eigenen Bestzeit.
Teamvergleich: Wenn die Autos der Session in einem Plan `Car Mods/f1-mod-fixes/data/teams_*.json` stehen, wird der
gemessene Abstand je Team (Median der sauberen Runden und Bestzeit, nur KI-Autos) neben den Soll-Abstand gestellt.
Soll und Ist sind auf eine 85-s-Runde umgerechnet und beziehen sich auf das Team mit dem kleinsten Soll-Abstand
unter den anwesenden Teams.
"""
import argparse
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PLAENE = REPO / "Car Mods" / "f1-mod-fixes" / "data"
REF_RUNDE = 85.0


def zeit(ms):
    if not ms or ms <= 0:
        return "-"
    m, s = divmod(ms / 1000, 60)
    return f"{int(m)}:{s:06.3f}"


def fmt(x):
    return "-" if x is None else f"{x:.2f}"


def lade(pfad):
    ev = []
    for n, zeile in enumerate(Path(pfad).read_text(encoding="utf8", errors="replace").splitlines(), 1):
        if not zeile.strip():
            continue
        try:
            ev.append(json.loads(zeile))
        except json.JSONDecodeError:
            ev.append({"e": "kaputt", "zeile": n})
    return ev


def plaene():
    """Ordnername -> Liste (Plan-Datei, Team, Soll-Abstand in s)."""
    aus = defaultdict(list)
    for f in sorted(PLAENE.glob("teams_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf8"))
        except (OSError, json.JSONDecodeError):
            continue
        for key, t in (d.get("teams") or {}).items():
            if not isinstance(t, dict) or "abstand" not in t:
                continue
            ordner = t.get("ordner") or (f"{d['quelle']}_{key}" if d.get("quelle") else None)
            if ordner:
                aus[ordner.lower()].append((f.name, key, float(t["abstand"])))
    return aus


def saubere(runden):
    gut = [r for r in runden if r.get("ms", 0) > 0 and r.get("ok") is not False and not r.get("box")]
    if not gut:
        return [], 0
    best = min(r["ms"] for r in gut)
    return [r for r in gut if r["ms"] <= best * 1.03], best


def session(pfad, mit_spieler, plan_index):
    ev = lade(pfad)
    start = next((e for e in ev if e["e"] == "start"), {})
    autos = {e["i"]: e for e in ev if e["e"] == "auto"}
    runden = defaultdict(list)
    for e in ev:
        if e["e"] == "runde":
            runden[e["i"]].append(e)
    ereignisse = [e for e in ev if e["e"] == "ereignis"]
    wetter = [e["w"] for e in ev if e["e"] == "wetter"] + [e["w"] for e in ev if e["e"] == "runde" and "w" in e]
    z = [f"## {Path(pfad).name}", ""]
    if not start:
        return z + ["Keine Startzeile, Datei unvollständig.", ""]
    z += [f"- {start.get('typ')} auf {start.get('strecke')} / {start.get('layout')}, {start.get('autos')} Autos, "
          f"CSP {start.get('csp')} (Build {start.get('build')}), Physik-Zugriff der App: **{start.get('physik')}**, "
          f"Dateizugriff: {start.get('io')}"]
    if wetter:
        sp = list(zip(*wetter))
        z.append(f"- Wetter: Regen {min(sp[0]):.2f} bis {max(sp[0]):.2f}, Nässe {min(sp[1]):.2f} bis {max(sp[1]):.2f}, "
                 f"Wasser {min(sp[2]):.2f} bis {max(sp[2]):.2f}, Streckengrip {min(sp[3]):.3f} bis {max(sp[3]):.3f}")
    for m in (e for e in ev if e["e"] == "marke"):
        z.append(f"- Markierung bei t={m.get('t')}: {m.get('text')}")
    kaputt = sum(e["e"] == "kaputt" for e in ev)
    if kaputt:
        z.append(f"- {kaputt} Zeilen nicht lesbar")
    z.append("")

    daten = {}
    for i, a in autos.items():
        rs = runden.get(i, [])
        gut, best = saubere(rs)
        verschl = [(1 - sum(r["verschleiss"]) / 4) for r in rs if r.get("verschleiss")]
        folge = []
        for r in rs:
            if not folge or folge[-1] != r.get("kurz"):
                folge.append(r.get("kurz"))
        daten[i] = {
            "a": a, "n": len(rs), "best": best, "median": st.median(r["ms"] for r in gut) if gut else 0, "ngut": len(gut),
            "vmax": max((r.get("vmax", 0) for r in rs), default=0),
            "vmed": st.median(r["vmax"] for r in gut) if gut else 0,
            "folge": ">".join(str(x) for x in folge) or (a.get("mischungen") and str(a.get("mi"))) or "-",
            "stopps": sum(e["typ"] == "box_an" and e["i"] == i for e in ereignisse),
            "neben": sum(e["typ"] == "neben" and e["i"] == i for e in ereignisse),
            "kontakt": sum(e["typ"] == "kontakt" and e["i"] == i for e in ereignisse),
            "verschleiss": (verschl[-1] - verschl[0]) / (len(verschl) - 1) * 100 if len(verschl) > 1 else None,
            "verbrauch": st.median(r["verbrauch"] for r in gut if r.get("verbrauch", 0) > 0) if any(r.get("verbrauch", 0) > 0 for r in gut) else None,
            "pos": rs[-1].get("pos") if rs else a.get("pos"),
        }
    schnellste = min((d["best"] for d in daten.values() if d["best"]), default=0)
    z += ["| Pos | Nr | Auto | Fahrer | KI | Runden (sauber) | Bestzeit | Rückstand | Median sauber | Vmax (Median) | Mischungen | Stopps | neben | Kontakte | Verschleiß %/Runde | Sprit l/Runde |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, d in sorted(daten.items(), key=lambda kv: (kv[1]["pos"] or 99, kv[0])):
        a = d["a"]
        rueck = f"+{(d['best'] / schnellste - 1) * 100:.2f} %" if d["best"] and schnellste else "-"
        z.append(f"| {d['pos']} | {i} | {a.get('id')} | {a.get('fahrer')} | {'ja' if a.get('ki') else 'nein'} | {d['n']} ({d['ngut']}) | "
                 f"{zeit(d['best'])} | {rueck} | {zeit(d['median'])} | {d['vmax']:.0f} ({d['vmed']:.0f}) | {d['folge']} | {d['stopps']} | "
                 f"{d['neben']} | {d['kontakt']} | {fmt(d['verschleiss'])} | {fmt(d['verbrauch'])} |")
    z.append("")

    # Fahrweise: Median der sauberen Runden je Auto, Zähler als Mittel je Runde
    def fw(rs, feld, mittel=False):
        werte = [r["f"][feld] for r in rs if isinstance(r.get("f"), dict) and feld in r["f"]]
        if not werte:
            return "-"
        return f"{(sum(werte) / len(werte)) if mittel else st.median(werte):.1f}"
    if any(isinstance(r.get("f"), dict) for rs in runden.values() for r in rs):
        z += ["Fahrweise (saubere Runden; Anteile in % der Zeit auf der Strecke, Zähler je Runde, Zeiten in s je Runde):", "",
              "| Nr | Auto | KI | Vollgas | Teilgas | Rollen | Bremse | Blockierer | Durchdreher | quer | vorn über Limit | hinten über Limit | TC | ABS | Begrenzer | Lenkwinkel max | g quer | g Bremse | Vmin |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for i, d in sorted(daten.items(), key=lambda kv: (kv[1]["pos"] or 99, kv[0])):
            gut, _ = saubere(runden.get(i, []))
            if not gut:
                continue
            z.append(f"| {i} | {d['a'].get('id')} | {'ja' if d['a'].get('ki') else 'nein'} | " + " | ".join(
                [fw(gut, k) for k in ("vollgas", "teilgas", "rollen", "bremse")]
                + [fw(gut, k, True) for k in ("block_n", "spin_n", "quer_n")]
                + [fw(gut, k) for k in ("limit_v", "limit_h", "tc", "abs", "begrenzer", "lenk", "glat", "gbrems", "vmin")]) + " |")
        z.append("")
        orte = defaultdict(lambda: defaultdict(list))
        for e in ereignisse:
            if e["typ"] in ("blockiert", "durchdreher", "quer", "neben"):
                orte[e["typ"]][int((e.get("von", e.get("sp", 0)) or 0) * 50)].append(e["i"])
        if orte:
            z += ["Wo es passiert (Strecke in 2-%-Abschnitten, die häufigsten Stellen):", ""]
            for typ, bins in orte.items():
                top = sorted(bins.items(), key=lambda kv: -len(kv[1]))[:6]
                z.append(f"- {typ}: " + ", ".join(f"{b * 2}-{b * 2 + 2} % ({len(v)}x, {len(set(v))} Autos)" for b, v in top))
            z.append("")

    # Mischungen je Auto, wie CSP sie meldet (einmal je verschiedener Liste)
    listen = defaultdict(list)
    for i, a in autos.items():
        text = "; ".join(f"{m['i']}:{m['k']} ({m['n']})" for m in a.get("mischungen") or [])
        listen[text].append(a.get("id"))
    z.append("Mischungen laut CSP:")
    for text, ids in listen.items():
        z.append(f"- {', '.join(sorted(set(ids)))}: {text or 'keine gemeldet'}")
    regen_start = sum(1 for a in autos.values() if a.get("regenreifen"))
    z += [f"- KI-Autos mit Regenreifen beim Start der Session: {regen_start} von {sum(1 for a in autos.values() if a.get('ki'))}", ""]

    # Tempo nach Nässe und Mischung (nur wenn es nass war): Grundlage für Wechselpunkte
    if wetter and max(w[2] for w in wetter) > 0.01:
        stufen = [(0.005, "trocken"), (0.1, "Wasser bis 0,10"), (0.3, "Wasser bis 0,30"), (9, "Wasser über 0,30")]
        gruppen = defaultdict(list)
        for i, rs in runden.items():
            for r in rs:
                if r.get("ms", 0) > 0 and not r.get("box") and r.get("w") and autos.get(i, {}).get("ki"):
                    stufe = next(name for grenze, name in stufen if r["w"][2] <= grenze)
                    gruppen[(stufe, r.get("kurz"))].append(r["ms"])
        if gruppen:
            trocken = min((st.median(v) for (s, _), v in gruppen.items() if s == "trocken"), default=0)
            z += ["Tempo der KI nach Nässe und Mischung (Wasserstand am Rundenende, ohne Boxenrunden):", "",
                  "| Nässe | Mischung | Runden | Median | gegen trocken |", "|---|---|---|---|---|"]
            for name in (n for _, n in stufen):
                for (s, kurz), v in sorted(gruppen.items(), key=lambda kv: str(kv[0][1])):
                    if s == name:
                        m = st.median(v)
                        z.append(f"| {s} | {kurz} | {len(v)} | {zeit(m)} | {f'{m / trocken * 100:.1f} %' if trocken else '-'} |")
            z.append("")

    # Teamvergleich
    treffer = Counter()
    for a in autos.values():
        for plan, _, _ in plan_index.get(str(a.get("id")).lower(), []):
            treffer[plan] += 1
    if treffer:
        plan = treffer.most_common(1)[0][0]
        teams = defaultdict(lambda: {"soll": None, "best": [], "med": [], "vmax": []})
        for i, d in daten.items():
            a = d["a"]
            if not a.get("ki") and not mit_spieler:
                continue
            for p, key, soll in plan_index.get(str(a.get("id")).lower(), []):
                if p == plan:
                    t = teams[key]
                    t["soll"] = soll
                    if d["best"]:
                        t["best"].append(d["best"]); t["med"].append(d["median"]); t["vmax"].append(d["vmed"])
        teams = {k: t for k, t in teams.items() if t["best"]}
        if len(teams) >= 2:
            ref = min(teams, key=lambda k: teams[k]["soll"])
            rb, rm, rs_ = min(teams[ref]["best"]), min(teams[ref]["med"]), teams[ref]["soll"]
            z += [f"Teamvergleich mit `{plan}` (Bezug {ref}, alles auf {REF_RUNDE:.0f}-s-Runde, {'mit' if mit_spieler else 'ohne'} Spieler-Auto):", "",
                  "| Team | Autos | Soll s | Ist s (Median) | Abweichung s | Ist s (Bestzeit) | Vmax Median |", "|---|---|---|---|---|---|---|"]
            for k, t in sorted(teams.items(), key=lambda kv: kv[1]["soll"]):
                soll = t["soll"] - rs_
                ist_m = (min(t["med"]) / rm - 1) * REF_RUNDE
                ist_b = (min(t["best"]) / rb - 1) * REF_RUNDE
                z.append(f"| {k} | {len(t['best'])} | {soll:.2f} | {ist_m:+.2f} | {ist_m - soll:+.2f} | {ist_b:+.2f} | {st.median(t['vmax']):.0f} |")
            z += ["", "Abweichung positiv: Team im Spiel langsamer als geplant. Unter etwa 0,15 s ist das bei wenigen Runden Rauschen (Schätzung).", ""]

    # Ereignisse
    wichtig = [e for e in ereignisse if e["typ"] in ("mischung", "regenreifen", "ausfall", "motor", "box_ab")]
    if wichtig:
        z += ["Ereignisse (Reifen, Box, Ausfälle):", "", "| t | Auto | Runde | Ereignis | Wetter (Regen/Nässe/Wasser) |", "|---|---|---|---|---|"]
        for e in wichtig[:120]:
            a = autos.get(e["i"], {})
            w = e.get("w")
            if e["typ"] == "mischung":
                was = f"Mischung {e.get('von')} -> {e.get('mi')} ({e.get('kurz')})"
            elif e["typ"] == "regenreifen":
                was = f"Regenreifen {'an' if e.get('an') else 'aus'}"
            elif e["typ"] == "box_ab":
                was = f"Standzeit {e.get('dauer')} s"
            elif e["typ"] == "ausfall":
                was = f"Ausfall {'ja' if e.get('an') else 'aufgehoben'}, Motor {e.get('motor')}, Schaden {e.get('schaden')}"
            else:
                was = "Motor defekt"
            z.append(f"| {e.get('t')} | {e['i']} {a.get('id')} | {e.get('runde')} | {was} | {'/'.join(f'{x:.2f}' for x in w[:3]) if w else ''} |")
        if len(wichtig) > 120:
            z.append(f"| | | | ... {len(wichtig) - 120} weitere | |")
        z.append("")

    csplog = Path(str(pfad)[:-len(".jsonl")] + "_csplog.txt")
    if csplog.is_file():
        zeilen = [x for x in csplog.read_text(encoding="utf8", errors="replace").splitlines() if x.strip()]
        tags = Counter(t for x in zeilen for t in ("[technik]", "[reliability]", "[failures]") if t in x)
        fehler = [x for x in zeilen if "error" in x.lower()]
        z.append(f"CSP-Log anderer Scripts: {len(zeilen)} Zeilen ({', '.join(f'{k} {v}' for k, v in tags.items()) or 'keine markierten'}), "
                 f"{len(fehler)} Zeilen mit 'error'.")
        z += ["", "```"] + [x[:300] for x in zeilen if "[technik]" in x or "[reliability] physics" in x][:40] + [x[:300] for x in fehler[:15]] + ["```", ""]
    tel = Path(str(pfad)[:-len(".jsonl")] + "_tel.csv.gz")
    if tel.is_file():
        z += [f"Rohtelemetrie: `{tel.name}` ({tel.stat().st_size / 1e6:.1f} MB gepackt), auswerten mit `tools/telemetrie.py`.", ""]
    return z


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pfade", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--mit-spieler", action="store_true", help="Spieler-Auto im Teamvergleich mitzählen")
    a = ap.parse_args()
    dateien = []
    for p in map(Path, a.pfade):
        dateien += sorted(p.rglob("*.jsonl")) if p.is_dir() else [p]
    if not dateien:
        raise SystemExit("keine .jsonl-Dateien gefunden")
    index = plaene()
    z = ["# Auswertung Flugschreiber", ""]
    for f in dateien:
        z += session(f, a.mit_spieler, index)
    text = "\n".join(z) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf8")
        print(f"{len(dateien)} Sessions ausgewertet, geschrieben nach {a.out}")
    else:
        sys.stdout.reconfigure(encoding="utf8")
        print(text)


if __name__ == "__main__":
    main()
