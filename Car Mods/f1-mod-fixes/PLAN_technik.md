# Plan: Technik-Tricks in die F1-Sätze einbauen

Stand 2026-12-04, nach erster Umsetzung und Gegenprüfung (Abschnitt "Stand der Umsetzung" am Ende). Grundlage: `research/technik_tricks_*.md`, Vorrang hat `research/technik_tricks_faktencheck.md`. Noch nichts davon ist gebaut. Werte mit (N) hat der Nutzer festgelegt, mit (S) sind Schätzungen, mit (B) aus einer Quelle belegt.

## Grundregel gegen Doppelzählung

Die Teamstärke ist der Saison-Median aus Q1/Q2 (`tools/quali_f1db.py`). Was die ganze Saison in Q1/Q2 wirkte, steckt darin. Zusätzlich gebaut wird deshalb nur:

1. was in Q3 anders war als in Q1/Q2 (Quali-Modus),
2. was sich mitten in der Saison änderte (Saisonstufe),
3. was nur das Fahrverhalten ändert und danach wieder auf dieselbe Rundenzeit kalibriert wird (F-Duct).

Hebel nach Ursache: Motor-Themen über Leistung, Fahrwerk/Aero/Reifen über Abtrieb. Beides schreibt `team_staerke.py` schon.

## Phase 0: Tests im Spiel (Nutzer), vor allem anderen

| Test | Frage | Vorgehen | Entscheidet über |
|---|---|---|---|
| T1 | Läuft ein Auto-Script (`script.lua` in `data.acd`) bei KI-Autos? | Testauto mit +30 % Zusatzmoment, Topspeed eines KI-Autos mit und ohne | Phase 3, 4 |
| T2 | Hat die App Physik-Zugriff? | Log-Zeile `[reliability] physics.allowed() = …` auf zwei Strecken lesen | Phase 3 (Ausweichweg), 6, 7 |
| T3 | Nutzt die KI Traktionskontrolle? | Ein Auto, `TRACTION_CONTROL` an/aus, je 5 KI-Runden, Rundenzeit und Abflüge | Phase 5 |
| T4 | Skala von `physics.setCarRestrictor` | Werte 0, 5, 10 setzen, Topspeed messen | nur falls T1 scheitert |

Claude schreibt dafür ein Test-Script und eine kurze Anleitung; das Ergebnis kommt ins README.

## Phase 1: Saisonstufen aus Daten (gebaut, im Spiel ungetestet)

`tools/stufen_bauen.py` rechnet die Abstände vor und nach einem Stichtag getrennt und schreibt `data/stufen_<satz>.json`; `tools/saison_stufen.py` schaltet jetzt Abtrieb und Leistung.

Gegenprobe: Teilt man die Rennen einer Saison zufällig in zwei Hälften, schwankt der Median-Abstand eines Teams in 95 % der Fälle um bis zu 0,4 Prozentpunkte. Nur größere Verschiebungen zählen.

| Satz | Stichtag | Ergebnis | Urteil |
|---|---|---|---|
| 1997 | ab Kanada (R7) | McLaren, Benetton, Jordan, Arrows holen 0,7 bis 1,3 Punkte auf Williams auf | behalten; es ist Williams' früher Vorsprung, nicht nur Brake-Steer |
| 2006 | ab Türkei (R14) | Renault, McLaren, Red Bull, Williams verlieren 0,5 bis 0,7 Punkte auf Ferrari | behalten; eher Ferraris Schlussspurt als nur der Mass Damper, nur fünf Rennen |
| 2013 | ab Deutschland (R9) | Red Bull und Mercedes unter 0,1 Punkten | verworfen, Rauschen |
| 2014 | ab Deutschland (R10) | nichts Eindeutiges | verworfen, Rauschen |
| 2018 | ab Kanada (R7) | trifft nicht einmal Toro Rosso/Honda | verworfen, Rauschen |
| 2019 | ab Austin (R19) | fest: Ferrari minus 20 PS (N) | behalten als Nutzerentscheidung; Quali-Daten zeigen keinen Einbruch |

Offen: 2026 (Verdichtung, Datum prüfen), 1998 (ein Rennen, nicht gebaut). Stufen nur auf Zuruf schalten. Nach einem neuen `team_staerke.py --apply` die `.basis`-Dateien im Autoordner löschen.

## Phase 2: Quali-Sprit 2003 und 2004 (erledigt)

- **2003 übernommen:** Abstände aus der Freitags-Session mit wenig Sprit (`qualifying-1` in F1DB), vier nasse Freitage ausgeschlossen (Brasilien, Kanada, Frankreich, USA). `teams_2003.json` ist neu gebaut, im Spielordner noch nicht angewendet.
- **2004 verworfen:** Die erste Session ergibt Williams 0,61 s vor Ferrari; die Spitze fuhr sie nicht voll. 2004 bleibt bei der Startaufstellung.
- Vorbehalt 2003: Am Freitag fuhren die Teams in WM-Reihenfolge, die Führenden also zuerst auf der schmutzigeren Strecke. Das kann die Spitze etwas benachteiligen (Jaguar liegt jetzt vor Toyota und BAR, real war es umgekehrt). Details in `research/quali_sprit_2003_2004.md`.

