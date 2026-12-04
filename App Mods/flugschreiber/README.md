# Flugschreiber

Zeichnet jede Session auf, damit Tests ohne Mitschreiben auswertbar sind, und bringt die Daten mit einem Aufruf ins
Repo. Die App liest nur und greift nicht in die Physik ein.

## Ziel

Viele Tests fahren, ohne Log-Zeilen von Hand zu suchen. Alles, was für Teamstärke, Technik-Script, Ausfälle, Regen
und Reifen gebraucht wird, steht nach der Fahrt in Dateien, die unter `Testlogs/` im Repo landen und dort
ausgewertet werden.

## Installation

Aus `App Mods\flugschreiber\tools`:

```
py -3.11 install_app.py
```

Der Spielordner ist mit `E:\SteamLibrary\steamapps\common\assettocorsa` vorbelegt (`--ac` ändert das). Danach im
Spiel die App "Flugschreiber" in der Apps-Leiste einmal öffnen. Ab dann läuft sie bei jeder Fahrt mit, auch ohne
offenes Fenster. Ein vorhandener Ordner `apps\lua\regenlog` (Vorgänger) wird entfernt.

## Ablauf eines Tests

1. Fahren wie gewohnt. Optional im Fenster eine Notiz eintragen und "Markierung setzen" drücken.
2. Nach der Fahrt `Testlogs einsammeln.bat` doppelklicken, Namen des Tests eingeben. Das Skript kopiert alles Neue
   nach `Testlogs/<Datum_Uhrzeit>_<Name>/`, wertet aus, committet und pusht.
3. Mehrere Fahrten hintereinander gehen auch: Jede Session bekommt eine eigene Datei, eingesammelt wird alles, was
   noch nicht im Repo liegt.

Von Hand: `py -3.11 tools\sammeln.py --name "T1 Stufe 1" --notiz "..." [--push]`.

## Was aufgezeichnet wird

Dateien: `Dokumente\Assetto Corsa\logs\flugschreiber\<Datum-Zeit>_<Strecke>_s<Index>_<Typ>.jsonl`, eine Zeile je
Ereignis. Feld `e` nennt die Art, `t` die Sekunden seit App-Start, `i` den Index des Autos.

| `e` | Wann | Inhalt |
|---|---|---|
| `start` | Beginn jeder Session | Strecke, Session-Typ, Runden, CSP-Version, `physik` (Ergebnis von `physics.allowed()`), Wetter |
| `auto` | je Auto beim Start | Ordner, Skin, Fahrer, KI ja/nein, KI-Level, Aggression, Gewicht, Ballast, Restriktor, alle Mischungen (Index, Kurzname, Name), gewählte Mischung, Regenreifen-Kennzeichen |
| `runde` | jede beendete Runde jedes Autos | Zeit, gültig, Sektoren, Position, Mischung, Topspeed und wo, Boxenrunde, Abflüge, Kontakte, Sprit und Verbrauch, je Rad Verschleiß, virtuelle km, Temperaturen (Kern, innen, Mitte, außen), Druck, Bremsplatten, Graining, Blistering, Bremstemperatur, Wasserfilm; Motorleben, Wetter, Fahrweise `f` |
| `ereignis` | bei Änderung | `mischung`, `regenreifen`, `willbox`, `gasse_ein`/`gasse_aus`, `box_an`/`box_ab` (mit Standzeit), `neben` (alle vier Räder draußen), `kontakt`, `ausfall`, `motor`, `blockiert` (mit Achse), `durchdreher`, `quer` (mit Winkel), jeweils mit Stelle auf der Strecke, Tempo und Dauer |
| `wetter` | bei Änderung, sonst alle 15 s bei Nässe | Regen, Nässe, Wasser, Streckengrip, Luft, Strecke, Wind |
| `spur` | nur wenn eingeschaltet, alle 1 bis 10 s | Position auf der Strecke (mal 10000) und Tempo aller Autos |
| `marke` | Knopf im Fenster | Notiz des Fahrers |
| `ende` | Session-Wechsel, App-Ende | Stand je Auto |

