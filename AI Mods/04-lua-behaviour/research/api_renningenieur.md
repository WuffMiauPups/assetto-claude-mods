# CSP-Lua-API für den "Renningenieur" (KI: Box, Reifen, Vorsicht, Nässe-Fehler)

Stand der Recherche: 2026-12-04. Maßgeblich ist die SDK-Kopie des Nutzers (`Tools/csp-reference/lua-sdk/`, CSP 0.3.0-preview649 laut `Tools/csp-reference/VERSION.txt`). Laufende CSP laut `CLAUDE.md`: preview675. Abkürzungen:

- `L:NNN` = `Tools/csp-reference/lua-sdk/ac_apps/lib.lua`, Zeile NNN (Zeile der `function`-Zeile; der Doku-Kommentar steht direkt darüber).
- `WIKI:` = CSP-Wiki (`/tmp/claude-0/s/887984619433/scratchpad/wiki/acc-extension-config.wiki/`).
- `REL:` = `Gameplay Mods/mechanical-failures/app/reliability/reliability.lua`.
- Alles, was nicht belegt ist, steht als "Vermutung" oder "unbekannt". Fremde Texte wurden nur gelesen, nichts ausgeführt.

## Kurzfassung

1. Alle gewünschten KI-Hebel existieren in `ac_apps`: `physics.setAIPitStopRequest(car, bool)`, `setAITyres(car, index)`, `setAIRainTyres(car, bool)`, `setAICaution` (0 bis 16), `setAIAggression` (0 bis 1, Faktor 0,95), `setAILevel` (0 bis 2), `setAIBrakeMistake`, `setAITractionMistake`, `setExtraAIGrip`, `setAILapsToComplete`, `setAIStopCounter`, `setAITopSpeed`, `setAIThrottleLimit`, `setAISplineOffset`.
2. Es gibt keine API für Reifenverschleiß setzen außer `setTyresVirtualKM`; Blister/Grain sind nur lesbar. Kein `overrideGas/-Brake` für fremde Autos, nur `overrideSteering(car, value)`. Keine Boxen-Strategie, keine Tankmenge für den KI-Stopp, keine Stopp-Zähler.
3. Physik-Zugriff: `physics.allowed()` (L:15065). Das SDK nennt die Strecken-Freigabe `[_SCRIPTING_PHYSICS]` nur für Track-, Display-, New-Mode- und Tools-Scripts; `ALLOW_APPS = 0` steht nur im Wiki. Eine dokumentierte Ausnahme für Einzelspieler gibt es nicht. Ob der Nutzer-Setup Zugriff hat, klärt nur der Test T2 (Log `[reliability] physics.allowed() =`).
4. Wetter lesen: `ac.getSim().rainIntensity/rainWetness/rainWater` (ohne Doku-Text im SDK; Bedeutung steht bei `ac.ConditionsSet`, L:7637 bis 7639), `roadGrip`, Temperaturen, Wind. Wetter setzen kann eine App NICHT; `ac.setConditionsSet` gibt es nur in der Bibliothek `ac_wfx_controller` (WeatherFX-Controller-Script).
5. Mischungen eines fremden Autos: `ac.getTyresName(i, k)`, `ac.getTyresLongName`, `ac.getTyresIndex(i, kurzname)`, `ac.INIConfig.carData(i, 'tyres.ini')` ("Supports data.acd files as well"). Mischungs-Typ (Slick/Regen) steht nur als `TYPE_HINT` in `tyres.ini` oder wird von CSP aus dem Namen geraten.
6. Im Hintergrund: `[CORE] LAZY = NONE` (Standard) hält die App dauerhaft am Laufen, `script.update(dt)` läuft dann auch ohne offenes Fenster (so nutzt es REL, aber das SDK sagt es nicht ausdrücklich).
7. `ac.onSessionStart` feuert NICHT beim ersten Start des Rennens (L:3827). Rundenende: `ac.onLapCompleted`. Reifenwechsel: `ac.onTyresSetChange`.
8. Offene Spieltests: siehe Punkt 7 (u. a. ob `setAIPitStopRequest` im Rennen sofort wirkt, ob KI nach `setAITyres` wechselt, ob Physik-Zugriff überhaupt da ist).

---

## 1. `physics.*`-Funktionen für KI, Boxenstopp, Reifen, Grip

Allgemein: Kein Doku-Text der Funktionen unten enthält "offline only" oder "race only". "Nur KI" bzw. "nur Nutzerauto" ist nur dort vermerkt, wo es in der Spalte steht. "Invalidiert Runde" betrifft nur die Rundenzeit des Autos (für KI belanglos).

### 1a. KI-Steuerung

