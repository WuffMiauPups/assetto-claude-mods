# Vorhandene Lösungen für KI bei Regen, Boxenstopp und Reifenwahl (Stand 2026-12-04)

Zweck: Vor dem Bau einer eigenen App "Renningenieur" klären, was RARE, CSP und die Wetter-Mods schon können und wo Konflikte entstehen.

Kürzel der Quellen (alle lokal im Scratchpad `/tmp/claude-0/s/887984619433/scratchpad/`, fremde Daten, nichts davon ausgeführt):

- **RARE-main**: `agentRare/rare/` = GitHub `ac-sim-improvement-mods/ac-rules-and-race-enhancements`, Branch `main`, Commit 68cfc1c, 2023-04-29, Version 1.1.6.6.preview0
- **RARE-dev**: `agentRare/rare_develop/` = derselbe Repo, Branch `develop`, Commit 8131cd1, 2024-12-17, Version 1.2.0.0-preview837 (die neueste auffindbare Fassung)
- **CSPL**: `agentRare/cspl/src/content/docs/` = GitHub `C1XTZ/csp-logs`, Änderungsprotokolle aller CSP-Versionen (inoffizielle Abschrift)
- **SDK**: `/home/user/assetto-claude-mods/Tools/csp-reference/lua-sdk/` (Kopie von CSP 0.3.0-preview649, laut `Tools/csp-reference/VERSION.txt:1`)
- **CFG**: `gh/acc-extension-config/config/`, **WIKI**: `wiki/acc-extension-config.wiki/` (CSP-Konfiguration und CSP-Wiki)

Wie RARE gefunden wurde: GitHub-Codesuche über `api.github.com/search/code?q=setAIPitStopRequest` (Treffer `RARE/src/controllers/race_control.lua`), danach `git clone --depth 1`. Welche der beiden Fassungen beim Nutzer läuft, ist unbekannt (siehe Fragen).

## Kurzfassung

1. RARE regelt Reifenwahl und Boxenstopps der KI, aber **nicht regenbewusst**: Start- und Stopp-Mischung werden zufällig aus den Trockenmischungen (Index 1 bis 3) gewählt, Regen kommt nur bei der DRS-Sperre vor (RARE-main `ai.lua:43-58`, `driver.lua:245-258`, `race_control.lua:58-65`).
2. Die Regler `INTERS_WET_LEVEL` und `WETS_WET_LEVEL` existieren in RARE-dev als Einstellung (Standard 2 und 4), werden im Code aber nirgends ausgewertet (RARE-dev `settings.lua:45-46`, nur `settings_window.lua:777,791` sonst).
3. CSP selbst hat eine eingebaute KI-Regenlogik: Reifenwechsel auf Regenreifen, kein Stopp bei Regenbeginn ohne Bedarf, sicherere Linie, Bremsen nach Regenintensität (CSPL `0-1-80p218.md:24-25`, `0-2-1p2.md:64`, `0-2-2p1.md:68,94`, `0-2-4p1.md:80`). Schlüssel dafür in `new_behaviour.ini` gibt es nur zwei: `[RAIN] AVOID_SIDES`, `AVOID_PUDDLES`.
4. Die API bietet alles für einen Eingriff: `physics.setAIRainTyres`, `setAITyres`, `setAIPitStopRequest`, Lesefelder `isAIUsingRainTyres`, `isAIGoingToPits`, `sim.rainIntensity/rainWetness/rainWater` (SDK `ac_apps/lib.lua:15238, 15222, 15212, 5040-5041, 5369-5371`).
5. Direkter Konflikt mit RARE: RARE setzt bei jedem eigenen Verschleiß-Stopp eine zufällige Trockenmischung (`setAITyres`) und beim Start ebenfalls, auch bei Nässe. Eine zweite App würde dagegen kämpfen.
6. Ob die F1-Mods des Nutzers überhaupt Regenreifen mitbringen, steht nirgends im Repo. Ohne Regenmischung erzeugt CSP virtuelle Regenreifen (WIKI `Cars-–-Tyre-Types.md:10`), aber RARE kennt deren Index nicht.
7. Sol und Pure: keine Quelle erreichbar, nur das Wenige aus CSP-Konfiguration und SDK ist belegt.
8. Empfehlung: erst messen (Fragen unten), dann entscheiden zwischen kleinem Zusatz in RARE (Lua offen, aber AGPL-3.0) und eigener App, die RARE nur für Regenrennen "überstimmt".

## 1. RARE

### 1.1 Funktionsumfang (belegt)

Autor Schmawlik, "Rules and Race Enhancements" (RARE-main `README.md:1-3`, `RARE/manifest.ini:2-5`). Funktionen laut Quelltext:

| Bereich | Was | Beleg |
|---|---|---|
| DRS-Regeln | Aktivierung ab Runde X, Abstand zum Vordermann, **DRS aus bei nasser Strecke** (`DRS_WET_DISABLE`), Meldung "DRS DISABLED - WET TRACK" | RARE-main `race_control.lua:47-65,146-153`; `default_settings.ini` |
| VSC | Virtuelles Safety Car | `controllers/vsc.lua` (nicht gelesen) |
| Reifen Spieler | Mischungswahl einschränken (`RESTRICT_COMPOUNDS` bzw. `LIMIT_TYRE_COMPOUNDS`), Mischungsfarbe (Textur C2/C3/C4/Inter/Wet) an das Reifenmodell anpassen, in RARE-dev Mindest-Reifendruck, EOS-Sturz, Reifenwärmer | RARE-main `compounds.lua:49-96`; RARE-dev `pirelli_limits.lua` |
| Sprit | KI und Spieler: Rennen (Runden + 2) mal Verbrauch je Runde, Quali 3,5 Runden. Verbrauch je Runde = Streckenlänge / (KM_PER_LITER aus `fuel_cons.ini` minus 10 %) | RARE-main `driver.lua:223-241`; RARE-dev `driver.lua` (`setFuelTankRace`, `setFuelTankQuali`) |
| KI Quali | Out-Lap mit Tempolimit 250 km/h (bzw. 150, wenn Vordermann unter 5 s), Fliegende Runde mit Tempo frei und `setAILevel(1)`, In-Lap 200 km/h; fliegende Runde weicht dem Vordermann von der Ideallinie aus | RARE-main `ai.lua:188-245`; RARE-dev `ai.lua:353-410` |
| KI-Stärke | `physics.setAILevel(index, 1)` für jede KI beim Anlegen (Laufzeit-Stärke wird durch eigene Drosselung nachgebildet, optional `RELATIVE_LEVEL`) | RARE-main `driver.lua:93`; RARE-dev `driver.lua:132` |
| KI Reifenstopp | Wenn mittlerer Verschleiß über Schwelle (Standard 62 % Rest, Streuung 5) oder ein Reifen über Schwelle (45 %, Streuung 5): `setAIPitStopRequest`, danach `setAITyres` auf eine zufällige Trockenmischung, einmal Mischungswechsel Pflicht. Kein Stopp in den letzten 7 Runden oder wenn der Vordermann gerade stoppt | RARE-main `ai.lua:7-147`; Standardwerte `default_settings.ini` |
| KI Startreifen | Zufällige Trockenmischung (Index 1 bis 3) beim Anlegen | RARE-main `driver.lua:245-258`; RARE-dev `driver.lua:332-351` |
| KI MGU-K | Ladung und Abgabe nach Abstand | RARE-main `ai.lua:299-397` |
| KI-Fahrstil | `ALTERNATE_LEVEL` (Standard 0 in der ini, 1 im Code-Fallback) drosselt Gas/Bremsen in Kurven, setzt Aggression nach Abstand | RARE-main `ai.lua:247-297`, `default_settings.ini` |

### 1.2 Reifenwahl, Pflichtwechsel, Boxenstopp (belegt)

- **Pflichtwechsel der Mischung**: ja, aber nur als Eigenlogik: `hasChangedTyreCompound`, beim ersten Stopp wird die bisherige Mischung aus der Auswahl entfernt (`table.removeItem`, RARE-main `ai.lua:50-52`), danach frei. Kein Bezug zum Kunos-Pflichtstopp (`pitWindowStartTime/EndTime`, SDK `lib.lua:5425-5426`).
- **Mischungsindizes**: aus `apps\lua\RARE\configs\<carID>.ini`, sonst Standard Soft=1, Medium=2, Hard=3, Inter=5, Wet=6 (RARE-main `driver.lua:185-195`; RARE-dev `driver.lua` Abschnitt `COMPOUND_DEFAULTS`). Im Repo liegen nur drei Konfigurationen: `rss_formula_hybrid_2022`, `rss_formula_hybrid_2022_s`, `vrc_formula_alpha_2022` (RARE-main `RARE/configs/`), alle mit Inter=5, Wet=6. Für alle anderen Autos des Nutzers (Cimmerian, ACFL, Sim Dream, TRP und so weiter) gilt der Standard, dessen Passung zu den echten `tyres.ini` **unbekannt** ist (hat ein Auto weniger als 4 Mischungen, zeigt Index 3 ins Leere; was `setAITyres` dann tut, ist unbelegt, nur `physics.setTyresCompound` ist als "does nothing" dokumentiert, SDK `lib.lua:14817-14821`).
- **Regen**: **nicht** in der KI-Logik. `tyreWetCompounds` (Inter, Wet) wird angelegt, aber weder bei Start noch beim Stopp verwendet (RARE-main `ai.lua:44` nimmt nur `tyreDryCompounds`; Suche nach `isAIUsingRainTyres` und `setAIRainTyres` im ganzen RARE-Baum: keine Treffer). Regen kommt nur in `isTrackWet` vor (Nässe-Summe über 40 schaltet DRS ab, RARE-main `race_control.lua:58-65`).
- **Offene Einstellungen ohne Wirkung**: `INTERS_WET_LEVEL` (Standard 2) und `WETS_WET_LEVEL` (Standard 4), Regler 0 bis 10 "Rain Level for Intermediates / Full Wets" in RARE-dev (`settings.lua:45-46`, `settings_window.lua:777-805`). Die Hilfetexte sind kopiert ("Force AI to pit for new tyres ..."). Im Quelltext nirgends gelesen, also vermutlich ein halbfertiger Ansatz des Autors.
- **Quali in RARE-dev**: Beim Stehen in der Box setzt RARE die KI auf `tyreCompoundsAvailable[1]` (niedrigster Index der fünf Mischungen, also meist die weichste) und tankt 3,5 Runden (`ai.lua:353-380`), auch bei Regen.

