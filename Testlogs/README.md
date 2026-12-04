# Testlogs

Hier landen die Daten aus Testfahrten, je Test ein Ordner `<Datum_Uhrzeit>_<Name>/`. Angelegt werden sie mit
`App Mods/flugschreiber/Testlogs einsammeln.bat` (oder `tools/sammeln.py`), aufgezeichnet von der App Flugschreiber.

Inhalt eines Ordners:

| Datei | Inhalt |
|---|---|
| `*.jsonl` | eine Session, eine Zeile je Ereignis (Format im README der App) |
| `*_tel.csv.gz` | Rohtelemetrie gewählter Autos (Lenkung, Pedale, Schlupf je Rad), lesbar mit `tools/telemetrie.py` |
| `*_csplog.txt` | Zeilen anderer Scripts aus dem CSP-Log dieser Session (`[technik]`, `[reliability]`, Fehler) |
| `csplog_aktuell.txt` | dieselbe Auswahl aus dem CSP-Log zum Zeitpunkt des Einsammelns |
| `race_out.json` | Ergebnis der letzten Session, wie AC es schreibt |
| `zustand.md` | was im Spielordner installiert war (Apps, RARE, je Auto Gewicht, Sicherung, Technik-Script) |
| `notiz.md` | Name des Tests und Beobachtung des Fahrers |
| `auswertung.md` | automatische Auswertung, neu erzeugbar mit `tools/auswerten.py <Ordner>` |

Benutzerpfade sind durch `<nutzer>` ersetzt, der Spielername durch `Spieler`.