## Phase 3: Quali-Modus 2017 bis 2020 (nach T1)

Entscheidung des Nutzers (2026-12-04): Bonus nur für Mercedes-Motoren, kein Bonus für Renault und Honda. Ferrari nur 2019 mit 20 PS mehr, bis Austin.

Im Auto-Script: in Quali-Sessions konstante Zusatzleistung, als Drehmoment `ΔP / ω` mal Gaspedal über `ac.setExtraTorque`. Kundenteams wie das Werk (S). Ab Monza 2020 (R8) null.

Gebaut sind die datenbasierten Werte (`data/technik_2017.json` bis `technik_2020.json`): 2017 keiner, 2018 20 PS für Mercedes- und Ferrari-Motoren, 2019 10 PS, 2020 bis Monza 15 PS. Der Nutzer nannte zuerst 25 PS. Gegengeprüft mit `tools/quali_q3_gewinn.py` (F1DB): wie viel Mercedes von Q2 auf Q3 gegenüber Ferrari und Red Bull gewinnt, Median je Saison.

| Saison | gegen Ferrari | gegen Red Bull | entspricht etwa | Bemerkung |
|---|---|---|---|---|
| 2017 | 0,02 % | 0,04 % | 0 bis 5 PS | praktisch kein Q3-Gewinn messbar |
| 2018 | 0,07 % | 0,37 % | 20 PS gegen Red Bull, 0 gegen Ferrari | Ferrari legte in Q3 gleich viel zu wie Mercedes |
| 2019 | 0,18 % | 0,21 % | 10 PS | |
| 2020 bis R7 | 0,70 % (6 Rennen) | 0,27 % | 15 PS | |
| 2020 ab R8 | 0,25 % | 0,10 % | 5 PS | nach dem Verbot, Rückgang um 0,17 % |
| 2021 | 0,27 % | 0,07 % | – | ohne Quali-Modi: so groß ist das Rauschen der Methode |

Umrechnung: 1 % Abstand = 0,85 s; 0,16 s je Prozent Leistung (2017: 0,095). Die Methode überschätzt Mercedes eher, weil Mercedes Q2 oft auf härteren Reifen fuhr.

Folgerung (Empfehlung Claude): 25 PS nur für Mercedes sind nach diesen Daten in jedem Jahr zu viel. Passender wären 2017 0 bis 5, 2018 20, 2019 10, 2020 bis Monza 15 PS. 2018 bräuchte Ferrari denselben Bonus wie Mercedes, sonst liegt Ferrari in der Quali rund 0,3 s zu weit hinten.

Ferrari 2019: `teams_2019.json` führt Ferrari schon mit 1020 PS gegen 1000 PS bei Mercedes; die 20 PS sind also enthalten, und `team_staerke.py` gibt dem Auto dafür entsprechend weniger Abtrieb. Neu ist nur die Stufe ab Austin (R19): minus 20 PS, rund 0,3 s. Vorbehalt: In den Quali-Daten von R19 bis R21 ist kein Einbruch zu sehen (drei Rennen, Ferrari in Q2 sogar vor Mercedes); der Einbruch betraf vor allem die Rennpace in Austin.

Ausweichweg, falls T1 scheitert und T2 gelingt: Basisleistung um den Bonus anheben und im Rennen per `physics.setCarRestrictor` in der App `reliability` zurücknehmen (in das dortige `max(...)` einbauen, braucht T4).

Eingriff: die `data.acd` der Mercedes-motorisierten Team-Autos 2017 bis 2020 neu packen (drei Teams je Jahr), vorher `.bak`. Vorhandene `script.lua` der RSS-Autos per Hook erweitern (wie `mechanical-failures/tools/install.py`).

## Phase 4: F-Duct 2010 (Script gebaut, Einbau erst nach T1 und T4)

Gebaut ist Weg A: Heckflügel-Widerstand und -Abtrieb sinken bei Gas über 95 %, kleinem Lenkwinkel und über 200 km/h (`script/technik.lua`, Plan `data/technik_2010.json`). Wirkt bei KI und Spieler gleich, braucht keine Zonen. Weg B (DRS-Taste) bleibt als spätere Ergänzung.

Vor dem Einbau zu klären:

- **T4:** ob `ac.setWingGain` Multiplikatoren oder absolute Werte erwartet. Bei absoluten Werten würde der F-Duct den Flügel dauerhaft verstellen.
- **McLaren 2010** hat den F-Duct schon fest im Auto (Heckflügel-CD x0,81, 7. Gang, CL x0,985) und bekommt keinen Script-F-Duct.
- **Autos mit mechanical-failures-Hook** bekommen keinen F-Duct; Dirty Air steuert dieselben Flügel und würde ihn überschreiben. Der Installer verweigert das.
- Startwerte CD x0,90 / CL x0,85 sind Schätzungen; Ziel plus 5 bis 6 km/h (B). Danach Basis-Luftwiderstand so anheben, dass die Rundenzeit gleich bleibt.

## Phase 5: Fahrhilfen (nach T3)

Nur wenn die KI sie nutzt: `electronics.ini` je Jahr. TC an für 1993 und 2001 (ab Spanien) bis 2007, aus für 1994 bis 2000 und ab 2008. Für das Spielerauto unabhängig vom Test sinnvoll. Benetton 1994 bleibt ohne TC (unbewiesen), auf Wunsch als eigene Variante.

## Phase 6: Startstärke (nach T2)

App: in den ersten Sekunden nach dem Start `physics.setExtraAIGrip` je Auto. Wirkt nur bei der KI. Werte aus Daten: Startplatz gegen Position nach Runde 1 je Team und Saison (API aus `quali_abstaende.py`, Rundendaten ab 1996; Verfügbarkeit prüfen). Bekannte Fälle zur Kontrolle: Renault 2005/06 (Ursache unbewiesen), Ferrari 2026 (kleiner Turbo, B).

## Phase 7: Reifenkrieg je Hersteller und Strecke (untersucht, gestrichen)

`tools/reifenkrieg.py`, `research/reifenkrieg.md`: Im einzelnen Rennen ist der Unterschied zwischen den Reifenherstellern echt (0,65 bis 1,6 % Rundenzeit, 30 % der trockenen Rennen über dem Rauschen). Er wiederholt sich aber nicht an derselben Strecke (Korrelation zwischen den Jahren +0,02). Ein fester Zuschlag je Strecke würde oft in die falsche Richtung zeigen.

## Wird nicht gebaut

| Thema | Grund |
|---|---|
| Zuverlässigkeit je Team | gibt es schon: `reliability` nutzt Ausfallquoten je Team aus F1DB |
| Blasdiffusor 2010/11 | galt die ganze Saison, steckt im Abstand; Verbot 2011 nur ein Rennen und zurückgenommen; keine belegte Zahl |
| Mass Damper, FRIC, aktives Fahrwerk als Mechanik | Wirkung über Stufen (Phase 1), Mechanik für die KI nicht spürbar |
| DAS 2020, Ferrari-Doppelbatterie 2018, Mini-DRS 2024 | keine Zahl oder nur Hundertstel |
| Radstände je Auto | bleiben vereinheitlicht |
| Reifenkrieg je Strecke | Effekt nicht wiederholbar (Phase 7) |
| Saisonstufen 2013, 2014, 2018 | Verschiebungen im Rauschen (Phase 1) |

## Stand der Umsetzung (2026-12-04)

Im Spiel gelaufen ist nichts. Geprüft wurde statisch: Lua-Syntax, SDK-Namen gegen `Tools/csp-reference/lua-sdk`, Installer-Selbsttest mit nachgebauten Autoordnern, Stufenrechnung gegen F1DB nachgerechnet.

| Teil | Dateien | Stand |
|---|---|---|
| Tests | `TEST_technik.md`, `data/technik_test.json` | wartet auf den Nutzer (T1 bis T4) |
| Auto-Script | `script/technik.lua`, `tools/technik_script.py` | gebaut, nicht installiert |
| Quali-Modus | `data/technik_2017.json` bis `2020.json` | Pläne fertig, Einbau nach T1 |
| F-Duct | `data/technik_2010.json` | Plan fertig, Einbau nach T1 und T4 |
| Saisonstufen | `tools/stufen_bauen.py`, `data/stufen_1997.json`, `stufen_2006_cim.json`, `stufen_2019.json` | fertig, nicht angewendet |
| Quali-Sprit | `data/teams_2003.json` | Plan neu, nicht angewendet |
| Phase 5, 6 | – | offen, nach T2 und T3 |

Bekannte Falle: `mechanical-failures\tools\install.py --pack` packt die `data.acd` aus einem entpackten `data`-Ordner neu und entfernt dabei das Technik-Script ohne Meldung. Reihenfolge: erst mechanical-failures, dann Technik-Script.

## Reihenfolge

1. Nutzer: Tests T1 bis T4 nach `TEST_technik.md`.
2. Je nach T1: Quali-Modus 2018 bis 2020 einbauen, Quali gegen KI prüfen.
3. Je nach T4: F-Duct 2010 einbauen und mit Topspeed kalibrieren.
4. `teams_2003.json` anwenden und im Spiel prüfen.
5. Phase 5 und 6 nach T2 und T3.
