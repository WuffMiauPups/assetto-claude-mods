# Tests T1 bis T4 für die Technik-Tricks

## Mit dem Flugschreiber (seit 2026-12-04)

Die App `App Mods/flugschreiber` schreibt Topspeed und Rundenzeit jedes Autos je Runde mit und sichert die
`[technik]`- und `[reliability]`-Zeilen aus dem CSP-Log. Nach jedem Test `App Mods\flugschreiber\Testlogs einsammeln.bat`
ausführen und den Test benennen (z. B. "T1 Stufe 1"); Log-Zeilen müssen dann nicht mehr von Hand herausgesucht
werden. Die Anweisungen unten gelten weiter, das Abschreiben der Ergebnisse entfällt.

**Nichts davon wurde im Spiel ausgeführt.** Das Script (`script/technik.lua`) und der Installer (`tools/technik_script.py`) sind nur statisch geprüft (Syntax, Selbsttest mit einem künstlichen Auto-Ordner). Ob CSP das Script bei KI-Autos ausführt, ob `ac.setExtraTorque` wirkt und ob `ac.setWingGain` Multiplikatoren erwartet, weiß man erst nach diesen Tests.

Alle Befehle im Ordner `Car Mods\f1-mod-fixes\tools`, `<AC>` ist `E:\SteamLibrary\steamapps\common\assettocorsa`. Ohne `--apply` zeigt der Installer nur, was er tun würde. Sicherung: `data.acd.bak` im Auto-Ordner, einmalig.

**Reihenfolge mit mechanical-failures:** `technik_script.py` und `--tc` ändern nur die `data.acd`. Liegt daneben ein älterer entpackter `data`-Ordner und läuft danach `mechanical-failures\tools\install.py --pack`, wird die `data.acd` aus dem Ordner neu gepackt und `technik.ini`, Script-Block und TC-Änderung sind ohne Meldung weg. Also erst mechanical-failures, dann Technik-Script, und nach jedem `--pack` das Technik-Script neu einbauen.

CSP-Log: `Documents\Assetto Corsa\logs\custom_shaders_patch.log` (Standardpfad, bei Bedarf im Content Manager unter Einstellungen > Fehlersuche nachsehen). Nach jedem Test das Spiel beenden, bevor man die Datei liest.

## T1: Läuft ein Auto-Script bei KI-Autos?

Testauto `cim_2008_bmw_sauber` (hat schon ein eigenes `script.lua`, das Technik-Script hängt sich mit Hook an).

1. Einbauen: `py -3.11 technik_script.py --ac "<AC>" --plan ../data/technik_test.json --stufe 1 --apply`
   (Stufe 1 = +250 PS, nur KI-Autos. Absichtlich übertrieben, damit man es sieht.)
2. Rennen mit 5 bis 8 Autos, alle `cim_2008_bmw_sauber`, du selbst auch im BMW, Strecke mit langer Geraden (Monza). Zwei bis drei Runden fahren, möglichst im Windschatten eines KI-Autos auf der Geraden.
3. Log lesen, Suche nach `[technik]`. Pro Auto eine Zeile, etwa eine Sekunde nach dem Start:
   `[technik] car 3 cim_2008_bmw_sauber KI=true quali=0 fduct=off test=250`
   Danach alle zwei Sekunden eine Diagnosezeile je Auto (höchstens 40), mit Tempo, Drehzahl, Gas und dem gesetzten Zusatzmoment. Steht dort bei KI-Autos `gas 0.00` oder `Zusatzmoment 0.0`, obwohl sie Vollgas fahren, liest das Script das Gaspedal der KI nicht.
4. Topspeed vergleichen: Telemetrie (CM-Telemetrie oder die App "Realtime") oder nur die Anzeige: KI-Autos gegen dein eigenes Auto auf derselben Geraden.

| Ergebnis | Bedeutung für den Plan |
|---|---|
| Zeilen für KI-Autos (`KI=true`) stehen im Log, KI beschleunigt sichtbar stärker und ist auf der Geraden schneller (250 PS sind etwa 30 % mehr Leistung, beim Topspeed grob 8 bis 10 %) | Script läuft bei KI und `setExtraTorque` wirkt: Phase 3 (Quali-Modus) und 4 (F-Duct, Weg A) gehen per Script |
| Zeilen nur für dein Auto (`KI=false`), KI-Autos ohne Zeile | Auto-Script läuft nicht bei KI: Ausweichweg über die App (Basisleistung anheben, im Rennen per `physics.setCarRestrictor` zurücknehmen; dafür wäre ein weiterer Test der Restriktor-Skala nötig) |
| Zeilen für KI da, aber kein Geschwindigkeitsunterschied | Script läuft, `setExtraTorque` wirkt bei KI nicht (oder es hat keine Wirkung auf den Motor): Meldung mit dem Log an Claude, dann Plan B wie oben |
| Gar keine `[technik]`-Zeile, auch nicht für dich | Script wird nicht geladen (VERSION nicht `extended`, Fehler im Script): im Log nach `script.lua` und `lua` suchen, Fehlermeldung mitschicken |

5. Gegenprobe (optional): `--stufe 2` baut +250 PS für alle ein, dein Auto muss dann auch deutlich schneller sein. Das zeigt, ob `setExtraTorque` überhaupt wirkt, unabhängig von der KI.
6. Aufräumen: `py -3.11 technik_script.py --ac "<AC>" --plan ../data/technik_test.json --entfernen --apply`. Das nimmt `technik.ini` und den Script-Block wieder heraus, das vorhandene Script des BMW bleibt unverändert. Wer mag, stellt mit `data.acd.bak` den Originalzustand her.

