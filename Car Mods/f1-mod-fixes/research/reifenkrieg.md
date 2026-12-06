# Reifenkrieg je Strecke (Plan Phase 7): Auswertung F1DB 1997 bis 2006

Stand 2026-12-04. Skript `tools/reifenkrieg.py`, Ergebnisse `data/reifen_<jahr>.json` (1997, 1998, 2001 bis 2004, 2006). 2005 wurde nur für die Wiederholbarkeit mitgerechnet. Quelle F1DB (CC BY 4.0).

## Ergebnis in einem Satz

Die Daten zeigen in vielen Rennen eine echte, über das Teamrauschen hinausgehende Abweichung zwischen den Herstellern, aber sie **wiederholt sich nicht von Jahr zu Jahr an derselben Strecke**. Ein Grip-Zuschlag je Strecke ist damit nicht belegt. Empfehlung: **nicht bauen** (Begründung und die eine Ausnahme unten).

## Methode

1. Je Rennen und Team beste Quali-Zeit beider Fahrer, Abstand zum schnellsten Team in Prozent (Rechnung wie `quali_f1db.py`). 2003/2004: nur die erste Quali-Sitzung (Freitag, ohne Rennsprit), Rennen ohne Daten entfallen. 2006: Mittel aus "nur Q1" und "bestes aus Q1/Q2". Teams mit weniger als 5 Rennen fallen heraus.
2. Rest = Abstand minus Saison-Median des Teams (positiv = langsamer als sonst). Der Median wird nur aus trockenen Rennen gebildet.
3. Effekt eines Herstellers im Rennen = minus Mittel der Reste seiner Teams. Reifeneffekt (`differenz_pct`) = Effekt Bridgestone minus Effekt des Gegners (Goodyear 1997/98, Michelin ab 2001), in Prozent der Rundenzeit. Positiv = Bridgestone besser als sonst.
4. Rauschen: gepoolte Streuung der Teams innerhalb desselben Herstellers (nur trockene Rennen, 0,47 bis 0,72 %), Standardfehler = Streuung mal Wurzel(1/nA + 1/nB), also 0,28 bis 0,47 %. Dazu Permutationstest, der die Reifenlabels der Teams im Rennen mischt (exakt, 210 bis 462 Zuordnungen). Mit 4 bis 7 Teams je Hersteller ist der Test grob.
5. Nass-Verdacht: Polezeit mehr als 6 % über dem Median der Streckenvariante (alle Jahre der Rechnung) oder Streuung der Reste über dem Doppelten des Saison-Medians. Das trifft 0 bis 5 Rennen je Jahr (2003: 5 von 16, Freitagsquali; 2004: 2; 2005: 7). Betroffene Rennen stehen in der JSON mit `nass_verdacht: true` und sind nie belastbar. Die Erkennung ist grob (z. B. Österreich 1998 mit +1,3 % ist möglicherweise gar nicht nass).

## Regel "belastbar"

Rennen nicht nass, mindestens 2 Teams je Hersteller, |Differenz| mindestens 0,20 %, |z| mindestens 2, Permutations-p höchstens 0,10, und die Differenz ohne das beste Team je Hersteller hat dasselbe Vorzeichen und mindestens die halbe Größe. Das ist eine Regel für "in diesem Rennen auffällig", nicht für "Eigenschaft der Strecke".

## Belastbare Rennen je Jahr

Spalten: Runde, Rennen (Strecke), Differenz in % Rundenzeit, Differenz ohne Top-Teams, Standardfehler, Permutations-p, Teams Bridgestone/Gegner, Grip-Schätzung in % (Differenz / 0,3, **Schätzung**, siehe unten). Positiv = Bridgestone schneller als sonst.

### 1997 (Bridgestone gegen Goodyear)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % (Schätzung) |
|---|---|---|---|---|---|---|---|
| 6 | Spanien (Catalunya) | -1,54 | -1,49 | 0,37 | 0,006 | 4/7 | -5,1 |
| 9 | Großbritannien (Silverstone) | -0,86 | -0,82 | 0,37 | 0,009 | 4/7 | -2,9 |
| 14 | Österreich (Spielberg) | +0,93 | +0,91 | 0,37 | 0,009 | 4/7 | +3,1 |
| 17 | Europa (Jerez) | +0,80 | +0,90 | 0,37 | 0,070 | 4/7 | +2,7 |