| Funktion | Signatur und Bereich | Doku-Text (wörtlich oder knapp) | Beleg |
|---|---|---|---|
| `physics.setAIPitStopRequest` | `(carIndex: integer, value: boolean? = true)` | "Controls if AI goes to pits or not. Since 0.3.0-preview147, calling this function with `false` for value blocks out AI going to pits for a short time too." | L:15212 |
| `physics.setAILapsToComplete` | `(carIndex, value: integer)` | "Alter now many laps are left to complete before going back to pits." Passendes Lesefeld: `car.aiLapsLeft` | L:15217, Feld L:5039 |
| `physics.setAITyres` | `(carIndex, index: integer)`, 0-basiert | "Sets currently selected tyres, resetting damage as well." (Kein Hinweis, ob nur in der Box oder sofort.) | L:15222 |
| `physics.setAIRainTyres` | `(carIndex, useRainTyres: boolean)` | "Hint AIs to put rain tyres on or off, overrides default behaviour." Lesefeld: `car.isAIUsingRainTyres` ("True if AI is using rain tyres now") | L:15238, Feld L:5040 |
| `physics.setAITyresHint` | `(carIndex, value: number)` | "Changes AI `[TYRES] HINT` value." (Bedeutung des Werts nicht erklärt) | L:15127 |
| `physics.setAICaution` | `(carIndex, caution: number)`, 0 bis 16, Standard 1 | "Changes AI caution, altering the distance it keeps from the car in front of it. Default value: `1`. Experimental." | L:15142 |
| `physics.setAIAggression` | `(carIndex, aggression: number)`, 0 bis 1 | "Note: aggression level set in a launcher will be multiplied by 0.95, so to set 100% aggression here, pass 0.95." Lesefeld `car.aiAggression` ("0 to 1, -1 if no AI") | L:15117, Feld L:5038 |
| `physics.setAILevel` | `(carIndex, level: number)`, "from 0 to 2" | "Changes AI level. Use `ac.getCar(carIndex).aiLevel` to get current value." Widerspruch: Das Lesefeld `aiLevel` ist "from 0 to 1 (or -1 if there is no AI)" (L:5037). Bedeutung von 1 bis 2 unbekannt (Vermutung: Übertreibung über 100 %). | L:15083 |
| `physics.setAIBrakeMistake` | `(carIndex, time: number)` Sekunden | "Triggers brake mistake causing wheels to lock on braking." | L:15227 |
| `physics.setAITractionMistake` | `(carIndex, time, severity: number)` | "Triggers traction mistake." severity: "acts like gas pedal multiplier" | L:15233 |
| `physics.setExtraAIGrip` | `(carIndex, value: number)` | "Changes extra AI grip (120% by default)." Param: "Set to 1 for normal grip." (Schluss: Faktor, Standard 1,2; Vermutung) | L:15207 |
| `physics.setAIStopCounter` | `(carIndex, time: number)` Sekunden | "Forces AI to brake for a specified amount of time. Originally, this mechanism is used to get AIs to brake after an incident. Subsequent calls overwrite current waiting, pass 0 to get cars to move." | L:15166 |
| `physics.setAITopSpeed` | `(carIndex, limit: number)` km/h | "Use `math.huge` (or just 1e9) to remove limitation." Echte Nutzung in CSP-App Unbound (nur `if not sim.isOnlineRace`) | L:15176; `app-csp-defaults/Unbound/Unbound.lua:770,780` |
| `physics.setAIThrottleLimit` | `(carIndex, limit)` | "0 for limit gas pedal to 0, 1 to remove limitation." | L:15171 |
| `physics.setAIBrakeHint` | `(carIndex, value)` | Wert aus `ai.ini [PEDALS] BRAKE_HINT` (Standard 1) lesen, nicht jedes Frame neu laden | L:15160 |
| `physics.setAILookaheadBase` / `setAILookaheadGasBrake` | `(carIndex, value)` | Originalwerte aus `ai.ini [LOOKAHEAD] BASE` bzw. `GAS_BRAKE_LOOKAHEAD` (Standard 12 bzw. 10) | L:15148, L:15154 |
| `physics.setAIAeroHint` | `(carIndex, value)` | "Changes AI `[PHYSICS_HINTS] AERO_HINT` value." | L:15122 |
| `physics.setAISteerMultiplier` | `(carIndex, mult)` | "allowing to get cars to drive more straight in some cases" | L:15181 (Doku darüber) |
| `physics.setAISplineOffset` | `(carIndex, offset: -1..1, overrideAiAwareness: boolean? = false)` | "Offset from -1 (full left) to 1 (full right). Actual offset will be limited by track width." | L:15188 |
| `physics.setAISplineAbsoluteOffset` | `(carIndex, offset in m, overrideAiAwareness)` | wie oben, in Metern | L:15195 |
| `physics.setAISpline` | `(carIndex, filename|nil, aiHintsFilename|nil) -> boolean` | neue Spline im Hintergrund laden; `aiHintsFilename` "Added in 0.3.0"; "Each new value creates a new spline, so please don't use it excessively." | L:15202 |
| `physics.preventAIFromRetiring` | `(carIndex)` | "Prevent an AI from retiring for some time. If not moving, they will still retire some time after this function is called, unless you'll keep calling it." | L:15131 |
| `physics.setAINoInput` | `(carIndex, active=true, stall=false)` | "Disables input for an AI car, switches car to 'parked' state." (REL nutzt es) | L:15089 |
| `physics.setAITimeToStart` | `(carIndex, time)` | "Delay before starting to drive, in seconds." (Doku-Kopfzeile fälschlich "Changes position") | L:15112 |
| `physics.setAIShiftingThresholds` | `(carIndex, upshift, downshift)` | "Once called, stops CSP logic altering thresholds dynamically." | L:15137 |
| `physics.setAICarPosition` / `setAIDriverName` / `setAIDriverTeam` | siehe SDK | Position setzen bzw. Fahrername und Team | L:15107, 15096, 15101 |

### 1b. Reifen, Grip, Sprit, Fahrzeugzustand (alle Autos per `carIndex`)