### 1.3 Genutzte physics-Funktionen (aus dem Quelltext gezählt)

`setAIPitStopRequest`, `setAITyres`, `setCarFuel`, `setAILevel`, `setAIAggression`, `setAIThrottleLimit`, `setAIBrakeHint`, `setAITopSpeed`, `setAISplineOffset`, `setAICaution` (nur RARE-dev, `ai.lua:338`), `allowCarDRS`, `setCarDRS`, `setMGUKDelivery`, `setMGUKRecovery`, `setTyresTemperature` (RARE-dev `pirelli_limits.lua:249`), `ac.setSetupSpinnerValue`. Vorkommen: RARE-main `ai.lua` (Zeilen 64-239, 291-385), `drs.lua:69-79`, `race_control.lua:106,128`. Für KI-Funktionen braucht eine App keine `ALLOW_APPS`-Freigabe der Strecke: "Any physics API affecting AIs now available to Lua apps ... without any `surface.ini` edits" (CSPL `0-1-80p218.md:183`). Das beantwortet die offene Frage in `Gameplay Mods/mechanical-failures/README.md:110` für KI-Funktionen, nicht für Spielerphysik (Grip, Motorleben).

### 1.4 Wo eine eigene App mit RARE kollidieren würde

| Eingriff | RARE tut | Folge bei zweiter App |
|---|---|---|
| `setAIPitStopRequest(i, false)` | beim Rennstart und kurz vor Quali-Ende (RARE-main `race_control.lua:106,128`; RARE-dev `ai.lua:193-194`) | unsere Anforderung `true` wird bei Rennstart überschrieben; Reihenfolge der Aufrufe entscheidet |
| `setAIPitStopRequest(i, true)` | bei Verschleißgrenze (RARE-main `ai.lua:64`) | RARE schickt in einer Regenphase ein Auto zum Stopp, auch wenn unsere App es gerade auf der Strecke halten will |
| `setAITyres` | bei jedem eigenen Stopp zufällige Trockenmischung (RARE-main `ai.lua:117`) und beim Start (`driver.lua:252`) | überschreibt unsere Regenmischung, wenn der Aufruf nach unserem kommt |
| `setAILevel`, `setAIAggression`, `setAIThrottleLimit`, `setAIBrakeHint`, `setAITopSpeed`, `setAICaution` | laufend je Frame in Quali und, mit `ALTERNATE_LEVEL=1`, im Rennen | letzte schreibende App gewinnt; Regentempo/Vorsicht kollidiert direkt |
| `setCarFuel` | Start und Box (Rennen: Runden + 2 mal Verbrauch; Quali: 3,5 Runden) | nur falls unsere App Sprit anfasst; in RARE-main wird der Sprit nach jedem Stopp auf `aiPrePitFuel` zurückgesetzt (`ai.lua:122`), also kein Nachtanken |
| `isAIPitting` | internes Merkerflag von RARE | RARE weiß nichts von Stopps, die CSP oder unsere App ausgelöst hat; im Stopp tut es dann nichts an den Reifen, setzt aber den Sprit zurück (`ai.lua:121-125`) |

Gegenmaßnahme ohne Code: In `apps\lua\RARE\settings\settings.ini` `FORCE_PIT_TYRES=0` (bzw. `AI_FORCE_PIT_TYRES=0` in RARE-main) schaltet den gesamten Reifenstopp-Block aus (RARE-main `ai.lua:399-402`, RARE-dev `ai.lua:411-413`). Dann gäbe es keinen Verschleißstopp mehr, auch nicht im Trockenen.