### 1998 (Bridgestone gegen Goodyear)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 2 | Brasilien (Interlagos) | +0,71 | +0,64 | 0,29 | 0,032 | 6/5 | +2,4 |
| 5 | Spanien (Catalunya) | +1,30 | +1,29 | 0,29 | 0,002 | 6/5 | +4,3 |
| 6 | Monaco | +1,26 | +1,41 | 0,29 | 0,017 | 6/5 | +4,2 |
| 9 | Großbritannien (Silverstone) | -0,68 | -0,81 | 0,29 | 0,058 | 6/5 | -2,2 |

### 2001 (Bridgestone gegen Michelin)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 6 | Österreich (Spielberg) | +0,79 | +1,03 | 0,28 | 0,035 | 6/5 | +2,6 |
| 7 | Monaco | -0,94 | -1,19 | 0,28 | 0,054 | 6/5 | -3,1 |
| 8 | Kanada (Montreal) | +0,73 | +0,83 | 0,28 | 0,004 | 6/5 | +2,5 |
| 11 | Großbritannien (Silverstone) | +1,16 | +1,01 | 0,28 | 0,006 | 6/5 | +3,9 |
| 12 | Deutschland (Hockenheim) | -0,67 | -0,55 | 0,28 | 0,015 | 6/5 | -2,2 |
| 15 | Italien (Monza) | -0,70 | -0,68 | 0,28 | 0,041 | 6/5 | -2,3 |
| 17 | Japan (Suzuka) | -0,85 | -1,12 | 0,28 | 0,035 | 6/5 | -2,8 |

### 2002
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 3 | Brasilien (Interlagos) | -0,79 | -0,83 | 0,29 | 0,011 | 5/6 | -2,6 |
| 7 | Monaco | -0,70 | -0,65 | 0,29 | 0,095 | 5/6 | -2,3 |
| 13 | Ungarn (Hungaroring) | +0,69 | +0,77 | 0,31 | 0,081 | 4/6 | +2,3 |
| 14 | Belgien (Spa) | -0,89 | -1,17 | 0,31 | 0,024 | 4/6 | -3,0 |

### 2003 (Freitagssitzung; 5 von 16 Rennen nass-verdächtig, nur 11 trocken)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 2 | Malaysia (Sepang) | +0,91 | +1,05 | 0,40 | 0,016 | 5/5 | +3,0 |
| 6 | Österreich (Spielberg) | +0,91 | +0,97 | 0,40 | 0,032 | 5/5 | +3,0 |
| 7 | Monaco | +1,37 | +1,64 | 0,40 | 0,048 | 5/5 | +4,6 |
| 13 | Ungarn (Hungaroring) | -0,89 | -0,80 | 0,40 | 0,032 | 5/5 | -3,0 |

### 2004 (Freitagssitzung)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 13 | Ungarn (Hungaroring) | +1,60 | +1,38 | 0,47 | 0,005 | 4/6 | +5,3 |
| 16 | China (Shanghai) | +1,39 | +1,48 | 0,47 | 0,024 | 4/6 | +4,6 |
| 18 | Brasilien (Interlagos) | +1,23 | +1,39 | 0,47 | 0,005 | 4/6 | +4,1 |

### 2006 (Q1/Q2)
| R | Rennen | Diff % | ohne Top | SE | p | n | Grip % |
|---|---|---|---|---|---|---|---|
| 1 | Bahrain | -1,12 | -1,06 | 0,30 | 0,006 | 5/6 | -3,7 |
| 3 | Australien (Melbourne) | -1,03 | -0,95 | 0,30 | 0,063 | 5/6 | -3,4 |
| 8 | Großbritannien (Silverstone) | -0,87 | -0,84 | 0,30 | 0,065 | 5/6 | -2,9 |
| 11 | Frankreich (Magny-Cours) | +0,65 | +0,75 | 0,30 | 0,041 | 5/6 | +2,2 |
| 17 | Japan (Suzuka) | +0,77 | +0,77 | 0,30 | 0,013 | 5/6 | +2,6 |
| 18 | Brasilien (Interlagos) | +0,76 | +0,70 | 0,30 | 0,011 | 5/6 | +2,5 |

## Die drei Prüfungen

### 1. Signifikanz: ja, im einzelnen Rennen, aber das erklärt nichts über die Strecke

Die Streuung der Differenz über die trockenen Rennen (0,48 bis 0,81 %) liegt klar über dem Standardfehler (0,28 bis 0,47 %). Mittleres z² 2,1 bis 4,8 (bei reinem Rauschen wäre es 1), Ausnahme 2005 mit 1,0. 32 von 108 trockenen Rennen (30 %) erfüllen die Regel, bei reinem Rauschen wären es um 5 bis 10 %. Geschätzte echte Streuung der Differenz (Wurzel aus Varianz minus Standardfehler²): 0,38 bis 0,70 % je Jahr. Es gibt also ein gemeinsames Rennwochenende-Signal der Teams eines Herstellers. Ob es vom Reifen kommt, von Temperatur und Bedingungen, vom Motorlieferanten (Ferrari-Motor bei Sauber/Minardi) oder von Teamentwicklung, sagt die Rechnung nicht.

