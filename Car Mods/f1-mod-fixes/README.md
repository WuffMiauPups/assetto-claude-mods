# F1-Mod-Fixes (Cimmerian Iter 2007 bis 2013, The Race Project 2009)

## Ziel

Gekaufte F1-Mods so angleichen, dass alle Autos eines Jahrgangs dieselbe physikalische Grundlage haben: Gewicht, KI-Werte, verbotene Fahrhilfen, defekte Dateien. Die Reihenfolge der Teams kommt danach ausschließlich über Ballast, Restrictor und KI-Level im Content-Manager-Grid (siehe [grids.md](grids.md)).

Regel, die sich bewährt hat:

| Ebene | Wofür |
|---|---|
| Physik-Dateien | Fehler und Ausreißer korrigieren, nicht die Reihenfolge |
| KI-Werte (`ai.ini`) | sauberes, realistisches Fahren, einheitlich pro Jahrgang |
| Grid (Ballast, Restrictor, KI-Level) | Abstände und Reihenfolge |

## Installation und Wiederherstellen

Die Mods selbst (`.acd`, `.kn5`, Sounds) liegen nicht im Repo. Nach einer Neuinstallation oder einem Mod-Update die Schritte unten mit den Skripten in `tools/` erneut anwenden. Jedes Skript zeigt ohne `--apply` nur an, was es ändern würde, und legt beim ersten Schreiben eine Sicherung an (`data.acd.bak`, `<datei>.bak`, `data_vor_transplantation/`).

```
cd "Car Mods/f1-mod-fixes/tools"
py -3.11 acdini.py --ac "E:/SteamLibrary/steamapps/common/assettocorsa" --prefix cim_2010_ --file car.ini --section BASIC --key TOTALMASS --value 620 --apply
```

| Skript | Zweck |
|---|---|
| `acdini.py` | beliebigen INI-Wert in `data.acd` oder `data/` lesen und setzen, für viele Autos auf einmal |
| `transplant.py` | Physik, Fahrwerk und Kollisionskörper eines Spenders übernehmen, Modell und Geometrie bleiben |
| `sound_tausch.py` | Sound-Bank eines anderen Autos einsetzen, Pfade in `GUIDs.txt` umschreiben, `[AUDIO_VOLUME]` |
| `auswertung.py` | Quali aus `race_out.json` auswerten, nur echte Runden, optional gegen `data/real_*.json` |
| `topspeed.py` | Topspeed je Auto aus Luftwiderstand, `power.lut` und letztem Gang rechnen |
| `quali_abstaende.py` | echte Quali-Abstände je Team einer Saison (Median, aus api.jolpi.ca) |
| `saison_stufen.py` | Abtrieb aller Autos auf die Werte einer Saisonphase setzen, Plan in `data/stufen_*.json` |

`Gameplay Mods/mechanical-failures/tools/patch_ai_ini.py` setzt einzelne KI-Werte (älteres Werkzeug, gleiches Ergebnis wie `acdini.py --file ai.ini`).

## Was geändert ist

### Alle Jahrgänge

- KI-Hinweise waren bei Cimmerian sehr vorsichtig (Bremse 0.75, Aero 0.75 bzw. 0.7): Die KI bremste viel zu früh.
- Gewicht: Cimmerian staffelt das Gewicht pro Team. Das ist eine versteckte Rangfolge, ersetzt durch das echte Mindestgewicht des Jahres. Abgestuft wird über den Grid.

### Trägheit (`car.ini [BASIC] INERTIA`)

Maße des Quaders, aus dem AC die Trägheit rechnet. Ein kleinerer Quader macht das Auto um die Hochachse nervös, die KI korrigiert ständig und wird langsamer. Ausreißer auf den Jahrgangsstandard gesetzt:

| Jahrgang | Autos | vorher | jetzt |
|---|---|---|---|
| 2010 | Red Bull | 1.38,1.1,3.42 | 1.6,0.75,4.1 |
| 2013 | Caterham | 1.5,0.8,3.5 | 1.6,0.7,4.1 |
| 2009 TRP | Ferrari, McLaren, Red Bull, Toro Rosso, Renault, Force India | 1.38,1.1,3.42 | 1.6,0.7,4.1 (wie BMW, Brawn, Toyota, Williams, Kunos F138) |

2007 hat bei allen Autos 1.38,1.1,3.42 und bleibt so (einheitlich).

### Lenkung (`car.ini [CONTROLS]`)

Die KI gibt bei allen Autos dieselbe Lenkeingabe. Bei kleinerer Lenkübersetzung schlagen die Räder weiter ein, die KI lenkt über den Schräglauf hinaus und schiebt (beobachtet beim Red Bull 2010 in der letzten Kurve Shanghai: voller Einschlag, rutscht über die Strecke).

| Auto | vorher (Lock / Ratio / Rod / Assist) | jetzt |
|---|---|---|
| Red Bull 2010 | 250 / **12** / 0.00083 / 1 | 250 / 15 / 0.0017 / 0.760 wie alle 2010er |
| Renault 2009 | 225 / **12** / 0.00083 / 1 | 225 / 15 / 0.0017 / 0.760 |
| Force India 2009 | **420 / 16** / 0.0008 | 250 / 15 / 0.0017 (vorher bis 26° Radeinschlag) |
| Williams 2009 | 250 / 15 / **0.0007** | 250 / 15 / 0.0017 |

Einheitlich je Jahrgang sind 2006, 2008, 2012 (230/15), 2007 (225/12), 2011 und 2013 (250/13).

### Cimmerian 2006 (11 Autos)

Gewicht 605–625 auf 605. Die Reifen bleiben: Michelin (BMW, Honda, McLaren, Red Bull, Renault, Toro Rosso) und Bridgestone (Ferrari, Midland, Super Aguri, Toyota, Williams) sind der Reifenkrieg von 2006, Michelin etwas griffiger (`DY_REF` 1.75 gegen 1.73).

### Cimmerian 2007 (11 Autos)

| Wert | vorher | jetzt |
|---|---|---|
| `TOTALMASS` | BMW 605, alle anderen 680 (Fahrer doppelt) | 605 |
| `GASGAIN` / `BRAKE_HINT` / `AERO_HINT` / `TRAIL_HINT` | 0.80 / 0.75 / 0.75 / 0–1 | 0.92 / 0.97 / 1.0 / 1 |
| `LOOKAHEAD BASE` | 18 | 17 |

`cim_2007_honda_V2`: `data.acd` ist mit `cim_2007_honda_v2` (klein) verschlüsselt, ältere Werkzeuge konnten sie deshalb nicht lesen.

### Cimmerian 2008 (11 Autos)

Wie 2007: Gewicht 606–645 auf 605, KI 0.92 / 0.97 / 1.0 / 1, Lookahead 17.

**Teamstärke über das Autokonzept (2026-11-08, im Spiel noch nicht getestet):** Methode wie 2010, Grid danach 0 / 0. Ziel ist der echte Saisonabstand aus `tools/quali_abstaende.py 2008`. Der Abtrieb-Rückstand zum Ferrari ergibt sich aus dem Abstand abzüglich Motor (0,095 s pro Prozent Leistung, Schätzung) und Luftwiderstand (0,04 s pro Prozent, Schätzung), geteilt durch 0,12 s pro Prozent Abtrieb (aus den 2010er Barcelona-Tests). `power.lut` gleichmäßig skaliert, alle `CL_GAIN` mit demselben Faktor, die Balance bleibt.