Lizenz: AGPL-3.0 (RARE-dev `LICENSE`, RARE-main `LICENSE`). Für den eigenen Rechner kein Problem; jede Weitergabe geänderten RARE-Codes müsste unter AGPL erfolgen. Eine eigene App, die nur dieselben CSP-Funktionen aufruft, ist davon nicht betroffen.

## 2. CSP-Optionen für KI, Regen, Boxenstopp

### 2.1 Konfiguration (`extension/config`)

`new_behaviour.ini` (CFG, Modul "New AI behavior", `FULLNAME` Zeile 4, "all of those things won't affect online" Zeile 1):

| Schlüssel | Zeile | Bedeutung (Doku-Kommentar) | Standard |
|---|---|---|---|
| `[RAIN] AVOID_SIDES` | 29 | "Avoid sides when raining (prefer a trajectory closer to the middle of a track depending on how wet is the track)" | 1 |
| `[RAIN] AVOID_PUDDLES` | 30 | "Avoid puddles (look ahead and steer to avoid some of the deep puddles, experimental)" | 0 |
| `[AI_RACE_RETIREMENT] PIT_WITH_DAMAGE` | 88 | Bei viel Schaden zur Box | 1 |
| `[AI_RACE_RETIREMENT] TELEPORT_WITH_DAMAGE` | 89 | Bei zu viel Schaden in die Box teleportieren | 1 |
| `[AI_RACE_RETIREMENT] REJOIN` | 86 | Nach Box ins Rennen zurück | 0 |
| `[AI_RACE_COOLDOWN] ENABLED`, `LIMITER` | 81-82 | Auslaufrunde mit Gasbegrenzung | 0 |
| `[AI_RACE_RUBBERBANDING] ENABLED`, `CHANGE_TIME`, `CHANGE_DISTANCE`, `DECREASE_AHEAD`, `INCREASE_BEHIND` | 93-97 | Gummiband, das Autos vor dem Spieler langsamer und dahinter schneller macht | 0 |
| `[AI_TWEAKS] CAUTIOUS_STEERING`, `FIX_LOW_LEVEL`, `TRAJECTORIES_FOR_DUMMIES`, `FIX_UPSHIFT_THRESHOLD`, `ACT_IMPATIENT` | 16-25 | allgemeine KI-Korrekturen, nicht regenspezifisch | s. Datei |
| `[CUSTOM_AI]` | 107-112 | versteckt, `ENABLED=0`: Schnittstelle für externe KI (WIKI `Other-Things-–-Custom-AI.md`) | 0 |

`rain_fx.ini` (CFG): `[BASIC] AUTOSELECT_RAIN_TYRES=1` (Zeile 10, "Select rain tyres automatically (at the start of the drive only)", betrifft nach dem Wortlaut den Spieler, nicht die KI; **unbekannt**, ob die KI hier mitgemeint ist), `[RACING_LINE_DEV]` (Zeile 41ff., Trockenlinie durch fahrende Autos, `ENABLED=0` und "temporary section"), `[MISCELLANEOUS]` und Tropfen-/Tropfenoptionen (nicht KI-relevant).

`weather_fx.ini` (CFG): `CONTROLLER=sol` und `IMPLEMENTATION=sol` (Zeilen 12-13), `[MISCELLANEOUS] FORCE_HEADLIGHTS` ("Force AI headlights", Zeile 30), `SWITCH_WIPERS_WITH_AI=1` (Zeile 33; Wortlaut "Turn wipers on and off automatically", gemeint ist wohl der Autopilot, nicht die KI-Gegner, unbelegt). Keine KI-Reifen- oder Stoppoption.

`general.ini` (CFG:38-39): `ALTERNATIVE_AI_DRIVER`, `AI_DRIVER_KEEP_SETTINGS` betreffen den Autopiloten des Spielerautos, nicht die Gegner.

`data_manifest.ini` (CFG:60): `_EXT_RAIN_PHYSICS = 'Rain physics', 1` (Assistenten-Schalter "Rain physics" im Spiel).

Es gibt in der gesamten lokalen CSP-Konfiguration **keinen** Schalter für KI-Reifenwahl im Regen, KI-Boxenstopp bei Wetterwechsel oder Regentempo. Das läuft intern und ist nur über Lua beeinflussbar.

### 2.2 Autoseitig (Doku)

- `TYPE_HINT` in `tyres.ini` ordnet Reifen ein: `TREADED`, `RACING_TREADED`, `SLICK`, `SEMISLICK`, `RAIN` (alias `WET` seit 0.3.0-preview634, CSPL `0-3-0p634.md:70`) und andere (WIKI `Cars-–-Tyre-Types.md:5-13`). Ohne Angabe rät CSP aus dem Namen, Rückfall ist Slick ("terrible on anything wet", Zeile 1, 8).
- "if any present, CSP won't generate rain tyres" (Zeile 10): fehlen Regenreifen, erzeugt CSP virtuelle (CFG `data_apps_virtual_tyres_fix.txt:1-5`, CSPL `0-1-78.md:76`).