| Funktion | Signatur | Doku-Text | Beleg |
|---|---|---|---|
| `physics.setTyresCompound` | `(carIndex, wheels: ac.Wheel? = All, compoundIndex: integer? = 0)` | "Sets tyre compounds, circumventing the current setup. Use carefully in very special cases, as a last resort. Might cause physics to explode." und "If there is no such compound, does nothing." | L:14821 |
| `physics.setTyresVirtualKM` | `(carIndex, wheels, virtualKm: number? = 0)` | "Sets driven distance used for wear computation." Einziger Hebel für Verschleiß. Lesefeld `wheel.tyreVirtualKM` | L:14839, Feld L:4867 |
| `physics.setTyresTemperature` | `(carIndex, wheels, temperature °C = 25, destinationFlags = 15)` | "Sets tyres temperature and invalidates current lap." Flags: 1 innen, 2 Mitte, 4 außen, 8 Kern | L:14833 |
| `physics.setTyresBlankets` | `(carIndex, wheels, blanketActive = true)` | Reifenwärmer; "keep tyres at optimal temperature until car would reach 10 km/h"; "Changing `tyresBlankets` ... while car is in pits resets tyre state" (bei `setAssists`) | L:14815 |
| `physics.blowTyres` | `(carIndex, wheels)` | "Does not invalidate current lap." (Reifenplatzer) | L:14802 |
| `physics.setGripDecrease` | `(carIndex, wheels = All, decrease: number = 0)` | "Reduces grip for some tyres of a certain car. Could be used as a cheap way to simulate some things like ice." 0 = normal, 1 = kein Grip. | L:14777 |
| `physics.setTyresAIMultiplier` | `(carIndex, wheels, aiMultiplier = 1)` | "Not recommended to use." | L:14783 |
| `physics.setAirDensityMultiplier` | `(carIndex, value)` | "Invalidates lap." | L:14788 |
| `physics.setCarFuel` | `(carIndex, fuelLiters)` | "Sets car fuel and invalidates current lap." | L:14757 |
| `physics.resetCarState` | `(carIndex, fuelMult = 0.5)` | "repairs damage, resets fuel and invalidates current lap" | L:14752 |
| `physics.setCarRestrictor` | `(carIndex, restrictor)` | "Does not invalidate lap." Bereich nicht dokumentiert (REL übergibt Prozent) | L:14859; REL:525 |
| `physics.setCarEngineLife` | `(carIndex, engineLife)` | "1000 for new engine, breaks at 0" | L:14849 |
| `physics.setCarBallast` | `(carIndex, kg)` | "invalidates current lap if ballast is negative" | L:14854 |
| `physics.setCarBodyDamage`, `setSuspensionDamage` | siehe SDK | Schaden setzen | L:14844, 14808 |
| `physics.setCarPenalty` | `(penaltyType: ac.PenaltyType, penaltyParam: integer? = -1)` | "Sets penalty for user car, invalidates current lap." Kein `carIndex`-Parameter: nur Nutzerauto. | L:14906 |
| `physics.overrideSteering` | `(carIndex, value)` | "Overrides steering completely for a certain car." `math.nan` schaltet ab. | L:15061 |
| `physics.overrideUserSteering` | `(value, share, physicsOnly?)` | nur Nutzerauto | L:15056 |
| `physics.forceUserBrakesFor/ThrottleFor/ClutchFor/HandbrakeFor` | `(time, intensity, blend)` | "for user car" | L:15025 bis 15041 |
| `physics.allowed` | `() -> boolean` | "Returns `true` if script can affect physics engine. If not, only `physics.raycastTrack()` is available." | L:15065 |

Nicht vorhanden (per Suche in `ac_apps/lib.lua` bestätigt): `setTyresWear`, `setTyresBlister`, `setTyresGrain` (Blister/Grain/FlatSpot sind nur Lesefelder, L:4868 bis 4870), `overrideGas`/`overrideBrake` für fremde Autos (nur `overrideSteering`), `setAIStopTopSpeed` (stattdessen `setAITopSpeed`/`setAIStopCounter`), eine Funktion für Tankmenge beim KI-Stopp, für Boxen-Standzeit oder für Reifenwahl beim Stopp außer `setAITyres`.

---

## 2. Voraussetzungen für den Physik-Zugriff einer App

Belegt:

- `physics.allowed()`: "Returns `true` if script can affect physics engine. If not, only `physics.raycastTrack()` is available." (L:15063 bis 15065).
- Namespace-Doku (L:8051 bis 8068): "Physics namespace. Note: most functions here are accessible only if track has expicitly allowed it with its extended CSP physics." Mit Beispiel `[_SCRIPTING_PHYSICS] ALLOW_TRACK_SCRIPTS=1 / ALLOW_DISPLAY_SCRIPTS=1 / ALLOW_NEW_MODE_SCRIPTS=1 / ALLOW_TOOLS=1` und `[SURFACE_0] WAV_PITCH=extended-0`. Ein Schlüssel für Apps steht dort NICHT (identisch im neueren öffentlichen SDK, `acc-lua-sdk/common/ac_physics_unrestricted.lua:6-24`).
- Wiki (`Tracks-–-General-extended-physics-options.md:80-82`): `[_SCRIPTING_PHYSICS]` ... `ALLOW_APPS = 0 ; Allow Lua apps to access physics API` (Standard 0). Zusätzlich muss die Strecke erweiterte Physik aktivieren (`Tracks-–-Enabling-extended-physics.md:1-11`: `WAV_PITCH=extended-` in `[SURFACE_0]`).
- Ausnahmen für neue Modi: "New Mode scripts can use this function even if the rest of Physics API is not available." gilt nur für `setAllowedTyresOut`, `setPenalties`, `setWrongWayPenalty`, `setAssists` (L:11239 bis 11251).
- Manifest: Es gibt keinen Manifest-Eintrag für Physikrechte. Die CSP-Beispiel-Apps (`Unbound`, `TimeShift`, `InternetRadio`) kennen nur `[ABOUT]` (NAME, AUTHOR, VERSION, DESCRIPTION, REQUIRED_VERSION, URL), `[CORE] LAZY` und `[WINDOW_...]`.
- Online: `Unbound` ruft `physics.setAITopSpeed` nur `if not sim.isOnlineRace` (Unbound.lua:766). Eine dokumentierte Online-Regel für Apps steht im SDK nicht; `ac.StateSim.isOnlineRace` (L:5290) ist das Lesefeld dafür.

