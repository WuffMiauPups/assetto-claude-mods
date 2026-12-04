# 04 Lua-Verhaltensschicht

Ein Lua-Script pro KI-Auto, das über die CSP-API eine Verhaltensebene über die Kunos-KI legt.

## Ziel

Zustandsmaschine mit den Zuständen Folgen, Druck aufbauen, Antäuschen, Angriff, Rückzug. Eingaben: Abstand und Delta-Speed zum Vordermann, Spurposition, Kurventyp voraus, eigene Reifen- und Spritlage. Ausgaben: Überlagerung von Lenkung, Gas und Bremse sowie Zielspur.

Geplante Verhalten:

- Fake-Move: kurz nach innen ziehen, Reaktion abwarten, bei Blockade außen durchgehen oder Angriff auf die nächste Bremszone verschieben
- Verteidigen der Innenlinie bei Angriff von hinten
- Menschliche Streuung bei Bremspunkten, Verbremser unter Druck
- Persönlichkeiten pro Fahrer: Geduld, Risiko, Konsistenz
- Blue-Flag-Verhalten und Boxenstopp-Entscheidung

## Grenzen

Die Kunos-Pfadfindung bleibt die Basis. Wie weit die CSP-API Eingriffe in Lenkung und Pedale der KI stabil erlaubt, hängt von der CSP-Version ab und wird mit einem Minimaltest zuerst geprüft.

## Struktur

```
04-lua-behaviour/
  minimal-test/regenlog/   Mess-App: schreibt mit, was die KI bei Regen von selbst tut (liest nur)
  tools/install_app.py     kopiert die Mess-App nach apps/lua/regenlog
  research/                Recherche zum Regen-Renningenieur, mit Gegenprüfung
  behaviour/               (geplant) Zustandsmaschine, Persönlichkeiten, Telemetrie
  personalities/           (geplant) Fahrerprofile als Konfigurationsdateien
```

## Erstes Teilprojekt: Renningenieur für Regen (Stand 2026-12-04)

Ziel: KI-Autos wechseln bei Regen sinnvoll zwischen Slicks, Intermediates und Regenreifen. Gebaut ist bisher nur das
Messwerkzeug, keine Steuerung. Grund: Die Recherche zeigt, dass drei Stellen die Reifenwahl schon beeinflussen, und
niemand weiß, was davon beim Nutzer wirkt.

Recherche in `research/` (vier Berichte, `kritik_renningenieur.md` hat bei Widerspruch Vorrang):

| Datei | Inhalt |
|---|---|
| `api_renningenieur.md` | CSP-Lua-API für KI, Box, Reifen; Signaturen aus dem lokalen SDK |
| `vorhandene_loesungen.md` | RARE (Quelltext gelesen), CSP-eigene KI-Regenlogik, Sol/Pure |
| `regenphysik_csp.md` | Nassgrip in CSP, Reifentypen, ini-Skizze für Inter und Regen |
| `regenreifen_echte_daten.md` | Wechselpunkte, Tempo-Unterschiede, Reifentypen je Ära, Regeln |
| `kritik_renningenieur.md` | Gegenprüfung aller vier Berichte an den Quellen |

Was nach der Gegenprüfung steht:

- Die API reicht aus: `physics.setAIPitStopRequest`, `setAITyres`, `setAIRainTyres`, `setAICaution`, Lesefelder
  `isAIUsingRainTyres`, `isAIGoingToPits`, `compoundIndex`, Regenwerte in `ac.getSim()`. Es gibt keinen Stopp-Zähler,
  kein Boxenstopp-Ereignis und keine Funktion für Streckengrip oder Wetter.
- Physik-Zugriff offline: Laut CSP-Änderungsprotokoll 0.2.8 ist die Physik-API in Offline-Sessions mit KI erreichbar
  (ohne Sondermodi). RARE prüft zusätzlich `physics.allowed()` und legt bei `false` eine Streckenkopie `<layout>_rare`
  mit `ALLOW_APPS=1` an und startet neu. Beides zusammen macht den Zugriff beim Nutzer sehr wahrscheinlich; gemessen
  ist es nicht.