Ein Teil davon ist Saisonverlauf, nicht Strecke: 2003 fällt der Effekt über die Saison (Steigung -0,125 % je Runde, Korrelation mit der Rundennummer -0,79, erste Hälfte +0,59 %, zweite -0,33 %), 2006 steigt er (+0,10 % je Runde, r = +0,83, -0,56 % gegen +0,40 %), 2004 +0,06 je Runde. Nach Abzug des linearen Trends sinkt die geschätzte echte Streuung 2003 von 0,70 auf 0,34 %, 2006 von 0,55 auf 0,20 %, 2004 von 0,43 auf 0,33 %.

### 2. Ferrari: nicht der Hauptgrund, aber auch kein Gegenbeweis

- Ohne das beste Team je Hersteller (Ferrari bzw. Williams/Renault/Prost/McLaren) ändern sich die Differenzen kaum: Korrelation mit der vollen Differenz 0,96 bis 0,99, Streuung ohne Top-Teams 0,53 bis 0,86 % (voll 0,48 bis 0,81 %). Der Hersteller-Mittelwert wird von den Teams der Mittelfeld/Hinterreihe getragen (4 bis 7 Teams, davon nur eines Spitze), nicht von Ferrari.
- Korrelation der Differenz mit Ferraris eigenem Rest: 0,28 (2001) bis 0,85 (2006), 2002 0,54, 2003 0,56, 2004 0,71. Nur Top-Teams gegeneinander (Ferrari gegen bestes Michelin-Team): Korrelation mit der vollen Differenz 0,43 bis 0,94. Ferraris Streckenform steckt also deutlich im Wert, besonders 2004 und 2006, ist aber nicht die ganze Streuung.
- Zusätzlich ein Kontrollbefund: die Mittelfeld-Teams eines Herstellers bewegen sich im selben Rennen gemeinsam. Das gilt auch, wenn der Hersteller wechselt: 1997/98 (Goodyear/Bridgestone, andere Teams) sieht gleich aus.

### 3. Wiederholbarkeit: nein

Korrelation des Effekts je Strecke zwischen zwei Jahren (nur trockene Rennen, 9 bis 15 gemeinsame Strecken, Permutationstest):

| Maß | alle 28 Jahrespaare | benachbarte Jahre | Paare 2001 bis 2004 (6) |
|---|---|---|---|
| voll | r = +0,02 | -0,01 | -0,07 |
| ohne Top-Teams | +0,03 | +0,02 | -0,11 |
| ohne Top-Teams und ohne Saisontrend | +0,04 | -0,10 | -0,11 |

Nach Paaren: 2001-2002 +0,20, 2001-2003 +0,12, 2001-2004 +0,02, 2002-2003 -0,30, 2002-2004 +0,18, 2003-2004 -0,61 (p 0,05). Von 28 Paaren sind bei jeder Variante 1 bis 2 mit p < 0,05, das entspricht dem Zufall (1,4 erwartet), und die Vorzeichen sind überwiegend negativ (2001-2006 -0,66, 2003-2004 -0,61). Bei 9 bis 15 gemeinsamen Strecken wäre ein echtes Streckensignal mit r um 0,5 sichtbar gewesen (Standardfehler von r etwa 0,27). Grob geschätzt macht der Streckenanteil höchstens etwa ein Fünftel der echten Streuung aus, vermutlich weniger.

Beispiele für Widersprüche: Silverstone 1997 -0,86, 1998 -0,68, 2001 +1,16, 2002, 2003 und 2006 wieder negativ; Monaco 1998 +1,26, 2001 -0,94, 2002 -0,70, 2003 +1,37, 2004 -0,55; Catalunya 1997 -1,54, 1998 +1,30.

Einzige Strecke mit einheitlichem Vorzeichen über fünf Jahre: Österreich (A1-Ring) mit +0,93, +1,32 (nass-verdächtig), +0,79, +0,46, +0,91, gegen zwei verschiedene Gegner (Goodyear, Michelin), auch ohne Top-Teams positiv. Reiner Zufall wäre fünf Mal dasselbe Vorzeichen mit 6 % (zweiseitig), aber bei etwa 17 untersuchten Strecken ist ein solcher Fall zu erwarten. Zu schwach, um darauf etwas zu bauen. Monza (fünf Mal negativ von 1997 bis 2003, 2004 und 2006 leicht positiv) ist dasselbe Muster, noch schwächer.