Nicht belegt / offen:

- Eine dokumentierte Ausnahme "Einzelspieler immer erlaubt" gibt es weder im SDK noch im Wiki (kein Treffer bei Suche nach `ALLOW_APPS`/`physics.allowed` in `lua-sdk`, `acc-lua-sdk`, Wiki außer der einen Wiki-Zeile).
- Hinweis aus dem Projekt: `CLAUDE.md` und `Gameplay Mods/mechanical-failures/README.md:14,110` sagen, RARE nutze dieselbe `physics.*`-API und laufe beim Nutzer ohne bekannte `ALLOW_APPS`-Freigabe; das ist hier nicht nachgeprüft (RARE liegt nicht im Repo). Das README nennt den Widerspruch "ungeklärt". Der Test T2 aus `Car Mods/f1-mod-fixes/TEST_technik.md:34-43` ist offen. Die CSP-App Unbound (nur `isOnlineRace` als Bedingung) ist ein schwacher Hinweis, dass Offline-Einzelspieler üblicherweise funktioniert (Vermutung).
- Andere SDK-Bibliotheken (`ac_new_modes`, `ac_tools`, `ac_track_script`, `ac_online_script`) enthalten dieselben AI-Funktionen; `ac_background`, `ac_car_cphys` u. a. nicht. Für Apps ist `ac_apps` zuständig.

Empfehlung für die App: Beim Start `physics.allowed()` abfragen, ins Log schreiben und bei `false` ausschließlich Anzeige/Empfehlungen anbieten.

---

## 3. Lesbare Zustände (genaue Schreibweise)

Zugriff: `local sim = ac.getSim()` (L:4769, "Very cheap to use", aktualisiert pro Grafik-Frame); `local car = ac.getCar(i)` (L:7654, 0-basiert, kann `nil` sein, `ac.getCar(0)` ist immer da); `ac.getCar.ordered(n)` (L:7660) = n-nächstes Auto zur Kamera.

### 3a. Strecke und Wetter (`ac.StateSim`, Klasse ab L:5267)

| Feld | Bedeutung laut SDK | Beleg |
|---|---|---|
| `sim.rainIntensity`, `sim.rainWetness`, `sim.rainWater` | ohne Doku-Text beim StateSim-Feld. Bedeutung bei `ac.ConditionsSet` (gleiche Namen): `rainIntensity` "From 0 to 1, 0.5 for a good heavy-ish rain, everything above is for more absurd thunderstorms."; `rainWetness` "From 0 to 1, quickly goes to 1 as rain starts pouring, quickly goes to 0 when rain stops."; `rainWater` "Amount of puddles, should slowly move towards rainIntensity value." Wiki `Tracks-–-Conditions.md:165-169`: `RAIN` = Regenintensität 0 bis 1, `RAIN_WETNESS` = "track wetness (quickly raises to 1 as rain starts)", `RAIN_WATER` = "amount of water on a track (slowly rises to track intensity and stays, defines puddles)". Hinweis: `setConditionsSet2` beschreibt ein zweites Modell (Wetness folgt der Intensität mit Verzögerung, 20 % = durchschnittlicher Regen, Wasser nur für Pfützen; L:9718 in `ac_wfx_controller`). Welches Modell die WeatherFX-Installation des Nutzers liefert, ist unbekannt. | L:5369 bis 5371; L:7637 bis 7639 |
| `sim.weatherConditions` | `ac.ConditionsSet` "after a sanity check filter" (u. a. `currentType`, `upcomingType`, `transition` 0 bis 1, `humidity`, `temperatures`, `wind`, `rainIntensity` ...). Für gefilterte schnelle Werte laut Doku besser als `ac.getConditionsSet()` ("original ... without any filtering") | L:5450; L:4737 |
| `sim.roadGrip` | "Current track grip from 0 to 1." | L:5365 |
| `sim.ambientTemperature`, `sim.roadTemperature` | Lufttemperatur, Streckentemperatur (°C, Einheit nur bei `ac.TemperatureParams` ausdrücklich) | L:5362, 5363 |
| `sim.windSpeedKmh`, `sim.windVelocityKmh` (vec2), `sim.windDirectionDeg` | "Current wind speed in km/h, might change live."; Richtung "in real world space" | L:5366 bis 5368; `ac.getWindVelocity()` in m/s L:3523 |
| `sim.weatherType` (`ac.WeatherType`) | "set by WeatherFX controller or guessed from weather name" | L:5432 |
| `sim.isWeatherFXActive` | boolean | L:5354 |
| Pro Rad: `car.wheels[k].waterThickness` | "Water thickness in meters." (k = 0 bis 3) | L:4894 |
| Pro Rad: `car.wheels[k].surfaceGrip` | "Grip of the surface below the wheel." | L:4913 |
| `car.bodyWetness` | 0 bis 1 Näherung | L:5127 |

Streckenbedingungen aus `surfaces`/`conditions.ini` per `ac.TrackCondition(expression, offset, default)` (L:18253) mit Eingängen wie `RAIN`, `RAIN_WETNESS`, `RAIN_WATER` (Wiki-Zeilen siehe oben).

### 3b. Session