- RARE wählt Start- und Stoppmischung der KI zufällig aus den Trockenmischungen und beachtet Regen nicht. Die Regler
  `INTERS_WET_LEVEL` und `WETS_WET_LEVEL` sind im Quelltext nirgends ausgewertet. Eine zweite App mit denselben
  Aufrufen überschreibt RARE oder wird überschrieben; `FORCE_PIT_TYRES=0` schaltet nur einen Teil davon ab.
- CSP hat laut Änderungsprotokoll eine eigene KI-Regenlogik (Regenreifen, sicherere Linie, früheres Bremsen). Schwellen
  sind nicht dokumentiert.
- Der Cimmerian BMW Sauber 2008 hat Intermediate (Index 4) und Regenreifen (Index 5) und erweiterte Physik. Ob das
  für die anderen Mods gilt, zeigt `Car Mods/f1-mod-fixes/tools/reifen_bestand.py`.
- Nicht belastbar: ob die Regenphysik erweiterte Physik im Auto voraussetzt (die Quelle widerspricht sich), die Formel
  für den Nassgrip (nur aus einem Dekompilat eines anderen CSP-Builds), alle Zahlen der ini-Skizze.
- Echte Daten: belegt ist nur die Pirelli-Zielmarke für den Wechsel Intermediate zu Regenreifen (etwa 115 bis 116 %
  der Trockenzeit, Isola 2023). Für Slick zu Intermediate gibt es keinen Herstellerwert; die Schätzung 106 bis 110 %
  im Bericht passt nicht zu dessen eigener Quelle (dort 113 %). Die Startwerte am Ende des Berichts mischen Ären und
  sind nur als Zielbereich zu lesen.

## Messung im Spiel (zuerst)

1. Bestand lesen (ändert nichts):
   `py -3.11 "Car Mods\f1-mod-fixes\tools\reifen_bestand.py" --ac <AC>` aus dem Ordner `Car Mods\f1-mod-fixes\tools`.
   Ergebnis: `research/bestand_nutzer.md` (Mischungen je Auto, erweiterte Physik, RARE-Einstellungen, CSP-Regen).
2. Mess-App installieren: `py -3.11 tools\install_app.py --ac <AC>` aus diesem Ordner, im Spiel "Regenlog" in der
   Apps-Leiste einmal öffnen.
3. Fahrt A, mit RARE wie gewohnt: Rennen im Regen, Cimmerian 2008 oder 2010, etwa 10 KI-Autos, 8 Runden.
4. Fahrt B, RARE abgeschaltet, sonst gleich. Wenn das Wetter-System es kann: trocken starten, Regen kommt nach
   2 bis 3 Runden.
5. Nach jeder Fahrt die Zeilen sichern (das Log wird beim nächsten Start überschrieben):
   `findstr /C:"[regenlog]" "%USERPROFILE%\Documents\Assetto Corsa\logs\custom_shaders_patch.log" > regenlog_A.txt`

Was die Zeilen zeigen: `SESSION` (Physik-Zugriff je Session), `AUTO` (Mischungen, wie CSP sie sieht; eine Mischung,
die in `bestand_nutzer.md` fehlt, hat CSP erzeugt), `WETTER` (Verlauf der Regenwerte), `MISCHUNG`, `REGENREIFEN`,
`WILLBOX`, `BOX`, `GASSE` (was die KI tut), `RUNDE` (Rundenzeit mit Mischung und Nässe).

## Entscheidung danach

| Befund | Folge |
|---|---|
| KI zieht ohne RARE von selbst Regenreifen auf und wechselt zurück | keine eigene App; höchstens RARE-Einstellung oder kleiner Zusatz |
| KI wechselt nur mit RARE falsch (zufällige Trockenmischung) | Regen-Teil als eigene App, die RARE im Regen überstimmt, oder Änderung in RARE (AGPL-3.0, dann nicht in dieses Repo kopieren) |
| KI wechselt nie | eigene App mit Hysterese, gestaffelten Stopps und Rückwechsel; Schwellen aus den gemessenen `WETTER`- und `RUNDE`-Zeilen |
| Autos ohne Regenreifen | Mischungen ergänzen (Vorlage in `regenphysik_csp.md`, Werte im Spiel abstimmen) |

## Status

Mess-App und Bestands-Skript gebaut, mit nachgebauten Werten getestet, im Spiel nicht. Keine Steuerung gebaut.