### 2.3 Eingebaute KI-Regelung laut Änderungsprotokoll (CSPL)

| Eintrag | Beleg |
|---|---|
| KI passt sich Regen nach Level und Aggression an, wählt sicherere Linie; Reifenwahl korrigiert; wenn Standardreifen Semislicks sind, wechselt die KI für Regen auf Straßenreifen | `0-1-80p218.md:23-26` |
| KI geht bei Regenbeginn oder -ende nicht in die Box, wenn sie keine Regenreifen braucht | `0-2-1p2.md:64` |
| KI und Maus-Lenkung bremsen nach Regenintensität | `0-2-2p1.md:68` |
| KI dreht nicht mehr durch, wenn Normalreifen für Regen taugen | `0-2-2p1.md:94` |
| KI wechselt in den letzten Runden nicht mehr auf Regenreifen | `0-2-4p1.md:80` |
| KI kann Straßen- und Semislick-Autos | `0-2-4p1.md:79` |
| Regen-/"dumb" KI-Splines stören Boxengang nicht mehr | `0-3-0.md:1006`, `0-3-0p110.md:296` |
| Verkehrslinien: "Rain AI splines" werden für Strecken über 50 km oder 100k Punkte nicht erzeugt | `0-2-4p1.md:78` |
| KI berücksichtigt Spritverbrauch bei Planung und Tanken, fährt nicht mit 0 % Verbrauchsrate in die Box | `0-3-0.md:535` |
| `physics.setAIPitStopRequest(i, true)` funktioniert im Regen; mit `false` blockiert es CSPs Box-Befehl für etwa 100 ms | `0-3-0.md:1326`, `0-3-0p110.md:413`, `0-3-0p210.md:248` |
| Neue Zustandsfelder `isAIUsingRainTyres`, `isAIGoingToPits`, `aiLapsLeft` | `0-3-0.md:1203`, `0-3-0p210.md:217` |
| Neue `physics.setAILapsToComplete()`: überschreibt den internen Zähler, wann AC-KI aufhört und in die Box fährt | `0-3-0.md:1326` |

Keine Einträge zu KI-Regen oder Boxenstopp in den Versionen nach preview675 (p728, p736, 0-3-1, 0-3-1p1, 0-3-1p2, 0-3-2p2; per Stichwortsuche nach rain/pit/tyre geprüft, nur "Tyres drying once the rain stops fixed" und Ähnliches).

Wie genau CSP "braucht Regenreifen" entscheidet (Schwelle, Mischung Inter oder Wet, ob jedes Auto einzeln entscheidet, ob Wetterwechsel vorausgesehen wird): **unbekannt**, die Logik ist nicht quelloffen. Hinweis auf eine eingebaute Entscheidung steckt im Feld `isAIUsingRainTyres` und in `physics.setAIRainTyres`: "Hint AIs to put rain tyres on or off, overrides default behaviour" (SDK `lib.lua:15235-15238`).

### 2.4 Lua-API für KI (SDK `ac_apps/lib.lua`)

| Funktion/Feld | Zeile | Hinweis |
|---|---|---|
| `physics.setAIRainTyres(i, bool)` | 15238 | erzwingt Regenreifen an/aus für KI |
| `physics.setAITyres(i, index)` | 15222 | setzt Mischung, setzt Schaden zurück |
| `physics.setAIPitStopRequest(i, bool)` | 15212 | seit 0.3.0-preview147 blockt `false` kurz |
| `physics.setAILapsToComplete(i, n)` | 15217 | Zähler bis Box |
| `physics.setAILevel / Aggression / Caution / ThrottleLimit / TopSpeed / BrakeHint / TyresHint / AeroHint / setExtraAIGrip` | 15083, 15117, 15142, 15171, 15176, 15160, 15127, 15122, 15207 | Aggression 0..0,95; Grip der KI standardmäßig 120 % |
| `physics.setTyresCompound(i, wheels, idx)` | 14821 | "circumventing the current setup ... might cause physics to explode" |
| `ac.getCar(i).isAIUsingRainTyres / isAIGoingToPits / aiLapsLeft / isRequestingPitStop / isChangingTyres / compoundIndex` | 5040, 5041, 5039, 5058, 4973, 5142 | Lesen |
| `ac.getTyresName(i, idx)`, `ac.getTyresLongName` | 3064, 3077 | Name der Mischung nach Index |
| `ac.getSim().rainIntensity / rainWetness / rainWater / roadGrip / weatherType` | 5369, 5370, 5371, 5365, 5432 | Wetterzustand jetzt. **Keine Vorhersage-Funktion** im SDK (Stichwortsuche `forecast`: keine Treffer) |
| `ac.getConditionsSet()` | 4737 | ungefilterte Bedingungen |