| Feld | Bedeutung | Beleg |
|---|---|---|
| `sim.raceSessionType` | `ac.SessionType`: Undefined 0, Practice 1, Qualify 2, Race 3, Hotlap 4, TimeAttack 5, Drift 6, Drag 7 | L:5384; L:889 bis 897 |
| `sim.currentSessionIndex`, `sim.sessionsCount`, `ac.getSession(i)` | `ac.StateSession` mit `.type`, `.laps`, `.durationMinutes`, `.isTimedRace`, `.hasAdditionalLap`, `.leaderCompletedLaps`, `.isOver`, `.leaderboard` | L:5387; L:4775; Klasse L:5207 ff. |
| `sim.isSessionStarted`, `sim.isSessionFinished` | bool | L:5382 |
| `sim.timeToSessionStart` | "ms, or -1 if not available" | L:5385 |
| `sim.sessionTimeLeft` | "Remaining session time in milliseconds." | L:5386 |
| `sim.currentSessionTime` | ms seit Sessionstart; "Might be negative before a session start" | L:5443 |
| `sim.leaderLapCount` | "Not available in replays yet" | L:5389 |
| `sim.isTimedRace`, `sim.timeRaceEnded`, `sim.timeRaceLastLap`, `sim.leaderLastLap` | bool | L:5409 bis 5418 |
| `sim.isOnlineRace`, `sim.isReplayActive`, `sim.isPaused`, `sim.isLive`, `sim.carsCount` | bool/int | L:5290, 5345, 5339, 5343, 5335 |
| `sim.trackLengthM` | "as defined by AI spline" | L:5390 |
| `sim.pitsSpeedLimit`, `sim.pitWindowStartTime/EndTime` | Pflicht-Boxenfenster (0 = keines) | L:5425 |
| `ac.getSessionName(i)` | Name | L:3576 |

Restrunden eines Autos: kein direktes Feld. Berechnung aus `ac.getSession(sim.currentSessionIndex).laps`, `car.lapCount` (Doku: "Number of completed laps in this session ... including spoiled laps", L:5133) und `car.splinePosition` (L:5028). Bei Zeitrennen `sim.sessionTimeLeft` mit `car.previousLapTimeMs` (L:5132) verrechnen.

### 3c. Pro Auto (`ac.getCar(i)`, Klasse `ac.StateCar` ab L:4926)

| Zweck | Feld (exakt) | Hinweis | Beleg |
|---|---|---|---|
| Mischung (Index) | `car.compoundIndex` | "Index of currently selected tyre compounds." | L:5142 |
| Mischung (Name) | `car:tyresName()` bzw. `ac.getTyresName(i)` (kurz), `car:tyresLongName()` bzw. `ac.getTyresLongName(i, -1, includePostfix)` | `compoundIndex = -1` meint die aktuell gewählte | L:7727; L:3064, 3077 |
| Liste der Mischungen | kein Zähler im SDK. Schleife `ac.getTyresName(i, k)` ab k = 0 bis Ergebnis `nil` (Vermutung: `nil` bei fehlender Mischung, Doku sagt nur "If there is no such car, returns nil"); oder `ac.getTyresIndex(i, 'S')` (-1 wenn nicht vorhanden) | | L:3064, 3070 |
| Verschleiß | `car.wheels[k].tyreWear` ("from 0 to 1", ob 0 neu oder 1 neu: SDK sagt es nicht; Vermutung: 0 = neu) , `tyreVirtualKM`, `tyreGrain`, `tyreBlister`, `tyreFlatSpot` | k = 0 bis 3 (FL, FR, RL, RR) | L:4866 bis 4870 |
| Reifentemperatur | `wheels[k].tyreCoreTemperature`, `tyreInsideTemperature`, `tyreMiddleTemperature`, `tyreOutsideTemperature`, `tyreOptimumTemperature` (°C) | | L:4874 bis 4878 |
| Reifendruck | `tyrePressure`, `tyreStaticPressure` | | L:4872 |
| Reifenschaden | `wheels[k].isBlown` | | L:4920 |
| Sprit | `car.fuel` (Liter), `car.maxFuel` (Liter), `car.fuelPerLap` ("Zero until value is available. Physics-only") | `physicsAvailable` für KI-Autos offline vermutlich true; unverifiziert | L:5004, 4933, 5171 |
| In Box | `car.isInPit` ("parked in its pit stop place"), `car.isInPitlane` ("in pits area") | | L:5057, 5056 |
| Wartungsarbeiten | `car.isRefueling`, `car.isChangingTyres`, `car.isRepairing` | Doku-Typ steht fälschlich als `string`, Beschreibung "Car is in pits and is currently being ..."; Typ unklar (Vermutung: boolean) | L:4972 bis 4974 |
| KI-Boxenwunsch | `car.isRequestingPitStop`, `car.isAIGoingToPits`, `car.aiLapsLeft`, `car.isAIUsingRainTyres` | | L:5058, 5041, 5039, 5040 |
| Anzahl Stopps | nicht vorhanden. Selbst zählen: Übergang `isInPit` false -> true, oder `ac.onTyresSetChange` | | (keine Fundstelle) |
| Rundenzeiten | `car.previousLapTimeMs`, `car.bestLapTimeMs`, `car.lapTimeMs` (laufende Runde), `car.currentSplits[k]`, `car.lastSplits[k]`, `car.bestSplits`; Gültigkeit `car.isLastLapValid`; Ereignis `ac.onLapCompleted` | | L:5132, 5131, 5129, 5042 |
| Position | `car.racePosition` (1 = Erster), `car.splinePosition` (0 bis 1), `car.drivenInRace` (m), `car.lapCount` | | L:5136, 5028, 5137, 5133 |
| Abstand | `ac.getGapBetweenCars(carMain, carOther)`: Sekunden, im Rennen aus gefahrener Strecke und Tempo von `carMain`; "If main car is ahead ..., value will be negative." | sonst Differenz der Bestzeiten | L:3944 |
| KI? | `car.isAIControlled` ("True if car is controlled by AI (or that autopilot thing)"), `car.isUserControlled`, `car.isRemote`, `car.aiLevel`, `car.aiAggression` ("-1 if there is no AI") | | L:5051, 5037, 5038 |
| Sonstiges | `car.isRetired`, `car.isRaceFinished` ("non-race sessions are never marked as finished"), `car.engineLifeLeft`, `car.gearboxDamage`, `car.damage[0..4]`, `car.speedKmh`, `car.restrictor`, `car.year`, `car.isOpenWheeler`, `car.isRacingCar` | | L:5059, 5073, 5019, 5023, 5021 |
| Kennung | `ac.getCarID(i)` (Ordnername), `ac.getCarName(i, mitJahr)`, `car:id()`, `car:name()`, `car:brand()`, `car:driverName()`, `car:driverTeam()`, `car:skin()` | | L:3082 bis 3098; L:7727 ff. |

