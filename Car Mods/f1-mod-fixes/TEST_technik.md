# Tests T1 bis T3 für die Technik-Tricks

**Nichts davon wurde im Spiel ausgeführt.** Das Script (`script/technik.lua`) und der Installer (`tools/technik_script.py`) sind nur statisch geprüft (Syntax, Selbsttest mit einem künstlichen Auto-Ordner). Ob CSP das Script bei KI-Autos ausführt, ob `ac.setExtraTorque` wirkt und ob `ac.setWingGain` Multiplikatoren erwartet, weiß man erst nach diesen Tests.

Alle Befehle im Ordner `Car Mods\f1-mod-fixes\tools`, `<AC>` ist `E:\SteamLibrary\steamapps\common\assettocorsa`. Ohne `--apply` zeigt der Installer nur, was er tun würde. Sicherung: `data.acd.bak` im Auto-Ordner, einmalig.

CSP-Log: `Documents\Assetto Corsa\logs\custom_shaders_patch.log` (Standardpfad, bei Bedarf im Content Manager unter Einstellungen > Fehlersuche nachsehen). Nach jedem Test das Spiel beenden, bevor man die Datei liest.

## T1: Läuft ein Auto-Script bei KI-Autos?

Testauto `cim_2008_bmw_sauber` (hat schon ein eigenes `script.lua`, das Technik-Script hängt sich mit Hook an).

1. Einbauen: `py -3.11 technik_script.py --ac "<AC>" --plan ../data/technik_test.json --stufe 1 --apply`
   (Stufe 1 = +250 PS, nur KI-Autos. Absichtlich übertrieben, damit man es sieht.)
2. Rennen mit 5 bis 8 Autos, alle `cim_2008_bmw_sauber`, du selbst auch im BMW, Strecke mit langer Geraden (Monza). Zwei bis drei Runden fahren, möglichst im Windschatten eines KI-Autos auf der Geraden.
3. Log lesen, Suche nach `[technik]`. Pro Auto eine Zeile, etwa eine Sekunde nach dem Start:
   `[technik] car 3 cim_2008_bmw_sauber KI=true quali=0 fduct=off test=250`
4. Topspeed vergleichen: Telemetrie (CM-Telemetrie oder die App "Realtime") oder nur die Anzeige: KI-Autos gegen dein eigenes Auto auf derselben Geraden.

| Ergebnis | Bedeutung für den Plan |
|---|---|
| Zeilen für KI-Autos (`KI=true`) stehen im Log, KI deutlich schneller auf der Geraden (250 PS sind etwa 30 % mehr) | Script läuft bei KI und `setExtraTorque` wirkt: Phase 3 (Quali-Modus) und 4 (F-Duct, Weg A) gehen per Script |
| Zeilen nur für dein Auto (`KI=false`), KI-Autos ohne Zeile | Auto-Script läuft nicht bei KI: Ausweichweg über die App (Basisleistung anheben, im Rennen per `physics.setCarRestrictor` zurücknehmen, Test T4) |
| Zeilen für KI da, aber kein Geschwindigkeitsunterschied | Script läuft, `setExtraTorque` wirkt bei KI nicht (oder es hat keine Wirkung auf den Motor): Meldung mit dem Log an Claude, dann Plan B wie oben |
| Gar keine `[technik]`-Zeile, auch nicht für dich | Script wird nicht geladen (VERSION nicht `extended`, Fehler im Script): im Log nach `script.lua` und `lua` suchen, Fehlermeldung mitschicken |

5. Gegenprobe (optional): `--stufe 2` baut +250 PS für alle ein, dein Auto muss dann auch deutlich schneller sein. Das zeigt, ob `setExtraTorque` überhaupt wirkt, unabhängig von der KI.
6. Aufräumen: `py -3.11 technik_script.py --ac "<AC>" --plan ../data/technik_test.json --entfernen --apply`. Das nimmt `technik.ini` und den Script-Block wieder heraus, das vorhandene Script des BMW bleibt unverändert. Wer mag, stellt mit `data.acd.bak` den Originalzustand her.

## T2: Hat die App Physik-Zugriff?

1. App `reliability` neu installieren: `py -3.11 "..\..\Gameplay Mods\mechanical-failures\tools\install_app.py" --ac "<AC>"`
2. In der Apps-Leiste aktivieren, ein Rennen auf **zwei verschiedenen Strecken** starten (die Freigabe steht in der `surfaces.ini` der Strecke).
3. Im Log nach `[reliability] physics.allowed() =` suchen. Pro Strecke steht `true` oder `false` (oder `nil`).

| Ergebnis | Bedeutung |
|---|---|
| `true` auf beiden | App darf Physik setzen: Ausweichweg zu T1, Phase 6 und 7 möglich |
| `false` auf beiden | App hat keinen Physik-Zugriff: Phase 6 und 7 entfallen, Ausweichweg zu T1 geht nicht |
| gemischt | Strecken-abhängig (`ALLOW_APPS` in der `surfaces.ini`), nur Strecken mit Freigabe sind brauchbar, Namen der Strecken notieren |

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

Danach TC wieder in den gewünschten Zustand bringen (2008 war TC verboten, also `aus`) oder `data.acd.bak` zurückkopieren.

## Ergebnisse

Die Antworten gehören ins README (Abschnitt Technik-Tricks): T1 (KI ja/nein, Wirkung ja/nein), T2 (zwei Strecken), T3 (Rundenzeiten mit/ohne TC).