Intensitätsskala laut SDK: `rainIntensity` 0 bis 1, "0.5 for a good heavy-ish rain" (`lib.lua:7637`), `rainWetness` springt schnell auf 1 und fällt schnell auf 0, `rainWater` (Pfützen) steigt langsam zur Intensität (`lib.lua:7638-7639`). RARE rechnet intern mit Faktoren (`sim.rainIntensity * 500` als Prozent, RARE-dev `debug_window.lua:306`).

## 3. Kunos-Grundspiel (nur Belegtes)

- Das Grundspiel kennt keinen Regen; Regen ist CSP RainFX ("Adds rain, still WIP", CFG `rain_fx.ini:4`). Verhalten der Kunos-KI bei Regen ohne CSP: **unbekannt**, hier nicht relevant (CSP ist aktiv).
- Die KI hat einen internen Zähler, wann sie das Rennen verlässt und in die Box fährt (`aiLapsLeft`, SDK `lib.lua:5039`; "internal counter AC AIs have telling them when to stop racing and go back to pits", CSPL `0-3-0.md:1326`). Das ist das Verhalten für "Rennende, KI geht in die Box", nicht ein Pflichtstopp.
- Pflichtstopp-Fenster der Kunos-Sitzung: nur die Felder `pitWindowStartTime`/`pitWindowEndTime` und `ac.PenaltyType.MandatoryPits` sind im SDK dokumentiert (`lib.lua:5425-5426, 560, 567`). Ob und wie die KI daran teilnimmt, ist **unbekannt**.
- Reifenwahl beim Stopp der Kunos-KI (ohne RARE): **unbekannt**, nicht belegt. Aus dem CSPL-Eintrag "if their default tyres are semislicks, they'll switch to street tyres for rain" (`0-1-80p218.md:25`) folgt nur, dass CSP eine eigene Wahl trifft.
- Aus dem Gedächtnis, unbelegt: KI fährt in Kunos-Rennen mit dem Setup-Reifen weiter und stoppt nur, wenn sie den Sprit braucht. Als Fakt nicht verwenden.

## 4. Sol und Pure

Belegt (lokal):
- Standardregler in CSP ist Sol: `CONTROLLER=sol`, `IMPLEMENTATION=sol` (CFG `weather_fx.ini:12-13`). Die Hinweiszeile sagt, Reglereinstellungen seien in die Quick-Drive-Wetterauswahl verlegt ("fixed weather type or configure something more complex", Zeile 14, `hidden`).
- CSP-Standardregler `weather-controllers/base` ist "nothing dynamic" (`manifest.ini` DESCRIPTION "Sets conditions from race parameters, nothing dynamic"); er setzt nur `weatherUtils.setRainIntensity` (`controller.lua:25`). Sol/Pure-Quelltext liegt nicht im lokalen Config-Repo.
- Wetterdaten erreichen Apps als `rainIntensity`, `rainWetness`, `rainWater` (SDK `lib.lua:5369-5371, 7637-7639`) und `weatherType` (`lib.lua:5432`, "set by WeatherFX controller or guessed from weather name"). Beide Controller laden Regen vor (`ac.preloadRainFX()`, CSPL `0-3-0p520.md:242`: "Pure and Sol controllers are preloading rain automatically").
- Zeit/Tempo: `ac.setWeatherTimeMultiplier`, `ac.setWeatherTimeOffset`, `ac.setWeatherExactUTC0Timestamp` (SDK `lib.lua:15595-15606`) – bei Zeitraffer ändert sich das Wetter schneller.

Nicht belegt, nicht erreichbar: `PeterBoese/Sol-WFX` auf GitHub ist ein leeres Repository (Klon enthielt nur `.git`), Pure und Sol sind in WIKI und CFG nicht dokumentiert, Mod-Seiten gesperrt. Folgendes ist **aus dem Gedächtnis, unbelegt**: Sol und Pure bieten dynamisches Wetter mit Übergängen, Regenwahrscheinlichkeit je Wettertyp und ein "Wetter ändern" im Content Manager (Quick Drive "Dynamic"/Weekend-Wetterfolge); ob sie vorab ein Regenfenster ankündigen, ist unbekannt. Für die App reicht die gemessene Intensität (Trend über die letzten Minuten) als Frühwarnung; eine Vorhersage lässt sich mit der API nicht abfragen.

## 5. Bestand des Nutzers (Reifenmischungen)