`ac.StateCar.physicsAvailable` (L:5145): "Cars in replays, or remote cars online do not have regular physics component running, so some data will be missing." Felder mit "Physics-only" sind für Offline-KI-Autos voraussichtlich gefüllt (Vermutung).

---

## 4. Mischungsnamen und -typen eines fremden Autos

- Namen: `ac.getTyresName(carIndex, compoundIndex = -1)` (Kurzname, "If there is no such car, returns nil"), `ac.getTyresLongName(carIndex, compoundIndex = -1, includePostfix = true)`, `ac.getTyresIndex(carIndex, shortName)` (-1, wenn nicht vorhanden). Beleg L:3064 bis 3077. Funktioniert pro `carIndex`, also für alle Autos im Feld; ob das auch bei Autos mit verschlüsselter `data.acd` gilt, steht nicht ausdrücklich da. Namen kommen aus AC selbst (also aus der geladenen Physik), nicht aus einer Datei, daher Vermutung: ja.
- Rohdaten: `ac.INIConfig.carData(carIndex, 'tyres.ini')` (L:7054). Doku: "Load car data INI file. Supports 'data.acd' files as well. Returned files might be tweaked by things like custom physics virtual tyres. To get original file, use `ac.INIConfig.load()`. Returned file can't be saved." Das deckt `data.acd`-Packs ab (der Nutzer hat im Projekt mit `failures.ini` bestätigt, dass `carData` funktioniert, laut `CLAUDE.md`). Ob Kunos-Originalautos mit verschlüsseltem `data.acd` ebenfalls lesbar sind, ist hier nicht belegt (unbekannt; Vermutung: ja, weil AC sie selbst entschlüsselt).
- Abschnitte iterieren: `ini:iterate('FRONT')` (L:6966, mit `noPostfixForFirst = true` für Abschnitte ohne `_0`) oder direkt `ini.sections` (L:6930). Schlüssel `NAME`, `SHORT_NAME` stehen in `tyres.ini` je Mischungsabschnitt (AC-Standardaufbau `[FRONT]`, `[FRONT_1]` ..., Wissen aus AC, nicht aus dem SDK belegt).
- Typ (Slick/Regen): Wiki `Cars-–-Tyre-Types.md`: Parameter `TYPE_HINT` neben `NAME`/`SHORT_NAME` in `tyres.ini`. Werte `TREADED`, `VINTAGE_PERFORMANCE`, `RACING_TREADED`, `SLICK`, `SEMISLICK`, `RAIN`, `GRAVEL`, `ICE`. Fehlt der Hinweis, rät CSP aus dem Namen; "fallback tyre type is always a slick". `RAIN`: "actual rain tyres (if any present, CSP won't generate rain tyres)". Wichtig: Wenn ein Auto keine eigene Regenmischung hat, kann CSP eine erzeugen (Vermutung zur Indexlage: dann hängt sie vermutlich hinten an die Liste, unbelegt). Für den Renningenieur also je Mischung `TYPE_HINT` lesen und, falls leer, Namen heuristisch bewerten.
- Es gibt keine API-Funktion, die den Typ einer Mischung direkt liefert.

---

## 5. Ereignisse, Callbacks, Hintergrundbetrieb

| Ereignis | API | Hinweise | Beleg |
|---|---|---|---|
| Sessionstart | `ac.onSessionStart(callback(sessionIndex, restarted))` | "Doesn't get triggered at the start of the race (Lua scripts load when the first session is already up and running ...)!" Also beim Laden den Zustand selbst auslesen (`sim.currentSessionIndex`, `sim.raceSessionType`). | L:3827 |
| Rundenende | `ac.onLapCompleted(carIndex or -1, callback(carIndex, lapTime, valid, cuts, lapsCount, splits, lineCrossTime))` | "-1 for an event to be called for all cars" | L:4076 |
| Reifenwechsel | `ac.onTyresSetChange(carIndex or -1, callback(carIndex, setIndex, shortName, longName))` | feuert bei Mischungswechsel; "for physics scripts ... might come a few frames late" | L:3841 |
| Auto springt/Reset | `ac.onCarJumped(carIndex or -1, cb)` | auch Teleport in die Box | L:4064 |
| Kollision | `ac.onCarCollision(carIndex or -1, cb)` | nur beim Beginn der Kollision | L:4083 |
| Streckenpunkt | `ac.onTrackPointCrossed(carIndex or -1, progress, cb(carIndex, timeMs))` | "Won't be triggered if car is in pitlane or recently jumped." | L:3821 |
| Boxenstopp | KEIN eigenes Ereignis. Selbst erkennen: `car.isInPit`/`isInPitlane`-Übergang im `script.update`, plus `onTyresSetChange` | | (keine Fundstelle) |
| Timer | `setTimeout(cb, delay, uniqueKey)`, `setInterval(cb, period, uniqueKey)` | laufen nur, wenn das Script läuft; Callbacks vor `update()`, höchstens einmal pro Frame | L:6752, 6763 |
| Aufräumen | `ac.onRelease(cb, item)`, `ac.onLuaScriptDisposal(cb)` | | L:5668, 3910 |

Hintergrundbetrieb:

- Manifest `[CORE] LAZY` (Kommentar in `app-csp-defaults/*/manifest.ini`, z. B. `TimeShift`): NONE (oder 0, Standard) = "load script when Assetto Corsa is loading, run it until it's closed"; PARTIAL (1) = erst beim ersten Öffnen laden, danach laufen lassen; FULL (2) = beim Schließen aller Fenster vollständig entladen (Zustand geht verloren, nur `ac.storage`/`ac.store`/`ac.connect` bleiben). Für den Renningenieur also `LAZY = NONE` (oder `PARTIAL`, dann muss das Fenster einmal geöffnet werden). `InternetRadio` begründet NONE mit "always running".
- `script.update(dt)` ist die Hauptschleife (L:4703 zeigt `function script.update(dt)` als Beispiel); REL nutzt sie ohne Fenster-Abhängigkeit (`REL:693`), seine `manifest.ini` hat KEINEN `[CORE]`-Block (also Standard NONE). Dass `update` bei geschlossenem Fenster tatsächlich weiterläuft, sagt das SDK nicht ausdrücklich; Vermutung, durch REL im Spiel zu bestätigen (Test T2 sieht Log-Ausgaben).
- Weitere manifest-Einträge in den Beispielen: `FUNCTION_MAIN`, `FUNCTION_SETTINGS`, `FUNCTION_ON_HIDE`, `FLAGS` (z. B. `FIXED_SIZE`, `HIDDEN_ONLINE`, `NO_SCROLLBAR`, `SETTINGS`), `MIN_SIZE`, `SIZE`, `ICON`. Ein "Hintergrund-Skript"-Eintrag wie `FUNCTION_ON_BACKGROUND` kommt nicht vor.
- `ac.startBackgroundWorker(...)` und `physics.startPhysicsWorker(script, data, callback)` (L:14984; läuft mit 333 Hz, "very limited physics API") sind für den Zweck zu schwer; nicht nötig.

---

## 6. Was es laut SDK NICHT gibt

- Streckengrip setzen: nein. `sim.roadGrip` ist nur lesbar (L:5365). Pro Auto kann man Grip nur mit `physics.setGripDecrease` senken (L:14777) oder `setExtraAIGrip` anheben/senken (L:15207). `ac.setTrackCondition(key, value)` (L:15871) setzt nur eigene Bedingungs-Eingänge (für Licht, Audio, Materialien), nicht den Regen oder die Haftung.
- Wetter ändern aus einer App: nein. Funktionen mit Wetterbezug in `ac_apps`: `ac.setWeatherTimeMultiplier(multiplier)` ("Affects offline races only", L:15599), `ac.setWeatherTimeOffset(offset, instant)` ("Affects offline races only", L:15606), `ac.setWeatherExactUTC0Timestamp(time, explicitDate)` ("Affects offline races only", "Can't be reverted", L:15595), `ac.overrideReplayConditions(set)` (nur Replays, L:15610), `ac.forceSnow()` (L:15321). Regen steuern kann nur ein WeatherFX-Controller-Script (Bibliothek `ac_wfx_controller`): `ac.setConditionsSet(c)` (L:9715, "First version: rain wetness should get to 100% when rain starts, and water should try and get to rain intensity with a delay. 50% is for an average rain.") und `ac.setConditionsSet2(c)` (L:9720, "Second version: rain wetness should match rain intensity (with a delay) and water only controls puddles amount ... 20% is for an average rain"). Beispiel-Controller: `acc-extension-config/weather-controllers/base/controller.lua` (nutzt `weatherUtils.setRainIntensity`, "Sets conditions from race parameters, nothing dynamic"). Ein Wetter-Controller wird über den Launcher/CM ausgewählt (`WEATHERFX_LAUNCHER_CONTROLLED=1` in `data_manifest.ini`), nicht aus einer App. Ob ein Controller-Script und eine App Daten austauschen können (z. B. `ac.store`/`ac.connect`), wurde nicht geprüft.
- KI-Boxenstrategie direkt setzen (geplanter Stopp in Runde N mit Reifensatz X und Tankmenge): nein. Bausteine: `setAIPitStopRequest`, `setAILapsToComplete`, `setAITyres`, `setAIRainTyres`. Tankmenge nach dem Stopp: nur `physics.setCarFuel` (L:14757), ob die KI-Boxenroutine das überschreibt: unbekannt.
- Stoppzähler, Boxenstandzeit, Boxenstrafen für KI, Reifenverschleiß-Faktor setzen (nur `setTyresVirtualKM`), Blister/Grain setzen: nein.
- Gas/Bremse direkt für fremde Autos überschreiben: nein (nur Lenkung `physics.overrideSteering`). Indirekt: `setAIThrottleLimit`, `setAITopSpeed`, `setAIStopCounter`, `setAIBrakeHint`, `setAIBrakeMistake`, `setAITractionMistake`.
- `setCarPenalty` und `forceUser*`/`overrideUserSteering` wirken nur auf das Nutzerauto.
- Custom-AI-Weg (extern, Wiki `Other-Things-–-Custom-AI.md`): braucht `[_EXTRA_PERMISSIONS] ALLOW_CUSTOM_AI_MANIPULATION=1` in der Strecke und `new_behaviour.ini CUSTOM_AI ENABLED=1`, externe Prozesse über Shared Memory; kein Lua-Weg.
- Neueres öffentliches SDK: `acc-lua-sdk` enthält nur Kopfdateien (`common/ac_physics_ai.lua` hat 2 Zeilen, keine Funktionsliste); darin keine zusätzlichen Informationen zu den gefragten Funktionen. Unterschiede zur Nutzerkopie: keine feststellbar.

---

## 7. Punkte, die nur ein Test im Spiel klärt

