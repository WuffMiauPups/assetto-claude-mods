# Faktencheck der Technik-Kataloge (2026-12-04)

Ein zweiter Agent hat rund 15 Kernzahlen aus `technik_tricks_*.md` gegen die zitierten Quellen geprüft. Diese Datei hat Vorrang vor den Katalogen. autosport.com und motorsport.com waren nicht lesbar; was nur von dort stammt, ist ungeprüft.

## Korrekturen

| Katalog | Stelle | Richtig ist |
|---|---|---|
| 2014–2020 | Mercedes Q3-Modus "bis 0,35 s" bei 2018 | Die Zahl gilt laut The Race (Hughes, 9.4.2021) für den W08 von 2017. Für 2018 und 2019 gibt es keine Zahl. |
| 2014–2020 | Ferrari 2019 "+20 PS Quali, +10 PS Rennen" | Bestätigt (Motor Sport), aber als Abstand netto zu Mercedes, nicht absolut. |
| 2014–2020 | Ferrari 2020 "−65 PS" | Bestätigt, zwei Lesarten: Ferrari verlor etwa 65 PS; oder +25 vor Mercedes wurde zu −40, weil Mercedes 25 PS gewann. Nicht beide addieren. |
| 2014–2020 | Mercedes "28 PS vor Honda/Renault" 2020 | Nicht prüfbar (nur Suchausschnitt). |
| 2009–2013 | Mercedes "Quali-Plus 80 PS" bei 2013 | Falsch datiert; der Artikel betrifft 2015 (Hybrid), nicht den V8. |
| 2009–2013 | Blasdiffusor "0,5 s laut Marko" 2011 | Falsch zitiert: Die genannte Seite enthält weder Marko noch 0,5 s. Die 0,4 s von 2010 gelten zusammen mit dem F-Duct. |
| 2009–2013 | "Kevlar-Reifen ab Kanada" 2013 | Kanada: Rückkehr zum Gürtelaufbau 2011/12 (hinten). Kevlar ab Deutschland-GP. Neue Spezifikation ab Ungarn. |
| 2009–2013 | KERS Brawn "6,6 s" | Das ist die Abgabedauer pro Runde, kein Zeitgewinn. KERS-Gewinn laut RaceFans etwa 0,2 s. |
| 2001–2008 | Mass Damper bei Honda und Red Bull | Unbelegt. Belegt sind nur Renault und Ferrari. Ob Renault ihn in Ungarn 2006 fuhr, ist zwischen RaceFans und The Race strittig. |
| 2021–2026 | Mercedes-Verdichtung "13 PS, 0,3–0,4 s" | Hypothetischer Wert für 16:1 auf 18:1 aus einem Artikel vom 23.12.2025; Hughes: "10–15 PS, etwa 0,3 s, wenn erreicht". Das Datum 1.6.2026 war nicht prüfbar. |
| 2021–2026 | Hamilton "30–40 PS Rückstand" 2026 | Nur Suchausschnitt; The Race nennt 20 PS als Gerücht. |
| 2021–2026 | Mini-DRS "0,1 s" | Bestätigt nur für Baku im Rennen, sonst Hundertstel. Andersons 0,65 km/h entspricht unter 0,02 s; die Werte widersprechen sich. |
| 2010 | F-Duct | "bis zu" 0,4 s auf langen Geraden (Malaysia, China); 5–6 km/h laut RaceFans, 6 mph laut Wikipedia. |

## Bestätigt

FW15C (780 PS, Knopf +300/min, +12 % Abtrieb zu Widerstand), Brake-Steer 0,3 s (Newey; Kanada 1997 bis vor Brasilien 1998), BAR Seamless 0,4 s (Honda-Angabe), Mass Damper 0,3 s (Renault-Angabe, Verbot ab Türkei 2006), Party-Mode-Verbot ab Monza 2020 (Mercedes etwa 0,2 s), 0,3 s je 10 kg Sprit (streckenabhängig), Ferrari 2015 +80 PS, Honda 2018 12 PS hinter Renault.

## Fehlt in den Katalogen

Verbot unterschiedlicher Quali- und Renn-Kennfelder ab Silverstone 2011, Ferrari 2017 (angeblasene Achse, Bodenkanäle), Honda-Ausbaustufen 2018/2019, Token-System 2014–2016, Mercedes +50 PS 2015, Williams-Doppelheckflügel, Toyota 2005, Doppeldiffusor-Zahl (0,3–0,5 s steht nur im README, nicht im Katalog).

## Folgen für die Mod

- Die Teamstärke stammt aus dem Saison-Median von Q1/Q2. Was dort die ganze Saison galt, ist enthalten. Dazu darf nur die Differenz Q3 minus Q1/Q2 (Quali-Modus) und, ab einem Verbot, ein Abzug.
- Ferraris +20/+10 PS 2019 nicht zusätzlich zu einem Mercedes-Quali-Bonus rechnen (ist schon netto).
- Keine Stufe ohne Zahl: FRIC 2014, Off-Throttle 2011 (Verbot nur teilweise, mit Rücknahmen) und Pirelli 2013 (drei Schritte) nicht als glatte Stufen bauen.