| Team | Abstand real (s) | Motor (PS, Schätzung) | Faktor `power.lut` | Faktor `CL_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|---|---|
| Ferrari | 0.00 | 770 | 1.0886 | 1.000 | 662 kg |
| McLaren | +0.03 | 775 | 1.0878 | 0.995 | 659 kg |
| BMW | +0.47 | 770 | 1.0808 | 0.969 | 637 kg |
| Toyota | +0.50 | 750 | 1.0681 | 0.996 | 651 kg |
| Renault | +0.60 | 740 | 1.0690 | 0.992 | 652 kg |
| Red Bull | +0.66 | 740 | 1.0690 | 0.994 | 651 kg |
| Toro Rosso | +0.71 | 770 | 1.0886 | 0.959 | 628 kg |
| Williams | +0.88 | 750 | 1.0681 | 0.972 | 632 kg |
| Honda | +1.07 | 735 | 1.0730 | 0.965 | 630 kg |
| Force India | +1.95 | 770 | 1.0886 | 0.853 (nach dem ersten Test ×0.97) | 544 kg |
| Super Aguri | +2.49 | 735 | 1.0730 | 0.871 | 555 kg |

Motorleistung: keine offiziellen Zahlen, Quellen widersprechen sich ([f1technical](https://www.f1technical.net/forum/viewtopic.php?p=81608), [team-bhp](https://www.team-bhp.com/forum/intl-motorsport/74232-f1-engine.html), [grandprix.com](https://www.grandprix.com/ns/ns21079.html), [auto123](https://www.auto123.com/en/news/amp/f1-mercedes-benzs-advantage-is-25-horsepower-report/3966/)). Am unsichersten ist Honda. Cimmerian lag bei 685 bis 712 PS.

| Wert | vorher | jetzt |
|---|---|---|
| `electronics.ini` `[TRACTION_CONTROL]` `PRESENT` / `ACTIVE` | 1 / 1 | 0 / 0 (TC war 2008 verboten) |
| `ai.ini` `UP` | 17800 | 18600 (beste Hochschaltdrehzahl gerechnet 18450 bis 18825) |
| `ai.ini` `DOWN` | 14500 | 16000 (Format v3, Drehzahl; 16000 × größte Gangstufe 1.188 ≈ Begrenzer 19000) |

Ferrari und McLaren sind bei Reifen, Bremsen, Getriebe, KI und Fahrwerk identisch, es unterscheiden sich nur 6 cm Radstand, 0,7 % Leistung und minimale Aero-Werte. Für die 1,7 s aus dem alten Silverstone-Test gibt es keine physikalische Ursache, der Ferrari bekommt deshalb keinen Extra-Malus.

Erster Test (Melbourne, 10 min, Grid 0 / 0, 1 bis 5 gezeitete Runden je Fahrer): schnellste KI 1:25.520 gegen die echte Bestzeit aus Q1/Q2 von 1:25.187, die meisten Teams bis auf 0,2 s beim echten Abstand zur Spitze. Force India lag 0,8 s zu nah an der Spitze und bekam `CL_GAIN` ×0.97 (561 → 544 kg, etwa 0,35 s). Er hat damit weniger Abtrieb als Super Aguri (555 kg), aber 35 PS mehr. Einzelne langsame Zeiten kamen laut Nutzer von Schäden, Ferrari bleibt unverändert.

### Cimmerian 2010 (17 Autos inkl. `_cod`, `_s2`)

| Wert | vorher | jetzt |
|---|---|---|
| `TOTALMASS` | 620–647 gestaffelt | 620 |
| `GASGAIN` / `BRAKE_HINT` | 0.2 / 0.97 (0.93 Williams) | 0.4 / 0.96 |
| `UP` / `DOWN` | 17850 / 84 | 17700 / 90 (DOWN ist im Format v4 ein Prozentwert von UP) |

Red Bull und Red Bull `_cod`: Diffusor-`CL_GAIN` (`WING_4` bis `WING_6`) +15 % (0.463/0.506 → 0.532/0.582), Luftwiderstand unverändert. Schätzung für den angeblasenen Diffusor des RB6. Cimmerian gab ihm nur etwa 1 % mehr Abtrieb als McLaren bei 2,7 % weniger Leistung, die KI landete hinter Mercedes und Sauber.

**Teamstärke über das Autokonzept (2026-10-27):** Alle `CL_GAIN` je Auto mit einem Faktor gegenüber Cimmerian skaliert, sodass der Abtrieb-Rückstand zum Red Bull (geschätzt mit 0,13 s pro Prozent, Motorleistung nach Cimmerian) dem Quali-Abstand im Saisonschnitt 2010 entspricht. Grid danach ohne Ballast.

Nach dem Test in Barcelona (15 min, Grid 0 / 0) nachgestellt: ein Prozent Abtrieb kostet dort etwa 0,11 s, nicht 0,13 s.

Nach dem zweiten Barcelona-Test nochmals nachgestellt: Sauber, Force India, Williams, Toro Rosso ×0.96, McLaren ×0.97 (das Mittelfeld lag in beiden Sessions etwa 0,5 s zu nah an Red Bull). Zwischen zwei 15-Minuten-Sessions schwanken unveränderte Teams um bis zu 1 s, deshalb nur auf Abweichungen reagieren, die in mehreren Sessions gleich sind.

| Team | Faktor auf CL gegenüber Cimmerian | Abtrieb zu Red Bull (200 km/h) | Sonstiges |
|---|---|---|---|
| Red Bull | Diffusor ×1.15, danach alles ×1.02 (gesamt 1.089) | 0 | Balance vorn 46,4 % (andere 47,5–48 %) |
| Renault | 0.9714 | −12 % | nach dem vierten Test ×0.97 |
| Ferrari | 0.9813 | −11 % | |
| Mercedes | 0.9470 | −14 % | nach dem dritten Test ×0.98, am 2026-11-04 nochmals ×0.98 |
| McLaren | 0.9232 | −16 % | Heckflügel-CD ×0.81 (F-Schacht), 7. Gang 1.1034 |
| Williams (`_s2`) | 0.9278 | −17 % | `cim_2010_williams` hat ein anderes Aero-Modell, gleicher Faktor |
| Sauber | 0.9218 | −18 % | |
| Force India | 0.8608 | −23 % | alle CD ×0.96, nach dem vierten Test ×0.97, am 2026-11-04 ×0.98 |
| Toro Rosso | 0.8941 | −21 % | |
| Lotus | 0.8347 | −27 % | |
| Virgin | 0.7842 | −32 % | |
| HRT | 0.7455 | −35 % | |

Ergebnis vor dem Nachstellen (Abstand zu Red Bull, Ziel Saisonschnitt): McLaren +0.19 (Ziel +0.6), Ferrari +0.27 (+0.6), Renault +0.83 (+1.0), Force India +0.94 (+1.3), Mercedes +1.03 (+0.9), Williams +1.10 (+1.3), Toro Rosso +1.30 (+1.6), Sauber +1.42 (+1.5), Lotus +2.43 (+3.0), Virgin +2.75 (+3.6), HRT +3.85 (+4.3).

Dritter Test mit dem heutigen Stand (40 min, Grid 0 / 0, Team-Schnitt der Bestzeiten zu Red Bull): McLaren +0.48 (Ziel +0.6), Ferrari +0.61 (+0.6), Force India +0.98 (+1.3), Renault +1.07 (+1.0, nur Kubica), Williams +1.12 (+1.3), Sauber +1.50 (+1.5), Toro Rosso +2.04 (+1.6, nur Alguersuari, Buemi fuhr mit Schaden 2 s langsamer), Lotus +2.50 (+3.0), Virgin +4.39 (+3.6), HRT +5.60 (+4.3, nur Senna), Mercedes +0.16 (+0.9, nur Rosberg, Schumacher nach einer Runde raus).

Alle drei Sessions auf den heutigen Stand umgerechnet (0,11 s pro Prozent), Abweichung vom Ziel im Schnitt: Ferrari 0.00, McLaren +0.04, Williams +0.02, Renault +0.02, Toro Rosso +0.18, Virgin +0.17, Sauber −0.16, Lotus −0.22, Force India −0.27, Mercedes −0.39, HRT +0.40. Alle innerhalb der Streuung. Nur Mercedes war zweimal 0,6–0,75 s zu schnell (einmal 0,1 s zu langsam) und bekam als letzte Änderung ×0.98 auf alle `CL_GAIN` (630 → 609 kg, etwa 0,2 s, Balance unverändert 47,5 %). Die übrigen Teams bleiben, weitere Korrekturen würden nur die Streuung nachzeichnen.

Vierter Test (Barcelona, vorzeitig beendet, etwa 5 Runden je Fahrer): Kubica 0,8 s vor Red Bull statt 1,0 s dahinter, auch in Shanghai fiel der Renault als zu stark auf. Über alle vier Barcelona-Sessions im Schnitt 0,44 s zu schnell, deshalb Renault ×0.97 auf alle `CL_GAIN` (630 → 611 kg, etwa 0,3 s, Balance unverändert 47,6 %). Damit hat er etwa so viel Abtrieb wie Mercedes, aber den schwächeren Motor (740 gegen 755 PS).

Force India ebenfalls ×0.97 (564 → 547 kg, etwa 0,3 s): in drei von vier Sessions zu schnell, im Schnitt 0,28 s. Er hat damit etwas weniger Abtrieb als Toro Rosso (551 kg), bleibt durch weniger Luftwiderstand und den Mercedes-Motor auf den Geraden aber schneller.

**Topspeed und Feinschliff (2026-11-04):** `tools/topspeed.py` rechnet den Topspeed aus Luftwiderstand (mit den dynamischen Flügel-Controllern bei Vollgas), `power.lut` und letztem Gang, ohne Rollwiderstand (absolute Werte zu hoch, Reihenfolge stimmt; für `cim_2010_williams` mit dem anderen Aero-Modell unbrauchbar). Vorher lag Force India mit 328 km/h vor McLaren mit 327, der F-Schacht brachte nur 3 km/h gegenüber Mercedes. Real waren es 5 bis 10 km/h ([Auto123](https://www.auto123.com/en/news/amp/f1-technical-how-works-the-infamous-f-duct/33798/), [Top Gear NL](https://topgear.nl/formule-1/hoe-de-f-duct-in-formule-1-de-topsnelheid-van-de-autos-verhoogde)). Deshalb beim McLaren und McLaren `_cod`:

- Heckflügel-`CD_GAIN` (`WING_3`, `WING_7`) auf Original ×0.81 statt ×0.94
- 7. Gang 1.1034 statt 1.1304 (`_cod` 1.1334), Wert aus `7th.rto`; sonst Begrenzer bei 330 km/h
- alle `CL_GAIN` ×0.985 als Ausgleich für den geringeren Luftwiderstand (geschätzt 0,15 s in Barcelona), Rundenzeit soll gleich bleiben

Topspeed danach: McLaren 331, Force India 328, Mercedes und Ferrari 324, Red Bull, Williams, Sauber, Toro Rosso 322, Renault, Lotus, Virgin, HRT 321 km/h.

Nach dem Eindruck des Nutzers aus Rennen (Schätzung, je etwa 0,2 s): Red Bull alle `CL_GAIN` ×1.02 (683 → 696 kg, Balance unverändert), Mercedes, Force India und Williams ×0.98. Weil Red Bull schneller wird, wächst der Abstand aller anderen Teams zu ihm um etwa 0,2 s, bei Mercedes, Force India und Williams um etwa 0,4 s.

**Motorleistung (2026-10-27):** `power.lut` gleichmäßig skaliert (Form der Kurve bleibt), Spitzenleistung aus `power.lut` gerechnet. Cimmerian lag bei 671 bis 713 PS, real 2010 rund 750 PS. Ziel (Schätzungen, keine offiziellen Werte): Mercedes 755 PS (Analyse 2009, [motorsport.com](https://www.motorsport.com/f1/news/analysis-of-f1-engine-performance-in-2009/3217681/)), Ferrari 750 PS ([Wikipedia Ferrari F10](https://en.wikipedia.org/wiki/Ferrari_F10)), Cosworth 745 PS (Cosworth nannte rund 770, aber Verbrauch und Fahrbarkeit schwächer), Renault 740 PS (galt als schwächster Motor, Abstand bester zu schlechtestem Motor unter 2,5 %).

| Motor | Teams | vorher | jetzt |
|---|---|---|---|
| Mercedes | Mercedes, McLaren, Force India | 713 PS | 755 PS (×1.059) |
| Ferrari | Ferrari, Sauber, Toro Rosso | 708 PS | 750 PS (×1.060) |
| Cosworth | Williams, Lotus, Virgin, HRT | 671 PS | 745 PS (×1.111) |
| Renault | Red Bull, Renault | 692 PS | 740 PS (×1.069) |

Die Abtrieb-Faktoren oben wurden noch mit Cosworth −3 % und Renault −2,8 % gerechnet. Mit den neuen Werten sind die Cosworth-Teams etwa 0,15 s, Red Bull und Renault etwa 0,1 s schneller als dort angenommen (Schätzung, kleiner als die Unsicherheit der Abtrieb-Rechnung).

Bremse 0.97 gab Blockierer, 0.94 kostete die KI fast eine Sekunde, 0.96 ist der Kompromiss. Topspeed in Barcelona rund 307 km/h, nicht übersetzungsbegrenzt (330 km/h am Begrenzer).

### Cimmerian 2011 bis 2013

| Wert | vorher | jetzt |
|---|---|---|
| `GASGAIN` | 0.2 | 0.3 |
| `BRAKE_HINT` / `AERO_HINT` 2011, 2013, Williams 2010 | 0.75 / 0.7 | 0.97 / 1.0 |
| `DOWN` 2013 | 80 | 85 |
| 2013 `suspensions.ini [REAR] BASEY` | −0.03 bis 0.08 je Team | 0.02 für alle |
| 2013 `[FRONT] BASEY` | 0.10 bis 0.13 | 0.10 |
| 2011 `BASEY` vorn / hinten | 0.02–0.08 / −0.02–0.04 | 0.06 / 0.02 |
| Gewicht 2012 / 2013 | 640–745 (HRT) / 642–655 | 640 / 642 (2011 war schon 640) |
| 2013 Mercedes `colliders.ini GROUND_ENABLE` | 0 | 1 wie alle anderen 2013er |

BASEY hinten entscheidet über die Höhe des Diffusors, dessen Kennlinie unter etwa 4 cm stark einbricht: Der Red Bull 2013 war mit −0.03 über eine Sekunde zu langsam, mit 0.02 holte er Pole.

Sounds 2013: Die Banks von Mercedes, McLaren, Force India, Lotus, Williams und Caterham hatten nur 30 Samples ohne Namen und keinen Innen-Sound. Sie bekommen die 2012er Bank desselben Teams (`sound_tausch.py`, `--int 4.9 --ext 1.0`). Ferrari, Sauber und Toro Rosso behalten ihr Original.

**2012: Teamstärke über das Autokonzept (2026-11-12, im Spiel noch nicht getestet):** Methode wie 2008 bis 2010, Grid danach 0 / 0. Ziel ist der echte Saisonabstand aus `tools/quali_abstaende.py 2012`. Abtrieb-Rückstand zum Red Bull = Abstand abzüglich Motor (0,095 s pro Prozent), Luftwiderstand (0,04 s pro Prozent) und fehlendem KERS (0,3 s, Schätzung), geteilt durch 0,12 s pro Prozent Abtrieb. `power.lut` gleichmäßig skaliert, alle `CL_GAIN` mit demselben Faktor. Motorwerte wie 2010 (eingefrorene V8, Schätzungen).

| Team | Abstand real (s) | Motor (PS) | Faktor `power.lut` | Faktor `CL_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|---|---|
| Red Bull | 0.00 | 747 (nach Test, siehe unten) | 1.0797 | 1.0300 | 666 kg |
| McLaren | +0.03 | 755 | 1.0597 | 0.9874 | 632 kg |
| Ferrari | +0.19 | 750 | 1.0603 | 0.9844 | 630 kg |
| Mercedes | +0.21 | 755 | 1.0597 | 0.9796 | 625 kg |
| Lotus | +0.22 | 740 | 1.0690 | 0.9869 | 634 kg |
| Sauber | +0.28 | 750 | 1.0603 | 0.9886 | 624 kg |
| Williams | +0.35 | 740 | 1.0690 | 0.9857 | 627 kg |
| Force India | +0.37 | 755 | 1.0597 | 1.0219 (nach Test, siehe unten) | 640 kg |
| Toro Rosso | +0.81 | 750 | 1.0603 | 0.9622 | 597 kg |
| Caterham | +2.10 | 740 | 1.0690 | 0.8710 | 534 kg |
| Marussia | +3.20 | 745 | 1.1112 | 0.8029 | 487 kg |
| HRT | +3.93 | 745 | 1.1112 | 0.7405 | 448 kg |