### Nasse Sessions

Wetter verzerrt stark (Polezeit bis +22 % gegen Streckenmedian, Differenzen bis +5 % und -3,8 %). Das Skript markiert sie, rechnet sie aus Median und Rauschschätzung heraus und macht sie nie belastbar. Die Markierung ist heuristisch; Rennen im Grenzbereich (Streuung 1,5- bis 2-fach) sind nicht markiert.

## Umrechnung in Grip: Schätzung

0,12 s je Prozent Abtrieb ergibt auf einer 85-s-Runde rund 0,14 % Rundenzeit je Prozent Abtrieb, also 1 % Rundenzeit etwa 7 % Abtrieb. Für Reifengrip nehme ich v ~ Wurzel(Grip) in Kurven und rund 60 % der Runde gripbegrenzt, das ergibt 0,3 % Rundenzeit je Prozent Grip, also 1 % Rundenzeit etwa 3,3 % Grip. Beides sind Schätzungen ohne Messung im Spiel. Die belastbaren Differenzen (0,65 bis 1,6 %) entsprächen damit 2 bis 5 % Grip.

## Empfehlung

**Den Streckenzuschlag je Reifenhersteller nicht bauen.**

- Die Differenz im Einzelrennen ist größer als das Rauschen, wiederholt sich aber nicht an derselben Strecke (Korrelation der Jahre um null). Ein Zuschlag je Strecke würde damit in der Hälfte der Fälle in die falsche Richtung zeigen.
- Der Effekt (0,7 bis 1,6 % der Rundenzeit, geschätzt 2 bis 5 % Grip) ist für die KI groß genug, um Quali und Rennen zu kippen. Ein falsch gesetzter Wert schadet mehr, als er nützt.
- Keine unabhängige Quelle je Strecke (Plan: Pressezahlen gibt es nicht), die Daten tragen es nicht.
- Dem Nutzer wäre mit der vorhandenen Teamstärke je Saison (Median) schon gedient: dort steckt der mittlere Reifenvorteil des Herstellers bereits drin.

Falls später doch etwas davon gewünscht wird, dann nur diese beiden Varianten, beide mit Vorbehalt:
1. **Saisonstufen statt Strecken** (passt zu `tools/saison_stufen.py`): 2003 (Bridgestone erste Saisonhälfte +0,6 %, danach -0,3 %) und 2006 (Gegenrichtung, -0,6 % dann +0,4 %). Auch das ist Entwicklung des Autos und der Reifen zugleich, nicht sauber vom Reifen trennbar; Ferrari ist jedes Jahr der einzige Spitzenvertreter von Bridgestone.
2. **Nur Österreich 1997 bis 2003**: Bridgestone etwa +0,8 % Rundenzeit (Schätzung rund +2,5 % Grip). Ein einzelner Streckenfall unter 17, nicht ohne Mehrfachtest-Vorbehalt zu begründen, und nur sinnvoll, wenn ein A1-Ring in AC liegt. Ich würde es nicht bauen.

## Grenzen der Daten

- 4 bis 7 Teams je Hersteller, Teamstärke und Fahrerfehler sind das Rauschen; das Mittelfeld wiegt in einem Herstellermittel genauso viel wie die Spitze.
- Freitagsquali 2003/2004 ist kein Wettkampfmodus; Streckenzustand (Gummi) entwickelt sich über die Sitzung, Teams fahren in der Reihenfolge der WM-Wertung.
- Reifenwahl (Mischung), Temperatur und Streckenzustand je Wochenende fehlen. Sie sind die wahrscheinlichste Ursache der Rennen-zu-Rennen-Streuung und für AC (feste Strecke, KI ohne Wetterwissen) nicht je Strecke abbildbar.
- 2005 (Reifen-Regel: ein Satz für Quali und Rennen) ist nur für die Wiederholbarkeit mitgerechnet und nicht ausgegeben.

## Nachtrag aus der Gegenprüfung (2026-12-04)

- Stichprobe Silverstone 2001 unabhängig nachgerechnet: +1,18 gegen +1,16 hier.
- Die Korrelation zwischen den Jahren stützt sich auf 9 bis 15 Strecken je Paar (Standardfehler etwa 0,27). "r nahe null" heißt deshalb: nicht belegt, nicht: sicher nicht vorhanden.
- Unstimmigkeit: Hier wird für 2004 die erste Session benutzt, die `quali_f1db.py` für 2004 verwirft; und die Nass-Erkennung (Pole 6 % langsamer) ist eine andere als dort (Median 3 %). Für die Schlussfolgerung spielt das keine Rolle.
