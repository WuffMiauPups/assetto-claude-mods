# Plan: Technik-Tricks in die F1-Sätze einbauen

Stand 2026-12-04. Grundlage: `research/technik_tricks_*.md`, Vorrang hat `research/technik_tricks_faktencheck.md`. Noch nichts davon ist gebaut. Werte mit (N) hat der Nutzer festgelegt, mit (S) sind Schätzungen, mit (B) aus einer Quelle belegt.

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

## Phase 1: Saisonstufen aus Daten

Statt Pressezahlen: `quali_f1db.py --runden a b` rechnet die Abstände vor und nach einem Stichtag getrennt, daraus entsteht je Satz eine `data/stufen_<satz>.json` wie 2009. Das braucht keinen Spieltest und keine Zahl aus der Presse, auch FRIC (hydraulisch gekoppelte Federung vorn/hinten, hält das Auto waagerecht) ist so abbildbar.

| Satz | Stichtag | Anlass | Hebel |
|---|---|---|---|
| 1997 | ab Kanada (R7) | McLaren Brake-Steer, 0,3 s laut Newey (B) | Abtrieb |
| 1998 | nur R1 gegen Rest | Brake-Steer-Verbot vor Brasilien; betrifft ein Rennen, niedrige Priorität | Abtrieb |
| 2006 | ab Türkei (R14) | Mass-Damper-Verbot, Renault 0,3 s (B, Teamaussage), Ferrari kleiner | Abtrieb |
| 2013 | ab Deutschland (R9) | Pirelli zurück auf Kevlar-Gürtel, ab Ungarn neue Spezifikation | Abtrieb |
| 2014 | ab Deutschland (R10) | FRIC-Verbot | Abtrieb |
| 2018 | ab Kanada (R7) | Motor-Ausbaustufen (Honda Spec 2, Ferrari) | Leistung |
| 2020 | ab Monza (R8) | Party-Mode-Verbot, siehe Phase 3 | Leistung |
| 2026 | ab 1.6. (Datum prüfen) | Mercedes-Verdichtung, höchstens 10–15 PS (S) | Leistung |

Regeln: mindestens fünf Rennen je Seite, sonst fester Wert aus dem Katalog mit (S). Stufe nur übernehmen, wenn die Verschiebung eines Teams größer als 0,1 Prozentpunkte ist. Zu tun: `saison_stufen.py` kann bisher nur `CL_GAIN`, braucht zusätzlich Leistung.

Sonderfall Ferrari 2019: Stichtag Austin (R19) lässt nur drei Rennen, also fester Wert, siehe Phase 3.

Motor-Ausbaustufen weiterer Jahre (2015 Ferrari, 2019 Honda Spec 3) laufen über dieselbe Methode, sobald der Satz existiert.

## Phase 2: Quali-Sprit 2003 und 2004

2003 und 2004 wurde die gewertete Runde mit Rennsprit gefahren, etwa 0,3 s je 10 kg (B, streckenabhängig). In beiden Jahren gab es aber eine erste Session mit wenig Sprit (2003 Freitag, 2004 erster Durchgang). Plan: Abstände aus dieser Session rechnen statt aus der Startaufstellung.

Zu prüfen: ob F1DB diese Session als eigene Tabelle führt (`qualifying-1-results`). Risiko 2004: einzelne Fahrer fuhren die erste Session absichtlich langsam; der Median dämpft das. 2005 gibt es als Satz nicht.

## Phase 3: Quali-Modus 2017 bis 2020 (nach T1)

Entscheidung des Nutzers (2026-12-04): Bonus nur für Mercedes-Motoren, kein Bonus für Renault und Honda. Ferrari nur 2019 mit 20 PS mehr, bis Austin.

Im Auto-Script: in Quali-Sessions konstante Zusatzleistung, als Drehmoment `ΔP / ω` mal Gaspedal über `ac.setExtraTorque`. Kundenteams wie das Werk (S). Ab Monza 2020 (R8) null.