Wetter-Felder `w`: Regenstärke, Nässe, Wasser, Streckengrip, Lufttemperatur, Streckentemperatur, Wind in km/h.

### Fahrweise aller Autos (Feld `f` je Runde)

Wird für jedes Auto in jedem Bild mitgezählt, auch für die KI, und kostet kaum Platz:

| Feld | Bedeutung |
|---|---|
| `vollgas`, `teilgas`, `rollen`, `bremse` | Anteil der Zeit auf der Strecke in % (Vollgas ab 98 % Pedal, Rollen = weder Gas noch Bremse) |
| `block_n`, `block_v`, `block_h` | Blockierer: Anzahl, Sekunden vorn, Sekunden hinten |
| `spin_n`, `spin_s` | durchdrehende Räder: Anzahl, Sekunden |
| `quer_n`, `quer_s` | Auto steht quer (Schwimmwinkel über 8 Grad bei über 60 km/h): Anzahl, Sekunden |
| `limit_v`, `limit_h`, `nd_v`, `nd_h` | Sekunden über dem Haftlimit vorn/hinten (normierter Schlupf über 1) und Höchstwert; vorn viel und hinten wenig heißt Untersteuern |
| `tc`, `abs`, `begrenzer`, `drs` | Sekunden mit Traktionskontrolle, ABS, Drehzahlbegrenzer, offenem DRS |
| `schalt`, `lenk`, `glat`, `gbrems`, `gbeschl`, `vmin` | Schaltvorgänge, größter Lenkradwinkel, größte Quer-, Brems- und Beschleunigungs-g, kleinstes Tempo |

Blockiert heißt: ein Rad dreht beim Bremsen langsamer als 80 % des Tempos. Durchdrehen: ein Rad dreht beim Gasgeben
schneller als 120 % des Tempos. Die Schwellen stehen oben in `flugschreiber.lua` und sind Startwerte (Schätzung),
die sich mit der ersten echten Rohtelemetrie eichen lassen.

### Rohtelemetrie gewählter Autos

Datei `<gleicher Name>_tel.csv`, eine Zeile je Auto und Abtastschritt: Zeit, Auto, Runde, Rundenzeit, Stelle auf der
Strecke, Tempo, Gas, Bremse, Lenkradwinkel, Gang, Drehzahl, Quer- und Längs-g, Gierrate, Schwimmwinkel, TC, ABS, DRS
und je Rad Schlupfverhältnis, normierter Schlupf, Schräglaufwinkel und Radgeschwindigkeit. Mit "Erweitert" (Vorgabe
an) zusätzlich je Rad Federweg, Radlast und Reifenkraft längs und quer, dazu Sprit, KERS-Ladung und Ladedruck.

Im Fenster wählbar: Stufe 0 aus, 1 Spieler, 2 Spieler und das Auto, auf dem die Kamera steht (Vorgabe), 3 alle
Autos; dazu 2 bis 30 Werte je Sekunde (Vorgabe 10). Um eine KI genau anzusehen, also mit der Kamera auf dieses Auto
wechseln. Größe: rund 9 MB je Stunde und Auto bei 10 Werten je Sekunde mit erweiterten Kanälen (ohne rund 5 MB),
gepackt grob ein Viertel bis ein Fünftel (Schätzung). Stufe 3 mit 20 Autos ergibt rund 180 MB je Stunde; `sammeln.py` lässt Telemetrie über 20 MB gepackt lokal liegen.

Zusätzlich `<gleicher Name>_csplog.txt`: die Zeilen anderer Scripts aus dem CSP-Log (`[technik]`, `[reliability]`,
Zeilen mit "error"). Das CSP-Log wird beim nächsten Spielstart überschrieben, deshalb sichert die App diese Zeilen
20 Sekunden nach dem Laden, alle 5 Minuten, bei jedem Session-Wechsel und beim Beenden.

