# Quali-Abstände 2003 und 2004 ohne Rennsprit

**Entscheidung:** 2003 übernommen (Freitagssitzung, `niedrigsprit=True`). 2004 geprüft und verworfen, 2004 rechnet wie bisher mit der
gewerteten Runde. Beleg: Williams liegt in der ersten Sitzung 0,61 s vor Ferrari (Ferrari langsamer in 9 von 15 Rennen), obwohl Ferrari
2004 15 von 18 Rennen gewann; die Spitze fuhr diese Sitzung nicht voll. Die 2004-Tabelle unten ist nur Dokumentation, sie ist nicht im Plan.

Ausgeschlossene Rennen 2003 (Median aller Autos über 3 % hinter der Bestzeit): Runde 3 Brasilien (3,9 %), 8 Kanada (7,1 %),
10 Frankreich (7,8 %), 15 USA (3,3 %). Alle vier haben Fahrer mit über 7 bis 14 % Rückstand, also keine trockenen Rennen mit knappem
Feld; Regen am Freitag kenne ich aus dem Gedächtnis sicher nur für Brasilien und Kanada, bei Frankreich und USA ist das nicht belegt.
Ohne Filter lägen Williams 0,76 s und Toyota 1,83 s statt 0,48 s und 1,38 s, die Rangfolge ändert sich also deutlich.

## Problem

2003 und 2004 wurde die startplatzentscheidende Runde mit Rennsprit gefahren (grob 0,3 s je 10 kg). Die bisherigen
Abstände in `data/quali_abstaende.json` enthielten deshalb die Spritstrategie der Teams, nicht nur die Autostärke.

## Quelle und Methode

- F1DB `f1db-races-qualifying-1-results.csv` (Sitzung 1, Einzelrunde mit wenig Sprit): 2003 Freitag, 2004 erster Lauf am Samstag.
  Die Tabelle `qualifying-results` (identisch mit `qualifying-2-results`) ist die gewertete Rennsprit-Runde und bleibt für alle anderen Jahre.
- Abdeckung: 2003 16 Rennen, 2004 18 Rennen, jeweils alle zehn Teams in jedem Rennen mit Zeit.
- Rechnung wie bisher (beste Teamrunde je Rennen, Median über die Saison, mal 0,85), aber ohne Rennen, in denen der Median
  aller Autos mehr als 3 % hinter der Bestzeit liegt (nass, abtrocknend, Abbruch). Das trifft 2003 die Runden 3, 8, 10, 15
  (Brasilien, Kanada, Frankreich, USA; Nürburgring Runde 9 ist mit Median 2,5 % nur wegen der Spitze durchgerutscht,
  dort liegen aber sechs Autos über 24 % zurück, der Median dämpft es) und 2004 die Runden 11, 14, 17. Je Team bleiben 12 bzw. 15 Rennen.
- Umsetzung: `tools/quali_f1db.py`, `lade(..., niedrigsprit=True)` und `abstaende(..., niedrigsprit=True)`; nur `main()` nutzt das.
  Die Datei wurde nur für 2003 und 2004 neu geschrieben (der Lauf über alle Jahre hätte auch 2026 aus der neueren F1DB-Ausgabe verändert).

## Prüfung

- 2003 Australien, Freitag: Barrichello 1:26.372 vor Räikkönen (McLaren) und Villeneuve (BAR); Samstag (gewertet): M. Schumacher 1:27.173.
  Die Samstagszeit stimmt mit meinem Wissen zur Pole überein; die Freitagsreihenfolge habe ich nicht unabhängig belegt (Schätzung aus dem Gedächtnis: plausibel).
- 2004 Australien: Pole Schumacher 1:24.408 stimmt mit der gewerteten Tabelle; die Reihenfolge der ersten Sitzung (Montoya 1:25.226 vorn) ließ sich nicht gegenprüfen.
- Alte und neue Rechnung wurden auf denselben F1DB-Daten für alle Jahre ab 1980 verglichen: Ausgabe ohne `niedrigsprit` byte-identisch; mit Flag ändern sich nur 2003 und 2004.

## Grenzen

- 2004: Fahrer fuhren in Sitzung 1 teils absichtlich langsam, um die Reihenfolge in Sitzung 2 zu beeinflussen. Gedämpft durch Median über
  die Saison und die bessere der zwei Teamzeiten; nur ein Rennen fällt dadurch auf (Runde 11, Ferrari 10 % hinter Williams, Nässe, ist ausgeschlossen).
  Sonst keine auffälligen Abbrüche (nur Minardi bis 9 % hinter dem Feld, das ist normal).
- Die Strecke ist in Sitzung 1 noch wenig gummiert und ändert sich mit der Startnummer; Zeiten streuen vermutlich stärker (nicht gemessen).
- Jahr 2003 Freitag: wechselnde Streckenverhältnisse (Rennen mit Regen ausgeschlossen, Ränder unscharf).