Wie groß der Bonus sein soll, ist offen. Der Nutzer nennt 25 PS. Gegengeprüft mit `tools/quali_q3_gewinn.py` (F1DB): wie viel Mercedes von Q2 auf Q3 gegenüber Ferrari und Red Bull gewinnt, Median je Saison.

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

## Phase 4: F-Duct 2010 (nach T1)

Zwei Wege, erst A, B als Ergänzung:

- **A, automatisch per Script:** Heckflügel-Widerstand und -Abtrieb sinken, wenn Gas über 95 %, Lenkwinkel klein und Tempo über etwa 200 km/h (`ac.setWingGain`). Wirkt bei KI und Spieler gleich, braucht keine Zonen.
- **B, als DRS-Taste:** `drs.ini` ohne Animation. Die KI öffnet DRS in jeder Zone der Strecke, der Spieler per Taste. Braucht `drs_zones.ini` je Strecke; RARE würde die Ein-Sekunden-Regel anwenden und muss für 2010 aus sein. Voraussetzung: der DRS-Test des F2004 ist bestanden.

Ziel: plus 5 bis 6 km/h Topspeed (B), geprüft mit `topspeed.py`. Danach Basis-Luftwiderstand so anheben, dass die Rundenzeit auf der Referenzstrecke gleich bleibt (der Vorteil steckt schon im Quali-Abstand). Zwei Stufen: 1 nur McLaren und Sauber, 2 alle außer den drei neuen Teams.

## Phase 5: Fahrhilfen (nach T3)

Nur wenn die KI sie nutzt: `electronics.ini` je Jahr. TC an für 1993 und 2001 (ab Spanien) bis 2007, aus für 1994 bis 2000 und ab 2008. Für das Spielerauto unabhängig vom Test sinnvoll. Benetton 1994 bleibt ohne TC (unbewiesen), auf Wunsch als eigene Variante.

## Phase 6: Startstärke (nach T2)

App: in den ersten Sekunden nach dem Start `physics.setExtraAIGrip` je Auto. Wirkt nur bei der KI. Werte aus Daten: Startplatz gegen Position nach Runde 1 je Team und Saison (API aus `quali_abstaende.py`, Rundendaten ab 1996; Verfügbarkeit prüfen). Bekannte Fälle zur Kontrolle: Renault 2005/06 (Ursache unbewiesen), Ferrari 2026 (kleiner Turbo, B).

## Phase 7: Reifenkrieg je Hersteller und Strecke (nach T2)

Jahre 1997, 1998, 2001 bis 2004, 2006. Je Rennen die mittlere Abweichung der Teams eines Reifenherstellers von ihrem Saison-Median, daraus ein Grip-Zuschlag je Strecke, gesetzt in der App per `physics.setGripDecrease`. Braucht eine Zuordnung echte Strecke zu AC-Streckenordner.

Vorbehalt: 2003 bis 2006 war Ferrari das einzige Spitzenteam auf Bridgestone. Der "Bridgestone-Wert" ist dort praktisch die Streckenform von Ferrari. Pressezahlen je Strecke gibt es nicht.

## Wird nicht gebaut

| Thema | Grund |
|---|---|
| Zuverlässigkeit je Team | gibt es schon: `reliability` nutzt Ausfallquoten je Team aus F1DB |
| Blasdiffusor 2010/11 | galt die ganze Saison, steckt im Abstand; Verbot 2011 nur ein Rennen und zurückgenommen; keine belegte Zahl |
| Mass Damper, FRIC, aktives Fahrwerk als Mechanik | Wirkung über Stufen (Phase 1), Mechanik für die KI nicht spürbar |
| DAS 2020, Ferrari-Doppelbatterie 2018, Mini-DRS 2024 | keine Zahl oder nur Hundertstel |
| Radstände je Auto | bleiben vereinheitlicht |

## Reihenfolge

1. Phase 0: Test-Script schreiben, Nutzer testet.
2. Phase 1 und 2 parallel dazu, rein rechnerisch.
3. Phase 3, dann 4, je nach T1.
4. Phase 5 bis 7 nach Testergebnis und Lust.
