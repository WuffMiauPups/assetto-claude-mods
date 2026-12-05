# Projektkontext für Claude

Sammlung eigener Assetto-Corsa-Mods. Sprache mit dem Nutzer: Deutsch. Oberste Ordner sind Mod-Kategorien, darunter die einzelnen Mods, jede mit README (Ziel, Installation, Status).

## Umgebung des Nutzers

- Assetto Corsa: `E:\SteamLibrary\steamapps\common\assettocorsa`
- CSP: 0.3.0-preview675 laut Log (Stand 2026-10-26, vorher preview140; Alternative 0.2.11 installiert). Lua-SDK lokal unter `extension\internal\lua-sdk`
- Lua-App RARE (`apps\lua\RARE`) ist aktiv: KI in der Quali auf 100 %, Sprit 3,5 Runden aus `fuel_cons.ini`, gestaffelte Out-Laps
- Content Manager wird für alles genutzt, die CM-Saisons und die AC-Karriere nicht (gelten als unbrauchbar)
- Fahrzeuge: `content\cars\`, zum Beispiel `vac_groupc_956` (Porsche 956), `cim_2008_bmw_sauber` (Testauto für Ausfall-Script)
- F1-Jahre vorhanden: 88, 90, 93 bis 04, 06 bis 14, 16 bis 21, 23 bis 26. Am liebsten 06 bis 14
- Bei Arbeit in einer lokalen Sitzung: Dateien aus dem Spielordner dürfen ins Repo kopiert werden, aber keine `.kn5`, `.acd`, Texturen (`.dds`, große `.png`). `preview.jpg` und `ui_skin.json` sind erwünscht

## Stand der Mods

| Mod | Stand | Nächster Schritt |
|---|---|---|
| `AI Mods/01-fast-lane-recorder` | Python-Paket, Lua-Aufnahme-App, Build-Skripte, Test mit synthetischer Strecke grün | Original `content\tracks\monza\ai\fast_lane.ai` parsen, App im Spiel testen, Runden aufnehmen, erste echte Linie bauen |
| `AI Mods/02`, `03`, `05`, `06` | nur README | nach 01 |
| `AI Mods/04-lua-behaviour` | Erstes Teilprojekt Renningenieur für Regen: Recherche mit Gegenprüfung in `research/` (`kritik_renningenieur.md` hat Vorrang), `Car Mods/f1-mod-fixes/tools/reifen_bestand.py` gebaut, gemessen wird mit dem Flugschreiber; im Spiel nichts getestet, keine Steuerung gebaut. RARE (Quelltext `ac-sim-improvement-mods/ac-rules-and-race-enhancements`, AGPL-3.0, kein Code davon ins Repo) wählt KI-Mischungen zufällig aus Trockenreifen und beachtet Regen nicht | Nutzer: Bestands-Skript und zwei Regenfahrten (README), danach Entscheidung laut Tabelle im README |
| `App Mods/flugschreiber` | App (Version 0.4) zeichnet jede Session auf (Runden, Topspeed, Reifen, Box, Wetter, Abflüge, Kontakte, Ausfälle aller Autos, Fahrweise je Runde wie Gasanteile, Blockierer, Durchdreher, Querstehen, TC/ABS, dazu `[technik]`/`[reliability]`-Zeilen aus dem CSP-Log), Rohtelemetrie mit 30 Hz und 104 Spalten (Lenkung, Pedale, Schlupf, Federweg, Radlast, Reifenkräfte, Reifentemperaturen, Bodenfreiheit, Beiwerte je Flügel über `ac.getCarPhysics(i).wings`) für Spieler und Kamera-Auto oder alle, liest nur. `tools/telemetrie.py` vergleicht Runden abschnittsweise und rechnet mit `--aero` Abtrieb aus Flügelbeiwerten und aus Radlasten. `Testlogs einsammeln.bat` bzw. `tools/sammeln.py` legt alles unter `Testlogs/<Datum>_<Name>/` ab und pusht, `tools/auswerten.py` vergleicht u. a. gemessene Team-Abstände mit `teams_*.json`. Mit nachgebauten Werten getestet, im Spiel nicht | Nutzer: installieren, kurze Probefahrt, einsammeln; danach alle offenen Tests darüber fahren |
| `Car Mods/porsche_956` | Fertig. Release-Auto `content\cars\porsche_956_groupc_bellof` ("Porsche 956 Group C Stefan Bellof", Rothmans Nr. 2), gebaut mit `py -3.11 install.py --release`. Aero-Map, Fahrwerk, Reifenmaße 1983, Motor 935/76 (Quali 710 PS), 895 kg; 10 Messungen in `tools/out/messungen/`, 310 km/h, 2450 kg Abtrieb | keiner; bei Bedarf Reifenverschleiß 1983 oder eigener Skin |
| `Car Mods/f2004_drs_kers` | Gebaut: `content\carserrari_f2004_drs_kers` ("Ferrari F2004 DRS KERS") mit `py -3.11 tools/build.py` aus ks_ferrari_f2004 und rss_formula_hybrid_2018. DRS als geteilter Heckflügel (Klappe 45 %, EFFECT 0) mit abgetrennter, animierter Klappe im kn5 (`tools/make_flap.py`), KERS 60 kW / 400 kJ, RSS-2018-Reifen mit Grip x1,20 (GRIP_SCALE, Slick gegen Rillen), Physik als data.acd (offener data-Ordner: AC lud drs.ini nicht). Nur eigene Dateien im Repo | im Spiel prüfen: Log `LOADING DRS`, Klappe öffnet, Drehrichtung; dann Topspeed mit/ohne DRS, KERS |
| `Car Mods/f1-mod-fixes` | Cimmerian 2007, 2008, 2010 bis 2013 und TRP 2009 im Spielordner angeglichen (Gewicht, KI, BASEY 2013, Sounds 2013, Physik-Transplantation, Kollider, TC). Skripte zum Wiederherstellen in `tools/`, Grids in `grids.md` | 2008, 2009 und 2012 (Teamstärke über Autokonzept wie 2010, 2009 in zwei Saisonstufen mit `tools/saison_stufen.py`, Stufe 2 nur auf Zuruf des Nutzers) im Spiel testen, danach dieselbe Methode für 2011, 2013 und 2014. Formula Hybrid 2017 (RSS): zehn Team-Autos `rss_formula_hybrid_2017_<team>` mit `tools/team_autos.py` gebaut (Hardlinks), laden im Spiel; Teamstärke mit `tools/team_staerke.py` gesetzt (Motor nach PS-Schätzung, Abtrieb nach echten Quali-Abständen), nach Barcelona-Test nachgestellt, zweiter Test steht aus. 2018 genauso gebaut (`data/teams_2018.json`, zusätzlich Luftwiderstand je Team), laden und Quali-Test stehen aus. ACFL 2023 (`acfl_f1_2023_*`) mit `data/teams_2023.json` eingestellt (Basis `data.acd.bak`, 798 kg, Mercedes-Turbo angeglichen), Quali-Test steht aus. Seit 2026-11-16 Teamstärke für 21 weitere Sätze (1988, 1993, 1994, 1996 bis 2004, 2006, 2007, 2011, 2013, 2014, 2026): `tools/plaene_bauen.py` baut `data/teams_<satz>.json` aus F1DB-Abständen und `research/motoren_*.json`, `team_staerke.py` (Modus `absolut`) schreibt Leistung, Abtrieb, Luftwiderstand; alles ungetestet, Tabelle im README. Dazu Team-Autos 2021 (`acfl_f1_2021_<team>`) und 2024 (`rss_formula_hybrid_2024_<team>`, ohne Team-Skins) sowie 2025 (acht Deploy/Senna-Autos mit Reifen, Motorkurve und Hauptflügeln des McLaren angeglichen; Alpine und Haas von SuzQ unverändert). `team_staerke.py --pruefen` vergleicht Plan und Spielordner. Neu dazu 1990 (Sim Dream), 1995 (sagastiiim, ohne Ferrari) und 2016 (ACFL), ebenfalls eingestellt; F3 und F4 von RSS als Team-Autos ohne Teamstärke (`data/teams_f3.json`, `teams_f4.json`). Brands aller F1-Mods mit `tools/brands_nach_jahr.py` auf `F1 <Jahr>`. ACFL 2006, Kakotsky 2014 und 64 weitere aussortierte Autos (MSF 2004, TRP 2006, TRP 2009 v1.0 und andere, Liste im README) liegen in `content\cars_entfernt_2026-11-16`. Formula Hybrid 2019 und 2020: je zehn Team-Autos gebaut und eingestellt (`tools/plaene_hybrid.py`, `data/teams_2019.json`, `teams_2020.json`), laden und Quali-Test stehen aus. Seit 2026-12-04 Technik-Tricks nach `PLAN_technik.md`: Auto-Script `script/technik.lua` mit Installer `tools/technik_script.py` (Quali-Modus 2018 bis 2020, F-Duct 2010), Saisonstufen aus Daten (`tools/stufen_bauen.py`, 1997, 2006, 2019), 2003 aus der Freitags-Session; gebaut, nichts installiert. Zuerst die Tests T1 bis T4 aus `TEST_technik.md` |
| `Gameplay Mods/mechanical-failures` | App `app/reliability` (physics-API, alle Autos, keine data.acd-Änderung) gebaut und installiert; Auto-Script-Weg im BMW bestätigt, BMW wieder original | App im Spiel testen (Log `physics.allowed()` zeigt, ob die Strecke Apps die Physik freigibt), Stärke und Abtriebsanteil abstimmen, Ausfälle mit Rate x20 prüfen |
| `Career Mods/career-system` | Excel-Importer für die 2017er Datei | zurückgestellt, bis die restlichen Excels vorliegen |

## Konventionen

- Python 3.11 oder neuer, numpy und matplotlib. Skripte werden aus dem Mod-Ordner heraus aufgerufen
- Jede Änderung an Spieldateien: Original vorher als `.bak` sichern, nie `data.acd` überschreiben
- Werte, die geschätzt sind, als Schätzung kennzeichnen; Quellen in `research/` der jeweiligen Mod
- Commits auf `main`, deutsche Commit-Nachrichten
- Keine Lizenz-Dateien von Kunos oder fremden Mods einchecken (siehe `.gitignore`)
- Testdaten des Nutzers liegen unter `Testlogs/` (je Test ein Ordner mit `auswertung.md`, `notiz.md`, `zustand.md`). Zu Beginn einer Sitzung `git fetch` und neue Ordner dort lesen, bevor über ungetestete Dinge spekuliert wird

## Geklärt gegen das lokale lua-sdk (ac_car_cphys)

- Laufende CSP-Version laut Log: 0.3.0-preview675 (Build 4210, Stand 2026-10-26). Die Abgleiche unten stammen von preview140 (Build 3676). Vor API-Fragen das Log prüfen
- `data.acd` ist mit dem Ordnernamen in Kleinbuchstaben verschlüsselt (`Tools/acd` berücksichtigt das)
- AC lädt `data.acd`; ein entpackter `data`-Ordner daneben wird ignoriert. Auto-Scripts brauchen deshalb den ACD-Packer aus `Tools/acd`, die App `app/reliability` braucht gar keine Auto-Änderung
- `ac.accessCarPhysics()`: `wheels[i].inflation` (nur lesen, setzen mit `ac.setTyreInflation`), `waterTemperature`, `engineLifeLeft` (nur lesen, setzen mit `ac.setEngineLifeLeft`), kein Getriebeschaden-Feld, keine Bodenfreiheit (die liegt in `ac.getCar(i).rideHeight`)
- Flügel-Gain: `ac.setWingGain(wingIndex, cdGain, clGain)`
- Aero lesen aus Apps (SDK preview649, im Spiel nicht gemessen): `ac.getCarPhysics(i)` liefert `wings[k].cl`, `.cd` (Fläche eingerechnet, `cl` negativ = Abtrieb), `.aoa`, `.groundHeight` und `airDensity`; `ac.getCar(i)` hat `aeroLiftFront`, `aeroLiftRear`, `aeroDrag`, `rideHeight[0..1]`. Nicht in Wiederholungen, nicht für fremde Autos online
- Andere Autos aus dem Physik-Script: `ac.getCar(i)` erlaubt, Daten aus dem Grafik-Thread, mit Tiefpass nutzbar
- `ac.INIConfig.carData(car.index, 'failures.ini')` funktioniert, Abschnitte über `.sections[name]`, Skin über `car:skin()`
- Nicht vorhanden: `SteerRatio` als Physikwert, schreibbarer Getriebeschaden
- Physik-Zugriff von Apps (Stand 2026-12-04, nicht im Spiel gemessen): CSP-Änderungsprotokoll 0.2.8 nennt die Physik-API in Offline-Sessions mit KI erreichbar; RARE legt sonst eine Streckenkopie `<layout>_rare` mit `ALLOW_APPS=1` an. `ac.onSessionStart` feuert nicht für die erste Session. Apps können Wetter und Streckengrip nicht setzen