Im Repo gibt es **keine** Liste der Mischungen der F1-Autos:

- `Tools/csp-reference/cars_list.txt` hat nur Ordnernamen (601 Zeilen, `head`: `Alpine_A521` ...), keine `tyres.ini`.
- `Car Mods/f1-mod-fixes/tools/bestand.py` liest je Auto `tyres.ini`, gibt aber nur `DY_REF/DY0` und `NAME` der Sektion `[FRONT]` aus (`bestand.py:50-60`, nur die erste Mischung); Ausgabedateien liegen nicht im Repo (`data/` enthält Teamstärken, keine Mischungslisten). Die Treffer für "Wet"/"Inter" in den `data/*.json` sind Teamnamen und Quellenhinweise, keine Reifendaten.
- `Car Mods/f1-mod-fixes/research/reifenkrieg.md:140` hält fest, dass Mischungswahl je Wochenende nicht abgebildet wird. Reifenfamilien-Hinweise: README Zeile 70 (Michelin/Bridgestone 2006, nur eine Mischung je Hersteller), 423 ("Die Mod hat nur einen Reifen", 1998), 481 (Deploy/Senna-2025: `tyres.ini` des McLaren auf alle Autos kopiert), `team_staerke.py` nutzt Reifen-Grip-Skalierung. Keine Aussage zu Regenmischungen.

Was belegt ist, bezieht sich nur auf drei Autos aus den RARE-Konfigurationen: `rss_formula_hybrid_2022`, `rss_formula_hybrid_2022_s` und `vrc_formula_alpha_2022` haben nach RARE-Konfiguration sieben Mischungen mit Inter an Index 5 und Wet an Index 6 (RARE-main `RARE/configs/*.ini`). Das ist eine Ableitung aus der Konfiguration des RARE-Autors, nicht aus den Dateien des Nutzers. Für RSS Formula Hybrid 2017 bis 2020 und 2024, Cimmerian, ACFL, VRC älter, Sim Dream: **unbekannt**.

Schlüssel zur Antwort auf dem Rechner des Nutzers (Skript nur beschrieben, nicht geschrieben):