Dateigröße: etwa 0,4 kB je Runde und Auto, ein Rennen mit 20 Autos und 60 Runden rund 0,5 MB. Mit Spur bei 2 s
kommen etwa 0,3 MB je Stunde dazu.

## Auswertung

`py -3.11 tools\auswerten.py <Ordner oder Dateien>` schreibt je Session:

- Tabelle je Auto: Runden, Bestzeit, Median der sauberen Runden, Topspeed, Mischungen, Stopps, Abflüge, Kontakte,
  Verschleiß und Verbrauch je Runde
- Teamvergleich: gemessener Abstand je Team gegen den Soll-Abstand aus `Car Mods/f1-mod-fixes/data/teams_*.json`
  (nur KI-Autos, auf eine 85-s-Runde umgerechnet)
- Fahrweise je Auto (Gasanteile, Blockierer, Durchdreher, Querstehen, Zeit über dem Haftlimit, TC, ABS) und die
  Stellen der Strecke, an denen sich Blockierer, Durchdreher und Abflüge häufen
- bei Nässe: Tempo der KI nach Wasserstand und Mischung
- Ereignisse zu Reifen, Box und Ausfällen, dazu die `[technik]`-Zeilen und Fehler aus dem CSP-Log

Saubere Runde: gültig, kein Boxenbesuch, höchstens 3 % über der eigenen Bestzeit.

Rohtelemetrie: `py -3.11 tools\telemetrie.py <datei_tel.csv.gz>` listet die Runden; mit `--a 0 --b 3` wird die beste
Runde von Auto 0 abschnittsweise mit der von Auto 3 verglichen (Tempo, Gas, Bremse, Lenkung, Blockieren,
Durchdrehen), `--a 3:5 --b 3:9` vergleicht zwei Runden desselben Autos, `--png bild.png` zeichnet die Kurven.

## Grenzen

- Die Rohtelemetrie ist so fein wie die Abtastrate (höchstens 30 Werte je Sekunde, begrenzt durch die Bildrate).
  Für Fahrweise und Vergleiche reicht das, für Fahrwerksschwingungen nicht.
- Nicht aufgezeichnet: Flügelkräfte und Abtrieb (für fremde Autos nicht lesbar), innere Werte der Auto-Scripts,
  Reifentemperaturen im Zehntelsekunden-Takt (stehen je Runde in der Rundenzeile), Eingaben am Lenkrad vor der
  Verarbeitung durch das Spiel.
- Die Werte der KI-Autos kommen aus dem Bild-Takt, nicht aus dem Physik-Takt. Sehr kurze Blockierer (unter etwa
  0,05 s) können fehlen.
- Die App sieht, was die CSP-Schnittstelle zeigt. Das Zusatzmoment des Technik-Scripts sieht sie nicht direkt,
  aber dessen Wirkung (Topspeed, Rundenzeit) und dessen eigene Log-Zeilen.
- `neben` zählt nur, wenn alle vier Räder außerhalb sind; Kontakte kommen aus `collidedWith` und können bei langem
  Anlehnen zusammenfallen.
- Drei Punkte sind erst im Spiel bestätigt, wenn die erste Datei ankommt: dass die App ohne offenes Fenster läuft,
  dass sie Dateien schreiben darf (sonst schreibt sie alles ins CSP-Log, das `sammeln.py` ebenfalls mitnimmt), und
  dass das CSP-Log lesbar ist, während das Spiel läuft.

## Status

Version 0.3, gebaut und mit nachgebauten Spielwerten getestet (LuaJIT, 12 Autos, Quali und Regenrennen, erzwungene
Blockierer, Durchdreher und Querstehen, beide Schreibwege der Rohtelemetrie), im Spiel nicht.
Erster Schritt: installieren, zwei Minuten fahren, einsammeln, prüfen, ob ein Ordner unter `Testlogs/` entsteht.