1. `physics.allowed()` für Apps: Wert pro Strecke (Test T2). Ohne `true` sind alle Schreibfunktionen wirkungslos oder nicht verfügbar (nicht dokumentiert, welches von beidem). Ob der Aufruf bei `false` einen Fehler wirft oder still ignoriert wird: unbekannt, daher `pcall` verwenden (wie `REL:632` ff.).
2. Wirkt `setAIPitStopRequest(i, true)` im Rennen sofort (KI biegt in der nächsten Boxeneinfahrt ab, auch in Runde 1 oder vor der ersten Zeitmessung)? Wie lange hält die Sperre bei `false` ("for a short time")? Setzt `isRequestingPitStop`/`isAIGoingToPits` sich auf true?
3. Wechselt die KI nach `setAITyres(i, k)` wirklich den Satz, auch auf der Strecke, oder wird der Wert erst in der Box beim Stopp übernommen? Bleibt der Wert nach dem Stopp erhalten oder überschreibt die KI-Routine ihn? Was meint "resetting damage" (Reifenverschleiß auf neu?)
4. Gleicher Test für `setAIRainTyres(i, true/false)`: wählt die KI dann automatisch die richtige Regenmischung (welcher Index, auch bei Autos ohne eigene Regenmischung mit von CSP erzeugten Regenreifen)? Zeigt `isAIUsingRainTyres` es an?
5. Wann entscheidet die KI von sich aus auf Regen (Schwelle für `rainWetness`/`rainWater`/`rainIntensity`, falls Standardverhalten)? Das Standardverhalten sollte vor dem Eingriff protokolliert werden.
6. `setAILapsToComplete` und `aiLapsLeft`: Zusammenspiel mit `setAIPitStopRequest` und mit dem eigenen Sprit-/RARE-Verhalten.
7. Welche Werte `rainIntensity`, `rainWetness`, `rainWater` bei der WeatherFX-Installation des Nutzers liefern (Modell 1 oder 2 von `setConditionsSet`) und wie sie sich bei Regenbeginn und -ende verlaufen. Welche Schwellen taugen für Slick, Inter, Regen (empirisch aus `wheels[k].waterThickness` und Rundenzeiten).
8. `setAICaution` (0 bis 16, "Experimental"), `setAILevel` (0 bis 2, Widerspruch zum Lesefeld 0 bis 1), `setAIAggression` (Faktor 0,95): tatsächliche Wirkung auf Abstand, Bremspunkte und Fehlerquote. Eigener Faktor für "vorsichtiger im Nassen" muss erst kalibriert werden.
9. `setAIBrakeMistake`/`setAITractionMistake`: Wirkung in Nässe, Dauer und Stärke (Bereich von `severity` nicht dokumentiert), ob die KI sich danach fängt.
10. `setGripDecrease` und `setExtraAIGrip` bei KI: Wirkung, ob die RARE-App oder eigene Logik denselben Wert überschreibt (zwei Apps, die dieselbe Funktion pro Frame setzen, konkurrieren; Reihenfolge der Apps unbekannt).
11. Ob `script.update` ohne offenes Fenster mit `LAZY = NONE` weiterläuft (Log-Beweis genügt).
12. Wie sich die App zu RARE verhält: RARE setzt laut `CLAUDE.md` Qualifying-KI-Level 100 %, Sprit und gestaffelte Out-Laps; gegenseitiges Überschreiben bei `setAILevel`, `setCarFuel`, `setAIPitStopRequest` prüfen.
13. Verfügbarkeit von `car.fuelPerLap` und anderen "Physics-only"-Feldern für KI-Autos im Einzelspieler (nicht `nil`/0).
14. Ob `ac.getTyresName(i, k)` für nicht vorhandenes `k` `nil` liefert (Mischungsliste), ob `ac.INIConfig.carData(i, 'tyres.ini')` bei Kunos-Autos mit verschlüsselter `data.acd` funktioniert, und welche `TYPE_HINT`-Werte die F1-Mods tatsächlich setzen (Stichprobe über `Tools/` oder Spielordner; im Repo liegen keine `tyres.ini` der Mod-Autos).
15. Ob `onTyresSetChange` auch beim Reifenwechsel der KI in der Box feuert (Hilfe für Stopp-Zähler).
16. Online-Verhalten ist für das Projekt irrelevant (Nutzer fährt offline), sollte die App aber bei `sim.isOnlineRace` abschalten (wie Unbound).

## Quellenverzeichnis (gelesen)

- `Tools/csp-reference/lua-sdk/ac_apps/lib.lua` (und Stichproben in `README.md`, `ac_wfx_controller/lib.lua`, `ac_new_modes/lib.lua`, `ac_tools/lib.lua`)
- `Tools/csp-reference/VERSION.txt`
- `gh/acc-lua-sdk/common/ac_physics_unrestricted.lua`, `ac_physics_ai.lua` (öffentliches SDK, nur Köpfe)
- `gh/app-csp-defaults/` (`Unbound`, `PocketTechnician`, `TimeShift`, `InternetRadio`: Manifeste und `physics.*`-Aufrufe)
- `gh/acc-extension-config/lua/new-modes/driver-interview/mode.lua`, `weather-controllers/base/`
- Wiki: `Tracks-–-General-extended-physics-options.md`, `Tracks-–-Enabling-extended-physics.md`, `Tracks-–-Conditions.md`, `Cars-–-Tyre-Types.md`, `Other-Things-–-Custom-AI.md`, `Misc-–-Server-extra-options.md`
- Projekt: `Gameplay Mods/mechanical-failures/app/reliability/{manifest.ini,reliability.lua}`, dessen `README.md`, `Car Mods/f1-mod-fixes/TEST_technik.md`, `CLAUDE.md`