Marussia: `kers.ini` und `kers_torque.lut` aus der `data.acd` entfernt. Der MR01 fuhr 2012 ohne KERS ([Sky Sports](https://www.skysports.com/f1/news/17581/7459648/Marussia-not-running-KERS), [Wikipedia](https://en.wikipedia.org/wiki/Marussia_MR01)), HRT hatte in der Mod schon keins.

2012 Kollider: Ferrari, Caterham und HRT hatten einen eigenen Satz Kollisionskörper (`colliders.ini`, alle sechs Körper leicht anders, `COLLIDER_3` vorn am Unterboden mit `GROUND_ENABLE=1`). Sie haben jetzt dieselben Werte wie die anderen neun 2012er (Stand Red Bull, `COLLIDER_3` ohne Bodenkontakt, `SPARKS_AS=SKIDPAD`). Fahrhöhe, Trägheit, Lenkung, Gewicht und KI-Werte waren bei allen 2012ern schon einheitlich.

Erster Test 2012 (Montreal, 10 min, 1 bis 3 Runden je Fahrer): Reihenfolge stimmt, die meisten Teams etwa 0,3 s neben dem echten Wochenende, Force India 0,9 s zu langsam, KI absolut etwa 1 s langsamer als real. Zu kurz für Änderungen, die KI ist auf dieser Strecke schwach.

Zweiter Test 2012 (Silverstone GP, 18 min, 3 bis 8 Runden je Fahrer, Bezug McLaren): Ferrari, Mercedes, Williams innerhalb von 0,3 s ihres Ziels, Sauber 0,5 s. Red Bull 1,1 s und der KI-Lotus 2,2 s zu langsam, Force India 0,8 s (wie in Montreal). Toro Rosso, Caterham und Marussia 0,8 bis 1,7 s zu langsam, in Montreal aber zu schnell: nicht geändert.

Änderungen danach (2026-11-12, noch nicht nachgetestet):

- Force India: alle `CL_GAIN` nochmals x1,04 (615 auf 640 kg, Balance unverändert 48,4 % vorn). Das Auto liegt damit über dem rechnerischen Wert, die KI kommt mit ihm schlechter zurecht.
- Red Bull und Lotus: `electronics.ini` auf den Stand der anderen zehn 2012er gesetzt (Kopie Williams: ABS und TC `PRESENT=0`, `ACTIVE=1`, `CURVE=` leer). Vorher stand bei beiden die TC auf `ACTIVE=0` mit Kurvendatei (Red Bull verwies auf eine fehlende `t_c.lut`), beim Lotus auch ABS auf `ACTIVE=0` und ein `[EDL]`-Abschnitt. Das war der einzige Unterschied außer dem Abtrieb zu den Autos, die die KI schnell fährt. Ob es die Ursache ist, ist eine Vermutung und muss der nächste Test zeigen.

Dritter Test 2012 (Silverstone GP, 18 min, 1 bis 5 Runden je Fahrer, schnellstes Auto je Team gegen den schnellsten McLaren): Force India +0,43 s (Ziel +0,34), Räikkönen +1,02 s (vorher +2,64), Red Bull unverändert +0,95 s. Die Elektronik war beim Red Bull also nicht die Ursache; seine Physikdaten unterscheiden sich vom Williams nur im Abtrieb und um 7 mm im Radstand.

Änderung danach (2026-11-12, auf Wunsch des Nutzers, noch nicht nachgetestet): Red Bull alle `CL_GAIN` x1,03 (647 auf 666 kg, Balance 48,4 % vorn) und `power.lut` x1,01 (740 auf 747 PS). Das ist ein Ausgleich für die KI und liegt über dem historisch gerechneten Wert; wer den Red Bull selbst fährt, hat ein etwas zu starkes Auto.

### The Race Project 2009 (`f1_2009_*`, offene data-Ordner)

| Problem | Lösung |
|---|---|
| Renault, Williams, Force India stammen physikalisch aus einem anderen Projekt (andere Reifen, Aero, Getriebe, Renault 845 PS) | Transplantation: Renault ← Red Bull, Williams ← Toyota, Force India ← Red Bull |
| Drei Fahrwerksgruppen (Federn, Stabis, Fahrhöhe), die Pace folgte fast nur der Gruppe | alle bekommen `suspensions.ini` und `setup.ini` des BMW (Gruppe A), Geometrie bleibt |
| Force India, Williams, Brawn, Ferrari: Kollisionskörper mit Bodenkontakt, Force India blieb in der Box hängen | alle mit `colliders.ini` des BMW (ein Körper, `GROUND_ENABLE=0`) |
| Kleinere Reifen (0.311) bei Renault und Force India: Autos lagen zu tief und blieben hängen | Spender-Reifen 0.320 |
| Traktionskontrolle bei Brawn, McLaren, Red Bull, Toro Rosso, Renault (2009 verboten) | `PRESENT=0` |
| Brawn: eigene Aero (Diffusor 0.35), +10 % Leistung, ohne TC Abflüge auf der Out-Lap | Aero, Leistung, Übersetzung, Fahrwerk vom BMW, dann Diffusor-`CL_GAIN` 0.5 → 0.575 (Doppeldiffusor, Schätzung) |
| Gewicht 585 bis 610 kg | 605 |
| McLaren ohne KERS (fuhr 2009 damit) | `kers.ini` und `kers_torque.lut` vom Ferrari (60 kW, 400 kJ) |
| Force India, Renault, Williams ohne `fuel_cons.ini`: RARE tankte sie voll (Division durch 0) | Datei vom Toyota |
| KI | `GASGAIN 0.4`, `BRAKE_HINT 0.94`, `UP 17700`, `DOWN 90`, `AERO_HINT 1.0`, Lookahead 17 |

Brawn-Diffusor nachbauen: `acdini.py --cars f1_2009_BrawnGP_001 --file aero.ini --section WING_4 --key CL_GAIN --value 0.575 --apply`, ebenso `WING_5` und `WING_6`.

**Teamstärke über das Autokonzept in zwei Saisonstufen (2026-11-09, im Spiel noch nicht getestet):** Methode wie 2008 und 2010, Grid danach 0 / 0. Vorher hatten alle außer Brawn identische 606 kg und 661 PS. Die Stärke kommt aus `tools/quali_abstaende.py`, getrennt für R1–R7 und R8–R17 (Median aus Q1/Q2, 85-Sekunden-Runde), umgerechnet mit 0,12 s pro Prozent Abtrieb und 0,095 s pro Prozent Leistung. Brawn und Red Bull weichen in Stufe 1 bewusst vom reinen Quali-Wert ab (Schätzung): Brawn 665 kg (Faktor 1.0349), Red Bull 650 kg (Faktor 1.0731), gerechnet etwa 0,45 s Vorsprung für Brawn. In Q1/Q2 waren beide gleichauf, aber Brawn fuhr im Rennen in R1–R7 im Median 0,19 s schneller (beste Rennrunde) und gewann 6 von 7 Rennen. Der RB5 hatte bis Monaco keinen Doppeldiffusor, der real etwa 0,3 s ([ESPN](https://www.espn.co.uk/f1/story/_/id/28167450/busting-myth-brawn-gp-legendary-double-diffuser), Aussage von Brawn) bis 0,5 s ([autoevolution](https://www.autoevolution.com/news/red-bull-to-protest-brawn-gp-rear-diffuser-design-5293.html), Protest von Red Bull) wert war, also etwa 2,5 bis 4 % Abtrieb.

Umschalten (vor Silverstone auf Stufe 2, Stand jetzt Stufe 1):

```
py -3.11 saison_stufen.py --ac "E:/SteamLibrary/steamapps/common/assettocorsa" --plan ../data/stufen_2009.json --stufe 2 --apply
```

| Team | Motor (PS, Schätzung) | Abstand real R1–R7 | Abtrieb Stufe 1 | Abstand real R8–R17 | Abtrieb Stufe 2 |
|---|---|---|---|---|---|
| Brawn | 755 | 0.00 | 665 kg | +0.10 | 636 kg |
| Red Bull | 740 | +0.01 | 650 kg | 0.00 | 653 kg |
| Toyota | 740 | +0.18 | 643 kg | +0.35 | 634 kg |
| Ferrari | 750 | +0.25 | 633 kg | +0.30 | 629 kg |
| Williams | 740 | +0.26 | 639 kg | +0.20 | 642 kg |
| BMW | 750 | +0.56 | 616 kg | +0.40 | 624 kg |
| McLaren | 755 | +0.56 | 612 kg | +0.01 | 642 kg |
| Renault | 740 | +0.59 | 621 kg | +0.39 | 631 kg |
| Toro Rosso | 750 | +1.05 | 589 kg | +0.69 | 608 kg |
| Force India | 755 | +1.38 | 567 kg | +0.66 | 606 kg |

Motoren: Mercedes, Ferrari und Renault wie 2010, die Motoren waren eingefroren. BMW und Toyota sind Schätzungen aus den 2008er Werten minus Drehzahlsenkung auf 18000 U/min. `power.lut` gleichmäßig skaliert (661 PS auf Zielwert, Faktor 1.119 bis 1.142).

Alle zehn Autos: 7. Gang 1.200 → 1.133 (Wert aus `7th.rto`), sonst läge der Begrenzer mit der höheren Leistung bei 317 km/h, jetzt 336 km/h.

McLaren, Ferrari und BMW haben in AC KERS und wiegen deshalb 620 statt 605 kg (`TOTALMASS`, Schätzung). Das System wog real etwa 25 bis 40 kg, ging bei leichten Fahrern aber zulasten des Ballasts, sodass die Autos oft trotzdem bei 605 kg blieben ([Theissen, BMW](https://f1technical.net/news/11809)). 15 kg kosten nach den Barcelona-Tests (50 kg = 1,2 s) etwa 0,35 s und gleichen damit ungefähr den Gewinn durch 400 kJ pro Runde aus (Schätzung). Die echten Abstände enthalten KERS schon. Im Test prüfen, ob die KI das KERS überhaupt nutzt: Falls nicht, sind diese drei Teams jetzt etwas zu langsam.

## Erkenntnisse zum Testen

- **AC rechnet beim vorzeitigen Verlassen hoch** und kopiert Runden an Fahrer ohne eigene Zeit. `auswertung.py` filtert beides.
- **RARE** (`apps/lua/RARE`) setzt die KI in der Quali auf 100 % (Fahrerstärken wirken nur im Rennen), tankt 3,5 Runden aus `fuel_cons.ini` und staffelt die Out-Laps. Ohne RARE fahren alle gleichzeitig los, das gab Massencrashs.
- **Strecke:** Nur Kunos-Strecken zum Abstimmen. Die Melbourne-Mod hat eine schwache KI-Linie (KI rund 1 bis 3 s langsamer als der Spieler), Spa hat ein Problem in Kurve 14.
- **Kosten einer Stufe** (10 kg + 1 %): grob 0,35 bis 0,7 s je nach Auto und Strecke, für Barcelona etwa 0,45 bis 0,5 s.

## Status

Angewendet und im Spiel getestet (Stand 2026-10-27). Grids für 2009 und 2010 abgestimmt in Barcelona, 2007 in Silverstone, 2013 in Melbourne. Nächster Schritt: Grids für 2011 und 2012, Gewichte 2011 bis 2013 prüfen.

## Formula Hybrid (RSS): ein Auto je Team

Bei den Formula Hybrids von RSS sind die Teams nur Skins eines einzigen Autos, Motor und Abtrieb je Team lassen sich so nicht einstellen. `tools/team_autos.py` legt deshalb je Team einen eigenen Auto-Ordner an (`<quelle>_<team>`, Plan in `data/teams_<jahr>.json`):

```
python team_autos.py --ac <AC> --plan ../data/teams_2017.json            (Trockenlauf)
python team_autos.py --ac <AC> --plan ../data/teams_2017.json --apply
```

- Modell, Texturen, Skins, Animationen und Sound-Bank sind Hardlinks auf die Quelle. Zehn Team-Autos 2017 belegen zusammen rund 5 MB. Wer eine verlinkte Datei im Team-Ordner bearbeitet (zum Beispiel einen Skin), ändert auch das Original.
- `data.acd` wird mit dem neuen Ordnernamen neu verschlüsselt, geändert ist nur `SCREEN_NAME`. `sfx/GUIDs.txt` und `ui/ui_car.json` tragen den neuen Namen, die CSP-Konfiguration `extension/config/cars/loaded/<quelle>.ini` wird je Team kopiert.
- Die Quelle bleibt unverändert, ein vorhandener Team-Ordner wird nie überschrieben.

Stand 2026-11-12: 2017 gebaut (`rss_formula_hybrid_2017_mercedes`, `_ferrari`, `_redbull`, `_williams`, `_forceindia`, `_tororosso`, `_renault`, `_haas`, `_mclaren`, `_sauber`, im Spiel als "F1 2017 <Auto>"). Laut Nutzer laden alle zehn im Spiel. Toro Rosso hat die Skins Hartley und Kwjat, Renault Sainz und Hülkenberg (so liefert RSS sie). 

**2017: Teamstärke über das Autokonzept (2026-11-12, im Spiel noch nicht getestet):** `tools/team_staerke.py` mit `data/teams_2017.json`. Mercedes behält die Werte von RSS, alle anderen liegen darunter. Ziel ist der echte Saisonabstand aus `tools/quali_abstaende.py 2017`. Leistung nach geschätzter Gesamtleistung der Antriebseinheiten (Mercedes 949, Ferrari 934, Renault 907, Honda 860 PS, Vorjahres-Ferrari im Sauber 900 PS; alles Schätzungen). Skaliert wird nur `power.lut`, also der Verbrenner (im Modell 716 PS mit Ladedruck), die 163 PS der MGU-K bleiben bei allen gleich. Abtrieb-Rückstand = Abstand abzüglich Motor (0,095 s pro Prozent Gesamtleistung), geteilt durch 0,12 s pro Prozent Abtrieb; beide Empfindlichkeiten stammen von den V8-Jahrgängen und sind für diese Autos ungeprüft. Alle `CL_GAIN` mit demselben Faktor (Balance 47,2 % vorn bei allen), Luftwiderstand, ERS und Getriebe unverändert. Das Skript rechnet immer von der Quelle aus, mehrfaches Anwenden summiert nichts auf.

| Team | Abstand real (s) | Leistung gesamt (PS) | Faktor `power.lut` | Faktor `CL_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|---|---|
| Mercedes | 0.00 | 949 | 1.0000 | 1.0000 | 954 kg |
| Ferrari | +0.18 | 934 | 0.9806 | 0.9975 | 952 kg |
| Red Bull | +0.56 | 907 | 0.9457 | 1.0300 (nach Test) | 983 kg |
| Force India | +1.22 | 949 | 1.0000 | 0.8400 (nach Test) | 801 kg |
| Renault | +1.22 | 907 | 0.9457 | 0.9334 | 891 kg |
| Williams | +1.37 | 949 | 1.0000 | 0.8300 (nach Test) | 792 kg |
| McLaren (Honda) | +1.44 | 860 | 0.8849 | 0.9542 | 910 kg |
| Toro Rosso | +1.52 | 907 | 0.9457 | 0.8500 (nach Test) | 811 kg |
| Haas | +1.83 | 934 | 0.9806 | 0.7900 (nach Test) | 754 kg |
| Sauber (Ferrari 2016) | +2.64 | 900 | 0.9366 | 0.8700 (nach Test) | 830 kg |
| McLaren Fantasy (nicht historisch) | – | 940 | 0.9884 | 0.9696 | 925 kg |

McLaren Fantasy: Wunschauto des Nutzers als elftes Auto (`rss_formula_hybrid_2017_mclaren_fantasy`, "F1 2017 McLaren MCL32 Fantasy", Skins Alonso und Vandoorne). 940 PS und 925 kg Abtrieb sind fest vorgegeben (`cl` im Plan), nicht aus dem Abstand gerechnet. Rechnerisch etwa 0,45 s hinter dem Mercedes (Schätzung).

Erster Test 2017 (Barcelona GP, 18 min, 1 bis 4 Runden je Fahrer, Bezug Schnitt beider Mercedes, Abweichung zum Ziel): Ferrari +0,40, Red Bull +0,41, Sauber +0,71, McLaren +0,20, Renault 0,0, Force India -0,60, Williams -0,59, Toro Rosso -0,61 (nur Kwjat), Haas -0,73 s. Unsicher, weil Bottas 1,0 s vor Hamilton lag. Abtrieb wirkt bei diesen Autos nur mit etwa 0,065 s pro Prozent, Leistung stärker als gerechnet; der Sauber verliert mit dem wenigsten Abtrieb überproportional.

Änderung danach (2026-11-12, noch nicht nachgetestet): `CL_GAIN`-Faktor von Hand gesetzt (`cl` im Plan, etwa zwei Drittel der Abweichung): Red Bull 1,03, Force India 0,84, Williams 0,83, Toro Rosso 0,85, Haas 0,79, Sauber 0,87. Die Tabelle oben zeigt den neuen Stand. Der Red Bull hat damit mehr Abtrieb als der Mercedes; das folgt aus der Rechnung und ist kein belegter Wert.

Nächster Schritt: zweite Quali-Session auswerten.

**2018: Team-Autos und Teamstärke (2026-11-14, im Spiel noch nicht geladen und nicht getestet):** Zehn Autos `rss_formula_hybrid_2018_<team>` aus `rss_formula_hybrid_2018` mit `data/teams_2018.json` (im Spiel "F1 2018 <Auto>"). Mercedes, Red Bull und McLaren haben je vier Skins (zwei Sätze von RSS), die anderen zwei. Der Ordner `rss_formula_hybrid_2018_s1` ist ein anderes Auto von RSS und gehört nicht dazu, Aufrufe mit `--prefix rss_formula_hybrid_2018_` erfassen ihn aber mit.

Ferrari behält die Werte von RSS. Leistung: Ferrari 990, Mercedes 985, Renault 945, Honda 930 PS (Schätzungen). Empfindlichkeiten nach dem Barcelona-Test der 2017er grob angepasst: 0,09 s pro Prozent Abtrieb, 0,16 s pro Prozent Gesamtleistung, 0,04 s pro Prozent Luftwiderstand (alles Schätzungen, für das 2018er Auto ungeprüft). Neu ist ein Faktor auf alle `CD_GAIN` nach Autokonzept (`cd` im Plan, Schätzungen): Force India 0,97 (wenig Luftwiderstand), McLaren 1,04 und Williams 1,08 (ineffiziente Autos). Williams: Abtrieb bei 0,82 gedeckelt, weil die KI mit sehr wenig Abtrieb einbricht (Sauber 2017), der Rest des Abstands steckt im Luftwiderstand. Balance bei allen 51,6 % vorn.

| Team | Abstand real (s) | Leistung gesamt (PS) | Faktor `power.lut` | Faktor `CL_GAIN` | Faktor `CD_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|---|---|---|
| Ferrari | 0.00 | 990 | 1.0000 | 1.0000 | 1.00 | 1209 kg |
| Mercedes | +0.08 | 985 | 0.9938 | 1.0001 | 1.00 | 1209 kg |
| Red Bull | +0.42 | 945 | 0.9445 | 1.0341 | 1.00 | 1250 kg |
| Haas | +1.04 | 990 | 1.0000 | 0.8844 | 1.00 | 1069 kg |
| Renault | +1.09 | 945 | 0.9445 | 0.9597 | 1.00 | 1161 kg |
| Force India | +1.19 | 985 | 0.9938 | 0.8634 | 0.97 | 1044 kg |
| Sauber | +1.32 | 990 | 1.0000 | 0.8533 | 1.00 | 1032 kg |
| Toro Rosso (Honda) | +1.52 | 930 | 0.9260 | 0.9389 | 1.00 | 1135 kg |
| McLaren | +1.56 | 945 | 0.9445 | 0.9253 | 1.04 | 1119 kg |
| Williams | +2.03 | 985 | 0.9938 | 0.8200 (gedeckelt) | 1.08 | 992 kg |
| McLaren Fantasy (nicht historisch) | – | 975 | 0.9815 | 1.0380 | 1.00 | 1255 kg |

McLaren Fantasy 2018: Wunschauto des Nutzers als elftes Auto (`rss_formula_hybrid_2018_mclaren_fantasy`, "F1 2018 McLaren MCL33 Fantasy", vier McLaren-Skins). 975 PS und 1255 kg Abtrieb sind fest vorgegeben, Luftwiderstand wie die Quelle. Mehr Abtrieb als jedes historische Auto des Jahrgangs, rechnerisch etwa 0,1 s vor dem Ferrari (Schätzung).

Bremsen 2018 geprüft, nicht geändert: `MAX_TORQUE=5650`, `FRONT_SHARE=0.54`. Das ergibt rechnerisch rund 4,7 g aus den Bremsen (734 kg, Radius 0,335 m) plus Luftwiderstand, also 5,5 bis 6 g bei hohem Tempo, wie beim echten Auto. Unterschiede zwischen den Teams sind nicht belegt, deshalb bei allen gleich.

`tools/topspeed.py` rechnet ohne Ladedruck und taugt für die Hybrid-Autos nicht.

Nächster Schritt: laden, dann Quali-Session mit Grid 0 / 0 auswerten.

## ACFL F1 2023

Die zehn Autos `acfl_f1_2023_*` haben schon eigene Ordner, aber bis auf Kameras und Modell dieselbe Physik. `tools/team_staerke.py` mit `data/teams_2023.json` stellt sie ein; Basis ist `data.acd.bak` im jeweiligen Ordner (Zustand von ACFL), mehrfaches Anwenden summiert nichts auf.

**Stand 2026-11-14, im Spiel noch nicht getestet:**

- Leistung: Honda RBPT 995, Ferrari 995, Mercedes 990, Renault 970 PS (Schätzungen). Hier bekommen `power.lut` und `kers_torque.lut` denselben Faktor, weil der Elektroanteil der Mod ohnehin nicht den realen 120 kW entspricht.
- Abtrieb aus dem echten Abstand der Rennen 1 bis 8 (Daten wie `tools/quali_abstaende.py 2023`, siehe unten) mit denselben Empfindlichkeiten wie 2018 (0,09 / 0,16 / 0,04 s pro Prozent, ungeprüft). Balance bei allen 46,5 % vorn.
- Luftwiderstand nach Autokonzept (Schätzungen): Red Bull 0,97, Williams 0,95, Aston Martin 1,03. Weil der Red Bull als Bezug weniger Luftwiderstand hat, liegt sein Abtrieb-Faktor leicht unter 1.
- Gewicht: `TOTALMASS` 788 auf 798 kg (Mindestgewicht 2023 mit Fahrer).
- Mercedes angeglichen: Ihm fehlte `ctrl_turbo0.ini`, damit galt statt des Reglers der Wastegate-Wert 1,8 aus `engine.ini` (rechnerisch rund 10 % weniger Verbrennerleistung; so verstehe ich die Turbo-Logik von AC, im Spiel nicht nachgemessen). Er bekommt die Datei des Red Bull, dazu dessen `ai.ini` (KI schaltet bei 11650 statt 11450).
- Bremsen geprüft, nicht geändert: `MAX_TORQUE=5950`, `FRONT_SHARE=0.56`, rechnerisch rund 4,2 g aus den Bremsen plus Luftwiderstand.

| Team | Abstand Rennen 1–8 (s) | Leistung gesamt (PS) | Faktor Leistung | Faktor `CL_GAIN` | Faktor `CD_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|---|---|---|
| Red Bull RB19 | 0.00 | 995 | 1.0000 | 0.9867 | 0.97 | 763 kg |
| Aston Martin AMR23 (Wunsch, real +0.41) | +0.29 | 990 | 0.9950 | 0.9900 | 1.03 | 766 kg |
| Ferrari SF-23 | +0.34 | 995 | 1.0000 | 0.9622 | 1.00 | 744 kg |
| McLaren MCL60 (Wunsch, real +0.76) | +0.43 | 990 | 0.9950 | 0.9612 | 1.00 | 743 kg |
| Mercedes W14 | +0.48 | 990 | 0.9950 | 0.9556 | 1.00 | 739 kg |
| Alpine A523 | +0.61 | 970 | 0.9749 | 0.9769 | 1.00 | 756 kg |
| Haas VF-23 | +0.77 | 995 | 1.0000 | 0.9144 | 1.00 | 707 kg |
| Williams FW45 | +0.85 | 990 | 0.9950 | 0.8923 | 0.95 | 690 kg |
| Alfa Romeo C43 | +0.92 | 995 | 1.0000 | 0.8978 | 1.00 | 694 kg |
| AlphaTauri AT04 | +0.99 | 995 | 1.0000 | 0.8900 | 1.00 | 688 kg |

Saisonphase (2026-11-14, Wunsch des Nutzers): Die Abstände stammen aus den Rennen 1 bis 8 (Bahrain bis Kanada), also der Phase mit starkem Aston Martin, nicht aus der ganzen Saison (dort Ferrari +0,26, Mercedes +0,36, McLaren +0,41, Aston Martin +0,47, Alpine +0,61, Haas +0,78, Williams +0,79, AlphaTauri +0,87, Alfa Romeo +0,94). Der Aston Martin ist auf Wunsch 0,05 s vor den Ferrari gesetzt (in der Quali dieser Phase lag er 0,07 s dahinter, im Rennen war er meist die zweite Kraft). Der McLaren ist auf Wunsch 0,05 s vor den Mercedes gesetzt; real lag er in dieser Phase bei +0,76 und war erst ab Österreich (Rennen 9) so stark.

**Saisonmittel (2026-11-16, Wunsch des Nutzers, ersetzt die Tabelle und die Saisonphase oben, nicht getestet):** Abstände jetzt aus allen Rennen 2023 (`data/quali_abstaende.json`), ohne Wunsch-Verschiebungen. Leistung, Luftwiderstand und Gewicht unverändert.

| Team | Abstand Saison (s) | Faktor `CL_GAIN` | Abtrieb 200 km/h |
|---|---|---|---|
| Red Bull RB19 | 0.00 | 0.9867 | 763 kg |
| Ferrari SF-23 | +0.26 | 0.9711 | 751 kg |
| Mercedes W14 | +0.36 | 0.9689 | 749 kg |
| McLaren MCL60 | +0.41 | 0.9634 | 745 kg |
| Aston Martin AMR23 | +0.47 | 0.9700 | 750 kg |
| Alpine A523 | +0.61 | 0.9769 | 756 kg |
| Haas VF-23 | +0.78 | 0.9133 | 706 kg |
| Williams FW45 | +0.79 | 0.8989 | 695 kg |
| AlphaTauri AT04 | +0.87 | 0.9033 | 699 kg |
| Alfa Romeo C43 | +0.94 | 0.8956 | 693 kg |

Die Abtrieb-Werte in kg stammen aus derselben Schätzformel wie bei den anderen Jahrgängen und sind bei diesen Autos vermutlich zu niedrig (Bodeneffekt über Höhen-LUTs); die Verhältnisse zwischen den Teams stimmen.

Nächster Schritt: Quali-Session mit Grid 0 / 0 auswerten.

## Teamstärke für alle weiteren Jahrgänge (2026-11-16, im Spiel nicht getestet)

Dieselbe Methode wie 2017/2018 für 21 weitere Sätze mit 243 Autos. Fahrphysik, Geometrie und Gewicht bleiben je Jahrgang gleich, angepasst werden nur Leistung, Abtrieb und Luftwiderstand.

```
py -3.11 quali_f1db.py --f1db <Ordner mit f1db-*.csv>      (echte Abstände aller Jahre -> data/quali_abstaende.json)
py -3.11 plaene_bauen.py                                     (data/teams_<satz>.json aus Abständen und Recherche)
py -3.11 team_staerke.py --ac <AC> --plan ../data/teams_2001.json [--apply]
py -3.11 bestand.py --ac <AC> --prefix f1_2001_ [--bak]     (Gewicht, Leistung, Abtrieb, CdA je Auto)
```

- **Abstände:** F1DB (`f1db-csv.zip`, CC BY 4.0), weil die API von `quali_abstaende.py` vor 2003 kaum Zeiten hat. Gleiche Rechnung, für 2008 identisches Ergebnis. 2003 bis 2005 wurde die gewertete Runde mit Rennsprit gefahren, diese Abstände sind unsicherer.
- **Motorleistung und Autokonzept:** `research/motoren_*.json`, je Team mit Motor, PS, Spanne, Sicherheit und Quellen. Fast alles sind Presse- und Forenschätzungen; die Verhältnisse innerhalb einer Saison zählen, nicht die absoluten Zahlen.
- **Leistung:** Der stärkste echte Motor bekommt die höchste Leistung der Mod, die anderen im Verhältnis der geschätzten PS. Kein Auto wird stärker als das stärkste der Mod, die Übersetzungen passen deshalb weiter.
- **Abtrieb:** Bezug ist das schnellste echte Team. Rückstand = (Abstand − Motor − Luftwiderstand − Gewicht) / Empfindlichkeit, als Faktor auf alle `CL_GAIN`, die Balance bleibt. Untergrenze 65 % des Bezugs (Hybride 80 %), weil die KI mit sehr wenig Abtrieb einbricht; der nicht abgebildete Rest steht in der Ausgabe ("Rest") und bleibt fürs Grid.
- **Luftwiderstand:** Unterschiede der Mod bleiben und gehen in die Rechnung ein. Faktoren aus der Recherche nur, wo sie belegt sind (zum Beispiel March 1988 0,96, Arrows 2000 0,96, Red Bull 2011/2013/2014 1,04). Williams 2014 (TRP): Die Mod gab dem FW36 25 % mehr Luftwiderstand als dem Mercedes, jetzt Mercedes x 0,96.
- **Gewicht:** Staffelungen je Team waren eine versteckte Rangfolge und sind durch einen Wert ersetzt: 1993 580, 1997/1998/2000 bis 2003 600, 2004 605, 2014 691 kg. Ausnahme 1988 nach Reglement: Turbos 615, Sauger 575 kg (540 bzw. 500 kg plus Fahrer).
- **Empfindlichkeiten:** Sauger 0,12 s pro Prozent Abtrieb, 0,095 s pro Prozent Leistung, 0,04 s pro Prozent Luftwiderstand, 0,024 s pro kg (aus den V8-Tests 2010); 2014 und 2026 0,09 / 0,16 / 0,04. Für diese Mods ungeprüft.
- **Sicherung:** `data.acd.bak` bzw. `<datei>.bak` im offenen data-Ordner. Gerechnet wird immer von dort, mehrfaches Anwenden summiert nichts auf. Nachstellen nach Tests über `FEST` in `plaene_bauen.py` (`cl`, `cd`).

| Satz | Autos | Bezug | Besonderheiten |
|---|---|---|---|
| 1988 `f1_1988_` | 18 | McLaren | alle hatten denselben Turbo; Sauger-Teams jetzt 85 bis 88 % der Leistung und 40 kg leichter. Ab Larrousse abwärts an der Abtrieb-Untergrenze, Rest bis 1,45 s |
| 1993 `f1_1993_` | 13 | Williams | Lola an der Untergrenze (Rest 0,57 s) |
| 1994 `acfl_1994_` | 14 | Benetton | Benetton hat in der Mod 6 % weniger Luftwiderstand, Williams und Ferrari die stärksten Motoren; Pacific Rest 1,7 s |
| 1996 `f1_1996_` | 11 | Williams | |
| 1997 `f1_1997_`, `gp_1997_` | 11 + 11 | Williams | Lola T97/30 unverändert (war nie qualifiziert) |
| 1998 `gp_1998_` | 11 | McLaren | Reifenkrieg steckt im Abtrieb, die Mod hat nur einen Reifen |
| 1999 `f1_1999_` | 11 | McLaren | Gewicht 675 kg der Mod belassen (einheitlich) |
| 2000 `gp_2000_` | 11 | Ferrari | |
| 2001 `f1_2001_` | 11 | Ferrari | stärkster Motor BMW |
| 2002 `F1_2002_` | 12 | Ferrari | Abstufung des Modders ersetzt |
| 2003 `f1_2003_` | 10 | Ferrari | Renault: schwächster Motor, dafür 2,5 % mehr Abtrieb als Ferrari |
| 2004 `F1_2004_`, `msf_2004_` | 11 + 9 | Ferrari / BAR | MSF hat keinen Ferrari; Minardi an der Untergrenze |
| 2006 `cim_2006_`, `F1_2006_` (TRP) | 11 + 12 | Ferrari | Cimmerian: Reifenkrieg bleibt, Bridgestone-Teams 0,3 s angerechnet (Schätzung). TRP: Ferrari hatte 846 kg Abtrieb gegen rund 600 beim Rest, Bezug jetzt 663 kg |
| 2007 `cim_2007_` | 11 | McLaren | |
| 2011 `cim_2011_` | 12 | Red Bull | Lotus, HRT, Virgin ohne KERS (`kers.ini` entfernt), HRT und Virgin an der Untergrenze |
| 2013 `cim_2013_` | 11 | Mercedes | |
| 2014 `f1_2014_` (TRP) | 11 | Mercedes | Renault-Teams 91 %, Ferrari-Teams 93 % Leistung |
| 2026 `f1_2026_` (TRP) | 11 | Mercedes | Honda 94 % Leistung; Cadillac an der Untergrenze |

Nicht angefasst: 2025 (zehn Autos von drei Autoren mit verschiedenen Aero-Modellen, braucht eine Quali-Session als Ausgangsmessung), Einzelautos ohne Feld (1983, 1992, 2005, 2019 bis 2021, 2024), `F1_2006_early_mclaren`, `F1_2006_Renault_R26_S1_Spec`, `mercedes_W05_Hybrid`, `msf_williams_fw26_Vers_B` (jeweils anderes Aero-Modell).

Aus dem Spiel entfernt und nach `content\cars_entfernt_2026-11-16` verschoben (4,6 GB, zurückschieben stellt sie wieder her): zehn `acfl_2006_*` und die elf 2014er von Mitchell Kakotsky.

Später am selben Tag auf Wunsch ebenfalls dorthin verschoben (64 Autos, jedes nach Autor und Version geprüft): MSF 2004 (10), F2004 Slicks und Step 0/1/3, ASR F2004, The Race Project 2006 (13) und der ACFL-McLaren 2006, VRC McLenna MC22, TRP 2009 Version 1.0 (`trp_2009_*`, 14), VRC FW31 (2), Cimmerian 2010 Classic Cars, FW32 und VR-01 (S2 bleiben), RB7 und AMR23 von Deploy/Senna, RB9 von Buba, W05 Hybrid von GCTeam, SF71H von SPMod, SF90, die vier W11 von 2020 und `f1_2023_amr23`. Die Sätze "2004 `msf_2004_`" und "2006 `F1_2006_` (TRP)" in der Tabelle oben gibt es damit nicht mehr, ihre Pläne sind gelöscht.

## Formula Hybrid 2019 und 2020: Team-Autos (2026-11-16, nicht geladen, nicht getestet)

Wie 2017/2018: `tools/plaene_hybrid.py` baut `data/teams_2019.json` und `data/teams_2020.json`, `team_autos.py` je zehn Autos `rss_formula_hybrid_<jahr>_<team>` (Hardlinks, je zwei Skins), `team_staerke.py` setzt die Stärke. Mercedes ist in beiden Jahren der Bezug und behält die Werte von RSS. Leistung aus `research/motoren_2019_2020.json` (aus belegten Abständen abgeleitet, keine offiziellen Zahlen), Empfindlichkeiten wie 2018 (0,09 / 0,16 / 0,04, ungeprüft), skaliert wird nur `power.lut`.

| 2019 | Abstand (s) | PS | `power.lut` | `CL_GAIN` | `CD_GAIN` |
|---|---|---|---|---|---|
| Mercedes W10 | 0.00 | 1000 | 1.0000 | 1.0000 | 1.00 |
| Ferrari SF90 | +0.03 | 1020 | 1.0245 | 0.9478 | 0.97 |
| Red Bull RB15 (Honda) | +0.29 | 970 | 0.9633 | 1.0211 | 1.00 |
| McLaren MCL34 (Renault) | +0.73 | 985 | 0.9817 | 0.9456 | 1.00 |
| Haas VF-19 | +1.01 | 1020 | 1.0245 | 0.8522 | 1.00 |
| Renault R.S.19 | +1.03 | 985 | 0.9817 | 0.9122 | 1.00 |
| Toro Rosso STR14 | +1.08 | 970 | 0.9633 | 0.9333 | 1.00 |
| Alfa Romeo C38 | +1.19 | 1020 | 1.0245 | 0.8322 | 1.00 |
| Racing Point RP19 | +1.26 | 1000 | 1.0000 | 0.8600 | 1.00 |
| Williams FW42 | +2.76 | 1000 | 1.0000 | 0.8200 (gedeckelt) | 1.08 |

| 2020 | Abstand (s) | PS | `power.lut` | `CL_GAIN` | `CD_GAIN` |
|---|---|---|---|---|---|
| Mercedes W11 | 0.00 | 1010 | 1.0000 | 1.0000 | 1.00 |
| Red Bull RB16 (Honda) | +0.42 | 980 | 0.9638 | 1.0061 | 1.00 |
| Racing Point RP20 | +0.70 | 1010 | 1.0000 | 0.9222 | 1.00 |
| McLaren MCL35 (Renault) | +0.80 | 985 | 0.9698 | 0.9551 | 1.00 |
| Ferrari SF1000 | +0.88 | 960 | 0.9397 | 1.0125 | 1.05 |
| AlphaTauri AT01 | +0.89 | 980 | 0.9638 | 0.9539 | 1.00 |
| Renault R.S.20 | +0.95 | 985 | 0.9698 | 0.9384 | 1.00 |
| Williams FW43 | +1.59 | 1010 | 1.0000 | 0.8200 (gedeckelt) | 1.00 |
| Alfa Romeo C39 | +1.75 | 960 | 0.9397 | 0.8936 | 1.00 |
| Haas VF-20 | +1.80 | 960 | 0.9397 | 0.8880 | 1.00 |

Ferrari 2019 hat den stärksten Motor (Schätzungen 20 bis 50 PS Vorsprung, hier 20) und wenig Luftwiderstand, dafür 5 % weniger Abtrieb; 2020 fehlen dem Ferrari-Motor 60 PS. Der Williams 2019 bleibt wegen der Abtrieb-Untergrenze rechnerisch etwa 0,8 s zu nah an der Spitze. Luftwiderstands-Faktoren nur für Ferrari übernommen, die übrigen Vorschläge der Recherche waren schwach belegt.

## 2021, 2024 und 2025 (2026-11-16, nicht geladen, nicht getestet)

Recherche in `research/motoren_2021_2024.json`, Pläne `data/teams_2021.json`, `teams_2024.json` (beide aus `plaene_hybrid.py`) und `teams_2025.json` (`plaene_bauen.py`).

- **2021:** zehn Team-Autos `acfl_f1_2021_<team>` aus `acfl_f1_2021` (je zwei Fahrer-Skins). Bezug Mercedes. Honda und Mercedes 1005, Renault 985, Ferrari 980 PS; `power.lut` und `kers_torque.lut` mit demselben Faktor wie bei ACFL 2023. McLaren Luftwiderstand 0,97 (gut belegt), Haas-Abtrieb bei 0,82 gedeckelt (gerechnet 0,80).
- **2024:** zehn Team-Autos `rss_formula_hybrid_2024_<team>`. Die Formula Hybrid 2024 hat keine Team-Skins, nur acht Hausfarben von RSS (`00_fh_2024_24` bis `07_fh_2017_17`); alle Team-Autos tragen deshalb die 2024er Hausfarbe und sehen gleich aus. Echte Skins lassen sich in `skins\` des jeweiligen Team-Ordners legen. Bezug Red Bull, Honda und Ferrari 995, Mercedes 990, Renault 975 PS.
- **2025:** acht Autos der Deploy/Senna-Familie (McLaren, Red Bull, Mercedes, Ferrari, Williams, Racing Bulls, Aston Martin, Sauber von Forbys). Sie lagen in zwei Physik-Ständen vor (Aston Martin und Racing Bulls mit 8 % weniger Reifengrip, mehr Abtrieb und anderer Motorkurve). Deshalb bekommen alle `tyres.ini`, `power.lut` und die sieben gemeinsamen Flügel `WING_0` bis `WING_6` (BODY bis HALO) des McLaren samt deren LUTs (`angleichen` im Plan), eigene Zusatzflügel ab Index 7 bleiben, danach die Teamfaktoren. Gewicht 800 kg. Fahrwerk, Getriebe und Elektronik bleiben je Auto. Alpine und Haas (SuzQ, anderes Modell) sind unverändert; ihr Niveau gegenüber den acht anderen ist ungeprüft.

| 2021 | Abstand | `CL_GAIN` | 2024 | Abstand | `CL_GAIN` | 2025 | Abstand | Abtrieb |
|---|---|---|---|---|---|---|---|---|
| Mercedes | 0.00 | 1.0000 | Red Bull | 0.00 | 1.0000 | McLaren | 0.00 | 1035 kg |
| Red Bull | +0.15 | 0.9833 | Ferrari | +0.14 | 0.9844 | Red Bull | +0.28 | 994 kg |
| Ferrari | +0.49 | 0.9898 | McLaren | +0.19 | 0.9878 | Mercedes | +0.30 | 1001 kg |
| McLaren | +0.51 | 0.9300 | Mercedes | +0.28 | 0.9778 | Ferrari | +0.38 | 982 kg |
| AlphaTauri | +0.65 | 0.9278 | Aston Martin | +0.49 | 0.9545 | Williams | +0.52 | 976 kg |
| Alpine | +0.80 | 0.9465 | RB | +0.59 | 0.9344 | Racing Bulls | +0.52 | 966 kg |
| Aston Martin | +0.96 | 0.8933 | Haas | +0.68 | 0.9244 | Aston Martin | +0.58 | 969 kg |
| Alfa Romeo | +1.13 | 0.9187 | Williams | +0.73 | 0.9278 | Sauber | +0.79 | 935 kg |
| Williams | +1.17 | 0.8700 | Alpine | +0.80 | 0.9468 | | | |
| Haas | +2.18 | 0.8200 | Sauber | +1.02 | 0.8867 | | | |

`team_staerke.py --pruefen` vergleicht den Sollstand eines Plans mit dem Spielordner (2026-11-16: alle 27 Pläne stimmen).

## 1990, 1995 und 2016 (2026-11-16, nicht geladen, nicht getestet)

Neue Mods, gleiche Methode (`plaene_bauen.py`, `research/motoren_1990_1995_2016.json`, Brands `F1 1990`, `F1 1995`, `F1 2016`).

| Satz | Autos | Bezug | Besonderheiten |
|---|---|---|---|
| 1990 `f1_1990_` (Sim Dream) | 19 | McLaren | Alle hatten denselben Motor und dieselbe Aero, Gewicht je Team 675 bis 790 kg, jetzt 575 kg (500 kg plus Fahrer, wie 1993 aus derselben Mod-Familie). Honda 700, Ferrari 690, Renault 669, Kunden-DFR 613 PS. Tyrrell 0,97 und Leyton House 0,96 Luftwiderstand (gut belegt). Coloni an der Abtrieb-Untergrenze (Rest 1,3 s). Life hat nie eine Quali-Zeit gesetzt: fester Abtrieb an der Untergrenze und der W12 mit 477 PS (im Modell 508 statt 722 PS) |
| 1995 `f1_1995_` (sagastiiim) | 12 | Williams | kein Ferrari in der Mod. Gewicht 650 bis 730 auf 595 kg. Renault 715, Mercedes 700, Ford ED 605 PS. Pacific und Forti an der Untergrenze (Rest 1,2 und 1,5 s) |
| 2016 `acfl_2016_*_off` (ACFL) | 11 | Mercedes | Die Mod staffelte den Luftwiderstand um 19 % als Rangfolge (Manor, Renault, Sauber am höchsten). Jetzt alle auf dem Wert des Mercedes (`cd_angleichen` im Plan), darauf Red Bull 1,04, Williams und Force India 0,97 (gut belegt). Mercedes 930, Ferrari 912, Renault 885, Ferrari 2015 im Toro Rosso 868, Honda 858 PS. Manor und Sauber an der Untergrenze von 80 % (Rest 0,5 und 0,25 s) |

Stand der Prüfung mit `--pruefen` nach diesen Sätzen: 344 Autos in 30 Plänen stimmen mit dem Spielordner überein.

## F3 und F4 (RSS), Team-Autos ohne Teamstärke (2026-11-16, nicht geladen)

Einheitsserien: `team_autos.py` legt je Team einen Ordner an, die Physik ist bei allen die des Grundautos. Die Pläne tragen `prefix` (Name im Spiel) und `brand` statt `jahr`.

- **F3** (`data/teams_f3.json`, aus `rss_formula_rss_3_v6`): fünf Autos `rss_formula_rss_3_v6_<farbe>` mit je drei Skins, Brand `F3`. Die Skins von RSS haben keine Teamnamen, die Teams heißen nach der Farbe (Blau 17 bis 19, Schwarz-Gelb 20 bis 22, Orange 23 bis 25, Rot-Weiß 26 bis 28, Schwarz-Grün 29 bis 31).
- **F4** (`data/teams_f4.json`, aus `rss_formula_rss_4`): acht Autos mit je zwei Skins, Brand `F4`, Teamnamen von RSS. Greenery FH hat nur den Skin #85; der zweite ist eine Kopie mit der Nummer 86 (`skin_kopien` im Plan). Die Skins ohne Team (white, carbon, black) sind nicht dabei.

Die Grundautos bleiben unverändert unter `Race Sim Studio`.

Ebenfalls nach `content\cars_entfernt_2026-11-16` verschoben: `Alpine_A521` und `red_bull_rb16b_ds` (Deploy/Senna, 2021).

## Brands nach Saison

Ausnahmen auf Wunsch: Ponz 2012 (`f1_2012_*`) unter `Ponz F1`, die Formula-Hybrid-Grundautos 2018, 2018 S1, 2019 und 2020 unter `Race Sim Studio`, `acr_ferrari_sf71h` unter `Ferrari`.


`tools/brands_nach_jahr.py` setzt die Brand aller F1-Mod-Autos auf `F1 <Jahr>` (The Race Project 2026: `F1 2026 TRP`). Alte Brands in `data/brands_vorher.json`, zurück mit `--restore`. Kunos-Originale bleiben unberührt.

## Technik-Tricks (2026-12-04, gebaut, nichts im Spiel getestet)

Plan und Stand: `PLAN_technik.md`. Recherche: `research/technik_tricks_*.md`, maßgeblich ist `research/technik_tricks_faktencheck.md`.

- **Tests zuerst:** `TEST_technik.md` beschreibt T1 (Auto-Script bei KI), T2 (Physik-Zugriff der App), T3 (TC bei KI), T4 (`ac.setWingGain`). Ergebnisse hier eintragen.
- **Auto-Script:** `script/technik.lua` (Quali-Zusatzleistung, F-Duct, Testmodus), eingebaut mit `py -3.11 tools/technik_script.py --ac <AC> --plan data/technik_<satz>.json [--stufe N] --apply`, entfernt mit `--entfernen`. Sichert `data.acd.bak` einmalig, löst Hardlinks der Team-Autos, verträgt sich mit dem Hook von mechanical-failures. Nach `mechanical-failures\tools\install.py --pack` neu einbauen.
- **Quali-Modus:** 2017 keiner, 2018 20 PS für Mercedes- und Ferrari-Motoren, 2019 10 PS Mercedes, 2020 bis Monza 15 PS (Stufe 1), danach keiner (Stufe 2). Werte aus `tools/quali_q3_gewinn.py` (Q3 gegen Q2 in F1DB), Schätzung.
- **Saisonstufen aus Daten:** `tools/stufen_bauen.py --f1db <Ordner>` schreibt `data/stufen_1997.json`, `stufen_2006_cim.json`, `stufen_2019.json`; `tools/saison_stufen.py` schaltet jetzt auch Leistung. 2013, 2014 und 2018 lagen im Rauschen und sind verworfen.
- **2003:** Abstände aus der Freitags-Session mit wenig Sprit, `data/teams_2003.json` neu gebaut, im Spielordner noch nicht angewendet. 2004 unverändert (`research/quali_sprit_2003_2004.md`).
- **Reifenkrieg je Strecke:** untersucht und nicht gebaut (`research/reifenkrieg.md`).