## Vorher/nachher (Abstand auf einer 85-s-Runde; Abtrieb mit 0,12 s je Prozent, Sensitivität des Satzes, ungeprüft)

2003:

| Team | alt | neu | Abtrieb alt -> neu |
|---|---|---|---|
| Ferrari | 0,00 s | 0,00 s | 0 -> 0 % |
| Williams | 0,27 s (0,32 %) | 0,48 s (0,56 %) | 2,3 -> 4,0 % |
| Renault | 0,53 s | 0,77 s | 4,4 -> 6,4 % |
| McLaren | 0,54 s | 0,82 s | 4,5 -> 6,8 % |
| Jaguar | 1,35 s | 1,03 s | 11,3 -> 8,6 % |
| Toyota | 1,14 s | 1,38 s | 9,5 -> 11,5 % |
| BAR | 1,41 s | 1,40 s | 11,8 -> 11,7 % |
| Sauber | 1,78 s | 1,78 s | 14,8 -> 14,8 % |
| Jordan | 2,10 s | 2,13 s | 17,5 -> 17,8 % |
| Minardi | 4,31 s | 3,94 s | 35,9 -> 32,8 % |

2004 (neue Bezugsbasis ist Williams, vorher Ferrari):

| Team | alt | neu | Abtrieb alt -> neu |
|---|---|---|---|
| Williams | 0,58 s | 0,00 s | 4,8 -> 0 % |
| Ferrari | 0,00 s | 0,61 s | 0 -> 5,1 % |
| BAR | 0,56 s | 0,67 s | 4,7 -> 5,6 % |
| McLaren | 1,05 s | 0,73 s | 8,8 -> 6,1 % |
| Renault | 0,85 s | 0,76 s | 7,1 -> 6,3 % |
| Toyota | 1,49 s | 1,01 s | 12,4 -> 8,4 % |
| Sauber | 2,21 s | 1,06 s | 18,4 -> 8,8 % |
| Jaguar | 1,65 s | 1,91 s | 13,8 -> 15,9 % |
| Jordan | 3,30 s | 2,94 s | 27,5 -> 24,5 % |
| Minardi | 5,54 s | 5,29 s | 46,2 -> 44,1 % |

(Abtrieb: die Prozentzahl ist der Abtrieb, den das Auto gegenüber dem besten Team weniger hat; kann nur Näherung sein, weil Leistung und Luftwiderstand in der Plan-Rechnung getrennt hinzukommen.)

## Urteil

- 2003: plausibler. Ferrari vorn, Williams/McLaren/Renault eng dahinter passt zur WM (Ferrari, Williams, McLaren, Renault; Titelentscheidung knapp). Die Mitte rückt zusammen, nur Toyota und BAR ordnen sich anders. Der Unterschied ist klein (meist unter 0,3 s), die Stichprobe 12 Rennen.
- 2004: nur teilweise plausibel. Sauber (1,06 s statt 2,21 s) und Toyota passen besser zu 2002/2006, wo Sauber und Toyota im Mittelfeld lagen. Aber Williams 0,61 s vor Ferrari widerspricht der Saison (Ferrari 15 Siege von 18, Williams einer). Ferrari war in Sitzung 1 in 9 der 15 gewerteten Rennen langsamer als Williams; das spricht für Taktik (Ferrari fuhr Sitzung 1 nicht auf Zeit, Schätzung) oder Reifen/Streckenzustand. Bei 2004 ist die Rennsprit-Zeit für die Spitze die bessere Quelle und die Niedrigspritzeit für das Mittelfeld. Vorschlag für den Nutzer: Spitze (Ferrari, Williams, BAR, Renault, McLaren) per Hand aus der alten Spalte übernehmen, wenn das Auto-Verhältnis im Spiel nicht stimmt.
- Ein Vergleich mit 2002 (Rennsprit nicht verzerrt, Abstand Williams 0,21 s, McLaren 1,06 s) und 2006 (Renault 0,26 s, McLaren 0,51 s) zeigt: ein enges Feld an der Spitze, Mittelfeld 1 bis 2 s.

## Nachtrag aus der Gegenprüfung (2026-12-04)

- Wikipedia bestätigt Regen bzw. abtrocknende Strecke am Freitag in Brasilien, Frankreich und den USA 2003; für Kanada steht es dort nicht, die Zeiten (Median 7 % hinter der Bestzeit) sprechen dafür.
- Die Freitags-Session 2003 lief in WM-Reihenfolge, die Führenden fuhren zuerst. Die Streckenentwicklung kann die Spitzenteams benachteiligen. Auffällig: Jaguar liegt jetzt vor Toyota und BAR, real war es umgekehrt. Die neuen Werte tauschen also die Sprit-Verzerrung gegen eine kleinere, aber systematische Verzerrung.
- Die 3-%-Regel für nasse Sitzungen ist eine Setzung; San Marino (2,5 %) bleibt knapp drin.