- Pro Auto in `E:\SteamLibrary\steamapps\common\assettocorsa\content\cars\<Auto>\` die `tyres.ini` lesen (liegt entweder in `data\` oder, bei den meisten Mods, verschlüsselt in `data.acd`; `Tools/acd` des Repos entpackt, `acdini.py: CarData` kapselt das; `bestand.py` zeigt, wie).
- Die Sektionen in Dateireihenfolge nummerieren: `[FRONT]` = Index 0, `[FRONT_1]` = 1, `[FRONT_2]` = 2 und so weiter (`compoundIndex` ist 0-basiert, SDK `lib.lua:3062`). Je Sektion `NAME`, `SHORT_NAME`, `TYPE_HINT` (falls vorhanden) und `DY_REF` ausgeben.
- Als "Regenreifen vorhanden" zählt: `TYPE_HINT` = `RAIN`/`WET`, oder `SHORT_NAME` in {W, I, WET, INT} oder `NAME` enthält wet/inter/rain/regen. Intermediate nicht von Wet unterscheiden, wenn nichts Eindeutiges da ist.
- Gruppieren nach Familie über das Verzeichnispräfix (`cim_`, `rss_formula_hybrid_`, `acfl_`, `vrc_`, `trp_`, `f1_`, `gp_`, Sim Dream) und je Familie auflisten: Anzahl Mischungen, Index der Regenmischung(en), gleich über alle Autos des Jahres.
- Zusätzlich prüfen, ob im Ordner `ui\ui_car.json` oder `extension\ext_config.ini` eigene Reifenangaben stehen und ob in `apps\lua\RARE\configs\` je Auto eine Datei liegt.

## 6. Folgerung

**Was eine eigene App noch leisten müsste (nicht vorhanden):**

1. Regen-Entscheidung je KI-Auto: aus `rainIntensity`, `rainWetness`, `rainWater` (und Trend) Inter oder Wet wählen, mit Hysterese, damit nicht jede Wolke einen Stopp auslöst. CSP hat eine eigene Entscheidung, ihre Schwellen sind unbekannt, die Ergebnisse (`isAIUsingRainTyres`) sind lesbar. RARE hat nichts davon (nur tote Regler).
2. Staffelung: Autos gestaffelt zur Box schicken, statt alle in derselben Runde (RARE staffelt Out-Laps in der Quali, nicht Regenstopps im Rennen; Stopp-Verbot für den Vordermann nur im Verschleißfall, RARE-main `ai.lua:89`).
3. Rückwechsel auf Trocken, wenn die Strecke abtrocknet (`rainWater` und `rainWetness` fallen, Linie trocknet; CSP wechselt "in den letzten Runden nicht mehr", `0-2-4p1.md:80`).
4. Startmischung bei Regenstart: RARE setzt zufällig trocken; das müsste auf Inter oder Wet gesetzt werden.
5. Zuordnung der Mischungsindizes je Auto aus den `tyres.ini` des Nutzers statt RAREs Standardindizes (Index 1, 2, 3, 5, 6 stimmt nur für wenige Autos).
6. Quali bei Regen (RARE tankt 3,5 Runden und wählt weichste Mischung; Regenqualifying fehlt).

**Wo sie überflüssig wäre oder vorsichtig sein muss:**

- Wenn CSPs eingebaute Logik die richtige Mischung schon wählt (Test in Fragen A), braucht es nur eine Gegenmaßnahme gegen RARE (Stopp-Block aus oder eigene Entscheidung nur in der Regenphase). Dann ist eine kleine App oder ein Zusatz in RARE-dev (`getNextTyreCompound` und `setAITyreCompound` regenbewusst machen, `INTERS_WET_LEVEL` und `WETS_WET_LEVEL` auswerten) die kleinere Lösung als ein neues Programm. Lizenzfolge: AGPL-3.0.
- Tempo und Vorsicht im Regen: CSP bremst nach Regenintensität und wählt eine sichere Linie (`0-2-2p1.md:68`); zusätzliches Drosseln über `setAIThrottleLimit`/`setAICaution` kollidiert mit RARE (`ALTERNATE_LEVEL`) und mit CSP, nur lohnend, wenn die KI im Test trotzdem zu schnell oder zu langsam ist. Daher erst messen.
- Pfützen ausweichen und Randlinie meiden: bereits Schalter in `new_behaviour.ini` (`AVOID_SIDES=1`, `AVOID_PUDDLES=0`); nur Konfiguration, keine App.
- Eigenes Mischungsmanagement für Spielerauto: nicht Teil des Auftrags; `AUTOSELECT_RAIN_TYRES` deckt den Start.

## Fragen an den Nutzer

A. Einmal ein Regenrennen testen (Rennen mit Wetter "Light Rain" oder "Rain", RARE an, F1 2010 oder 2012 Cimmerian): Welche Mischung haben die KI-Autos auf dem Grid und nach einem Stopp? Im CSP-Log (`Documents\Assetto Corsa\logs\log.txt`) oder im CSP-Debug-App `isAIUsingRainTyres`.
B. `apps\lua\RARE\manifest.ini`: Zeile `VERSION` (1.1.6.6.preview0 wie "main" oder 1.2.0.0-preview837 wie "develop" oder eine andere)? Gibt es `apps\lua\RARE\settings\settings.ini`, und was steht bei `FORCE_PIT_TYRES` bzw. `AI_FORCE_PIT_TYRES`, `ALTERNATE_LEVEL`, `INTERS_WET_LEVEL`, `WETS_WET_LEVEL`, `RESTRICT_COMPOUNDS` bzw. `LIMIT_TYRE_COMPOUNDS`?
C. Liegen Dateien in `apps\lua\RARE\configs\` (eine je Auto-Ordnername)? Namen und Inhalt, vor allem `INTER_COMPOUND` und `WET_COMPOUND`.
D. Je Auto-Familie (Cimmerian 2006 bis 2013, RSS Formula Hybrid 2017 bis 2020 und 2024, ACFL 2016/2021/2023, VRC, Sim Dream 1990, sagastiiim 1995): die `tyres.ini` eines Beispielautos (Mischungsnamen, `SHORT_NAME`, `TYPE_HINT`). Oder das Skript aus Abschnitt 5 laufen lassen.
E. Dieselben vier Dateien in `extension\config`: `new_behaviour.ini` (Abschnitt `[RAIN]`, `[AI_RACE_RETIREMENT]`), `rain_fx.ini` (`AUTOSELECT_RAIN_TYRES`), `weather_fx.ini` (`CONTROLLER`, `IMPLEMENTATION`), `general.ini` (nur falls etwas an `ALTERNATIVE_AI_DRIVER` geändert wurde): sind die Werte Standard?
F. Welches Wettersystem ist aktiv (Content Manager, Quick Drive, Wetter: Sol, Pure, oder CSP-Standard) und welche Wetterwechsel fährst du (fester Regen, dynamischer Wechsel mit Zeitraffer)?
G. Regenreifen im Spiel: Gibt es im Setup-Menü der Autos eine Mischung "Wet" oder "Intermediate" (Name, Index in der Spinner-Liste)? Falls ja, bei welchen Autos?
H. Soll die KI im Regen überhaupt in die Box und wechseln, oder genügt "KI fährt auf Trocken durch und rutscht" für dein Ziel? (Entscheidet, ob die App sich lohnt.)