## T2: Hat die App Physik-Zugriff?

1. App `reliability` neu installieren: `py -3.11 "..\..\..\Gameplay Mods\mechanical-failures\tools\install_app.py" --ac "<AC>"`
2. In der Apps-Leiste aktivieren, ein Rennen auf **zwei verschiedenen Strecken** starten (die Freigabe steht in der `surfaces.ini` der Strecke).
3. Im Log nach `[reliability] physics.allowed() =` suchen. Pro Strecke steht `true` oder `false` (oder `nil`).

| Ergebnis | Bedeutung |
|---|---|
| `true` auf beiden | App darf Physik setzen: Ausweichweg zu T1, Phase 6 und 7 möglich |
| `false` auf beiden | App hat keinen Physik-Zugriff: Phase 6 und 7 entfallen, Ausweichweg zu T1 geht nicht |
| gemischt | Strecken-abhängig (`ALLOW_APPS` in der `surfaces.ini`), nur Strecken mit Freigabe sind brauchbar, Namen der Strecken notieren |

Erwartung nach der Recherche vom 2026-12-04: `true`. Laut CSP-Änderungsprotokoll 0.2.8 ist die Physik-API in Offline-Sessions mit KI erreichbar, und RARE startet bei `false` mit einer Streckenkopie `<layout>_rare` neu, die die Freigabe enthält. Ordner `content\tracks\*_rare` im Spielordner zeigen, ob RARE das getan hat. Der Flugschreiber schreibt denselben Wert je Session mit (Feld `physik` in der Startzeile).

## T3: Nutzt die KI Traktionskontrolle?

Vorher T1 aufräumen (`--entfernen`), sonst fahren die KI-Autos mit Zusatzleistung.

1. TC aus: `py -3.11 technik_script.py --ac "<AC>" --tc aus --auto cim_2008_bmw_sauber --apply` (setzt `[TRACTION_CONTROL] PRESENT=0` und `ACTIVE=0` in `electronics.ini`; zeigt vorher den alten Wert).
2. Rennen nur mit KI-Autos desselben Modells (du als Beobachter oder in der Box), 5 gezeitete Runden je Auto, Rundenzeiten und Abflüge (Ausritte, Dreher) notieren. Streckenwahl: eine mit vielen langsamen Kurven.
3. TC an: `... --tc an --auto cim_2008_bmw_sauber --apply`, derselbe Test.
4. Vergleich: Mittelwert der Rundenzeiten, Zahl der Abflüge.

| Ergebnis | Bedeutung |
|---|---|
| mit TC deutlich schneller oder weniger Abflüge (mehr als das Rauschen von etwa 0,3 s) | KI nutzt TC: Phase 5 (TC je Jahr in `electronics.ini`) lohnt sich |
| kein Unterschied | KI nutzt TC nicht: Phase 5 wirkt nur auf das Spielerauto, nur noch aus Prinzip nötig |

Danach TC auf den Wert zurückstellen, den der Installer beim ersten Schalten als alten Wert angezeigt hat, oder `data.acd.bak` zurückkopieren.

## T4: Wie rechnet `ac.setWingGain`?

Nötig vor jedem F-Duct-Einbau. Das SDK sagt nur "überschreibt CD_GAIN und CL_GAIN aus aero.ini". Offen ist, ob die Werte Multiplikatoren sind (1 = unverändert, so nimmt es das Script an) oder absolute Werte. Im zweiten Fall würde der F-Duct den Heckflügel nach dem ersten Öffnen dauerhaft verstellen.

1. Einbauen: `py -3.11 technik_script.py --ac "<AC>" --plan ../data/technik_test.json --stufe 4 --apply`. Der Trockenlauf (ohne `--apply`) zeigt, welche Flügel als Heckflügel erkannt wurden; das notieren.
2. Allein auf die Strecke (Monza), eine Runde: erst eine Weile unter 150 km/h rollen, dann die Gerade mit Vollgas, dann wieder langsam.
3. Im Log die Diagnosezeilen lesen: `... F-Duct 0.00 Fluegel cd … cl …`.

| Ergebnis | Bedeutung |
|---|---|
| `cd` und `cl` halbieren sich bei `F-Duct 1.00` und stehen danach bei `F-Duct 0.00` wieder auf dem Anfangswert (bei ähnlichem Tempo) | Multiplikatoren: Script passt, F-Duct kann gebaut werden |
| nach dem Schließen andere Werte als vor dem ersten Öffnen | absolute Werte: im Plan `GAIN_ABSOLUT` setzen (Claude ändert das), betrifft auch `dirty_air.lua` in mechanical-failures |
| `cd`/`cl` ändern sich gar nicht | falscher Flügelindex oder `setWingGain` wirkt nicht: erkannte Flügel und Log an Claude |
| `cd -1.0000` | `car.wings` nicht lesbar: dann Topspeed mit Stufe 4 gegen Stufe 3 vergleichen |

Die Beiwerte hängen leicht vom Anstellwinkel ab; verglichen wird deshalb bei ähnlichem Tempo. Aufräumen wie bei T1.

## Ergebnisse

Die Antworten gehören ins README (Abschnitt Technik-Tricks): T1 (KI ja/nein, Wirkung ja/nein), T2 (zwei Strecken), T3 (Rundenzeiten mit/ohne TC), T4 (Multiplikator oder absolut).
