# Regenphysik in CSP: Nässe, Reifentypen, Intermediate und Regenreifen

Stand: 2026-12-04. Recherche für die Lua-App "Renningenieur" (KI bei Regen an die Box holen, Reifen wählen lassen). Nichts im Spiel getestet.

## Kurzfassung

- Die Regenphysik (Nassgrip-Gesetz) hängt an CSPs "extended physics" des Autos (`car.ini [HEADER] VERSION=extended-N`) und am Assist "Rain physics" (`assists.ini [ASSISTS] _EXT_RAIN_PHYSICS`, Vorgabe 1). Ohne extended physics keine saubere Regenphysik und keine erzeugten Regenreifen (Beleg 1.1, 1.2).
- Die offizielle Doku nennt keine Formel. Bekannt sind nur die Größen (rainIntensity, rainWetness, rainWater, Wasserhöhe je Rad `waterThickness`) und die Reifentypen. Die Rechenregel selbst ist unbekannt (Punkt 1.3).
- Reifentyp: `TYPE_HINT` in `tyres.ini`, je Mischungsabschnitt (`[FRONT_n]`/`[REAR_n]`), Werte `SLICK`, `SEMISLICK`, `RAIN` (Alias `WET`), `TREADED`, `RACING_TREADED`. Es gibt keinen eigenen Intermediate-Typ; CSP behandelt ihn als SEMISLICK.
- Ohne `TYPE_HINT` rät CSP aus `NAME`/`SHORT_NAME` (Teilstrings "rain", "wet", "int", "semi"); Rückfall ist immer SLICK, "terrible on anything wet".
- Ein Auto mit nur Slicks und extended physics bekommt von CSP automatisch eine Regenmischung ("Rain"/"WET") angehängt, kopiert vom weichsten Slick. Intermediate erzeugt CSP nicht.
- Mischungen am Ende anhängen (Indizes zusammenhängend, Front und Heck gleich). Hartkodierte Mischungsnummern, zum Beispiel in RARE, bleiben dann gültig.
- Lua: Typ nicht direkt lesbar. Weg: `ac.INIConfig.carData(i,'tyres.ini')` (liefert die von CSP ergänzte Fassung) oder eigene Zuordnung wie RARE. Nässe: `ac.getSim().rainIntensity/rainWetness/rainWater`, Rad: `waterThickness`. KI: `physics.setAIRainTyres`.

Quellenlage: Belege mit "Wiki" sind offizielle CSP-Doku, "SDK" das Lua-SDK des Nutzers, "R:" ist rustyAC (Fremdprojekt, abgeleitet aus Dekompilat von CSP 0.3.2-preview2, Build 4305; der Nutzer fährt Build 4210), siehe Abschnitt "Quellen".

---

## 1. Wie wirkt Nässe auf den Grip

### 1.1 Gilt es für alle Autos? Braucht es extended physics?

- Wiki: "all physics extensions require specifically modified car data" (`Cars-–-Enabling-extended-physics.md:1`), Schalter ist `VERSION=extended-N` in `car.ini` (`:9-14`).
- Content Manager (Quelltext, `actools/AcManager.Controls/Helpers/FancyHints.cs:130-133`): Hinweis "Try with extended physics enabled: With it, CSP can use rain physics properly and will generate rain tyres for cars that need them." CM zeigt ihn bei Regenwetter für Autos ohne extended physics (`AcManager/Pages/Drive/QuickDrive.Conditions.cs:166-168`). Das ist die deutlichste Aussage: ohne extended physics keine ordentliche Regenphysik.
- R: Das Nassgrip-Gesetz hängt am Byte `ext+0xb4` des Auto-Objekts; dieses Objekt gibt es nur für extended Autos (`docs/csp/physics_tyres_suspension.md:16, 29, 44, 266`, Interpretation des Dekompilats). Die Erzeugung der Regenmischung ist per Code an `extended` gebunden (`tyre_gen.rs:381-388`, `generate()` gibt bei nicht-extended sofort zurück).
- Gegenstimme in R: `docs/csp/physics_config_and_api.md:715` schreibt "Virtual rain compound appended to every car ... always". Das widerspricht dem Code in `tyre_gen.rs`; ich folge dem Code und dem CM-Hinweis. Verhalten eines nicht-extended Autos im Regen: unbekannt, im Spiel prüfen.
- Global für alle Autos: `extension/config/general.ini [PHYSICS_EXPERIMENTS] EXTENDED_PHYSICS=1` ("Use extended physics for all cars and tracks", Vorgabe 0; `gh/acc-extension-config/config/general.ini:104-106`).
- Per CM: Quick Drive hat die Option "Use extended physics" je Auto (Einstellung dazu: Settings/Drive "Allow to use patch car's data to activate extended physics"). CM setzt dabei vorübergehend `VERSION=extended-N` in der `car.ini` und sichert `data.acd` als `data.acd~cm_bak_ep` (`actools/AcManager.Tools/Objects/CarObject.CustomData.cs:47-98`, `AcManager/Pages/Settings/SettingsDrive.xaml:263-269`, `AcManager/Pages/Drive/QuickDrive.xaml:968-982`). Fallstrick: das fasst die `data.acd` des Mods an.
- Die F1-Mods des Nutzers: `cim_2008_bmw_sauber` hat `VERSION=extended-1` (`Gameplay Mods/mechanical-failures/reference/cim_2008_bmw_sauber/data/car.ini:2`). Porsche 956: `extended-2`. Für die übrigen F1-Autos der Sammlung ungeprüft; die Kopfzeile der jeweiligen `car.ini` ist zu prüfen.
- Schalter "Rain physics": in `data_manifest.ini [ASSISTS] _EXT_RAIN_PHYSICS = 'Rain physics', 1` (`gh/acc-extension-config/config/data_manifest.ini:58-60`, Vorgabe 1, versteckter Launcher-Assist). R: wird aus `assists.ini [ASSISTS]` gelesen (`docs/csp/physics_powertrain_aero.md:224, 241`; vermutlich `Documents\Assetto Corsa\cfg\assists.ini`, vom Launcher geschrieben). Wo CM den Schalter anzeigt: unbekannt (Vermutung: Assist-Panel). Für Server: `DISABLE_RAIN_PHYSICS` (`Misc-–-Server-extra-options.md:45`), für Tests `[RAIN_PREVIEW] WITH_PHYSICS` (`:309-313`). Mit `physics.setAssists` lässt er sich nicht setzen (Feldliste `lua-sdk/ac_apps/lib.lua:11255`).

### 1.2 Welche Größen

- Wetter-Bedingungen (`lua-sdk/ac_apps/lib.lua:5369-5371`, `7637-7639`): `rainIntensity` (0 bis 1, "0.5 for a good heavy-ish rain"), `rainWetness` ("quickly goes to 1 as rain starts pouring, quickly goes to 0 when rain stops"), `rainWater` ("Amount of puddles, should slowly move towards rainIntensity value"). Wiki bestätigt (`Tracks-–-Conditions.md:165-169`): RAIN, RAIN_WETNESS ("quickly raises to 1 as rain starts"), RAIN_WATER ("slowly rises to track intensity and stays, defines puddles").
- Standard-Controller (`sdk/acc-lua-internal/lua-shared/sim/weather.lua:19-37, 116-123`): Intensität je Wettertyp (LightRain 0,05; Rain 0,1; HeavyRain 0,2; Thunderstorm 0,5), `rainWetness = rainIntensity`, `rainWater = sqrt(rainIntensity)`. Der Wetter-Controller des Nutzers (CM/Sol) kann anders rechnen.
- Pro Rad: `wheel.waterThickness` "Water thickness in meters" (`lua-sdk/ac_apps/lib.lua:4894`); `wheel.surfaceGrip` "Grip of the surface below the wheel" (`ac_car_cphys/lib.lua:4555`).
- Pfützen entstehen nur auf Materialien, die die Strecke als `PUDDLES_MATERIALS` markiert (`Tracks-–-RainFX.md:3, 14-16`); `LINES_MATERIALS` (Fahrbahnmarkierungen) sollen später "much slippier" werden (`:7`). Strecken ohne RainFX-Konfiguration können sich daher anders verhalten (Vermutung).
- Fahrlinie: RainFX trocknet die Ideallinie durch fahrende Autos ("racing line", `gh/acc-extension-config/config/rain_fx.ini:40-48`; `physics.exportRacingLine` in `lua-sdk/ac_apps/lib.lua:11225`). Debug-Linien `ac.PhysicsDebugLines.WetSkidmarks` "Marks left by tyres reducing grip in rain" (`:12639`).

### 1.3 Formel und Prinzip (nur teilweise bekannt)

- Offizielle Doku: keine Formel. Aus dem Reifentyp folgt nur qualitativ: SLICK "terrible on anything wet", SEMISLICK "some difficulties on wet surfaces", RACING_TREADED "can channel water away", TREADED "good at driving on water" (`Cars-–-Tyre-Types.md:5-9`).
- Wasserverdrängung: Schlüssel `TREAD_COVER` (Anteil Rillen), `TREAD_DEPTH` (m), `TREAD_CLEAR_K` in `tyres.ini`. Wiki nennt nur die ersten beiden, im Thermal-V4-Beispiel: `TREAD_DEPTH=0.01 ; tread section depth in meters, do not include line for slick tires`, `TREAD_COVER=0.3 ; ratio (%/100) of valleys in tread, now used for surface convection calculations` (`Cars-–-Tyre-Thermal-Models.md:31-32`). `TREAD_CLEAR_K` und die Vorgaben stehen nur in R (`tyre_gen.rs:120-136`, `tyre_compound.rs:209-211`; Vorgaben ohne Eintrag: COVER 0, DEPTH 0,007, CLEAR_K 2,0). Bedeutung von CLEAR_K: Vermutung "Wasserabfuhr-Wirkungsgrad".
- Lua-Hinweis: `ac.setRainTreadEfficiencyMultiplier(wheel, value)` "Alters tread efficiency at moving water away for unusual cases" (`lua-sdk/ac_car_cphys/lib.lua:9520-9523`). Es gibt also eine Größe "Wasserverdrängung des Profils", die gegen die Wasserhöhe `waterThickness` wirkt. Aquaplaning ist als Begriff nirgends dokumentiert; dass tiefes Wasser bei geringer Verdrängung Grip kostet, ist die naheliegende Lesart (Vermutung).
- R (Dekompilat, Interpretation, unbestätigt): in `Tyre::stepDirtyLevel` wird, wenn der Regen-Schalter des Autos gesetzt ist, ein Faktor auf Fx, Fy, Dy, Dx multipliziert: `1 + [(0.025 - T^2*2.44e-5) - 0.5*(1-g) + T^2*(1-g)*4.88e-4] * (1 - s^2)` mit `g` = dynamischer Streckengrip, `T` = unbekannte Größe der Physik-Engine (+0x104), `s` = logistische Funktion eines Reifenfelds (`docs/csp/physics_tyres_suspension.md:44`). R selbst schreibt, die Formel brauche noch Aufzeichnungen im Nassen (`:319`). Für T = 32 wird der Faktor unabhängig von g gleich 1; was T und das Reifenfeld sind, ist unbekannt. Nicht als Rechengrundlage verwenden; sie zeigt nur, dass es eine Abhängigkeit von Streckengrip und einer Temperatur gibt (Temperatur-Effekt: nur so belegt).
- Streckengrip `ac.getSim().roadGrip` ("Current track grip from 0 to 1", `lua-sdk/ac_apps/lib.lua:5365`) kommt aus Launcher-Streckenzustand (`ac.TrackConditions`, `:7593-7598`); ob Regen ihn absenkt, ist nicht dokumentiert (unbekannt).
- KI: bekommt von CSP 120 % Zusatzgrip (`ac.setExtraAIGrip`, "120% by default", `lua-sdk/ac_car_cphys/lib.lua:9965-9967`); das gilt vermutlich auch im Nassen (Vermutung), wodurch KI-Autos im Regen zu schnell sein können.

---

## 2. Reifen als Slick, Semislick, Intermediate, Regenreifen kennzeichnen

### 2.1 Wo

In der `tyres.ini` der Autodaten (also in `data.acd`), im Abschnitt der jeweiligen Mischung, neben `NAME` und `SHORT_NAME` (Wiki `Cars-–-Tyre-Types.md:3`; praktisches Beispiel mit `TYPE_HINT=SLICK` in `[FRONT]`/`[REAR]`: Fremd-Mod ohne Vorrang als Quelle, `ohyeah2389/Modular-Kart` `Source/base/data/tyres.ini:36-39, 119-122`, geprüft). `ext_config.ini` kennt `TYPE_HINT` nicht (nicht in `_doc_config_cars.ini` und im Wiki gefunden).

### 2.2 Schlüssel und Werte

| Schlüssel | Werte / Bedeutung | Beleg |
|---|---|---|
| `TYPE_HINT` | `TREADED` (Straße), `VINTAGE_PERFORMANCE`, `RACING_TREADED`, `SLICK`, `SEMISLICK`, `RAIN`, `GRAVEL`, `ICE`; zusätzlich Alias `WET` für RAIN | Wiki `Cars-–-Tyre-Types.md:5-14`; Alias `WET`: R `tyre_gen.rs:81`, `config.rs:279` |
| `TYPE_HINT_MODIFIER` | nur für GRAVEL (`RALLY1`) und ICE (`RALLY`) | Wiki `:12, 14` |
| `TREAD_COVER` | Rillenanteil 0 bis 1; Vorgabe ohne Eintrag 0 | Wiki Thermal `:32`, R `tyre_compound.rs:209` |
| `TREAD_DEPTH` | Profiltiefe in m; Vorgabe 0,007 | Wiki Thermal `:31`, R `:210` |
| `TREAD_CLEAR_K` | Wasserabfuhr-Faktor (Bedeutung Vermutung); Vorgabe 2,0 | nur R `:211`, `tyre_gen.rs:133` |
| `GRIP_MULT`, `GRIP_MULT_X`, `GRIP_MULT_Y` | Grip-Multiplikator je Mischung, Vorgabe 1 (nicht im Wiki, nur im Dekompilat; im Build 4210 ungeprüft) | R `tyre_compound.rs:212-214` |
| `[_EXTENSION] GENERATE_EXTRA_TYRES` | 0 verbietet das automatische Anhängen von Regen-/Eisreifen; fehlt = an | R `tyre_gen.rs:389-395`, `config.rs:310-311` |
| `_VIRTUAL_ORIGIN` | von CSP gesetzt an erzeugten Mischungen (Quellmischung); wird beim Laden gelöscht und neu erzeugt, nicht selbst setzen | R `tyre_gen.rs:241-256, 385` |
| `ac.setRainTreadEfficiencyMultiplier` | Lua, siehe 1.3 | SDK |

Es gibt keinen dokumentierten eigenen Intermediate-Wert. Die Namensregel von CSP ordnet "intermediate"/"int" dem Typ SEMISLICK zu (R `tyre_gen.rs:96`, `config.rs:286-287`). Ob SEMISLICK mit Rillenwerten eines Intermediates das Gewünschte tut, ist offen.

### 2.3 Vorgaben, die CSP für Rillenwerte je Typ setzt (R, nur bei extended Autos und nur wenn `TREAD_COVER` fehlt)

| Typ | TREAD_COVER | TREAD_CLEAR_K | TREAD_DEPTH |
|---|---|---|---|
| TREADED (1) | 0,35 | 2,0 | 0,008 |
| VINTAGE / RACING_TREADED (2, 3) | 0,25 | 1,0 | 0,008 |
| SEMISLICK (4) | 0,15 | 1,0 | 0,006 |
| SLICK (5) | keine Zeile (also Vorgabe COVER 0) | | |
| RAIN (6) | 0,35 | 3,0 | 0,007 |
| GRAVEL / ICE (7, 8) | 0,35 | 3,0 | 0,02 |

Beleg: R `tyre_gen.rs:120-136`. Das sind CSPs eigene Schätzwerte; sie dienen als Ausgangspunkt für Intermediate (zwischen SEMISLICK und RAIN).

### 2.4 Was CSP an der erzeugten Regenmischung ändert (R `tyre_gen.rs:241-263`)

Kopie des weichsten Slicks (Auswahl: Name enthält "soft" oder Kurzname "ss" = 3, "super" +1; sonst Slick 2, Semislick 1; `tyre_gen.rs:210-238`) mit: `NAME=Rain`, `SHORT_NAME=WET`, `TYPE_HINT=RAIN`, `TREAD_DEPTH=0.007`, `TREAD_COVER=0.35`, `TREAD_CLEAR_K=3.0`, `GRIP_MULT` x 0,96 (fehlt er: 0,96), `FRICTION_LIMIT_ANGLE` x 1,2, `RELAXATION_LENGTH` x 1,5; im `[THERMAL_*]` des Reifens `FRICTION_K` x 1,6 und `ROLLING_K` x 1,15. Die Grundreibwerte (`DY0`, `DX0`, `DY_REF`, `DX_REF`) bleiben die des Slicks. Das heißt: den Nassnachteil erledigt die Regenphysik über das Profil, nicht ein kleineres Grundgrip (Schlussfolgerung aus dem Code, keine Aussage der Doku).

---

## 3. Auto ohne jede Angabe (typischer F1-Mod nur mit Slicks)

- Wiki (`Cars-–-Tyre-Types.md:1`): "fallback tyre type is always a slick, which can make cars with tyres with unexpected names behave extra slippery during the rain". Es gibt also Namensraten, aber der Rückfall ist SLICK.
- Rateregeln (R `tyre_gen.rs:74-98`, identisch in `config.rs:272-293`; Namen und Kurznamen in Kleinbuchstaben, Teilstringsuche):
  1. Name oder Kurzname enthält "rain" oder "wet" -> RAIN.
  2. Name enthält "street", "road", "oem", "wdt enjoy" oder Kurzname enthält "st", "sv", "oem", "hr" (oder "pilot sport"+"cup 2") -> TREADED.
  3. Name enthält "semi" oder "intermediate" oder beginnt mit "int", Kurzname enthält "sm" oder "int" oder ist genau "i" -> SEMISLICK.
  4. Kurzname "v" oder enthält "gp67" (Name nicht "gp70") -> VINTAGE_PERFORMANCE.
  5. sonst SLICK.
- Folgen für die bestehenden Mods, zum Beispiel Cimmerian 2008: "Bridgestone Wet"/Kurzname "W" wird RAIN (Name enthält "wet"), "Bridgestone intermediate"/"I" wird SEMISLICK, die Slicks bleiben SLICK. Ein Wet-Reifen, dessen Name und Kurzname weder "rain" noch "wet" enthalten (zum Beispiel "Cinturato Blue"/"W"), wäre dagegen SLICK. Ein Kurzname mit "st" (zum Beispiel "ST") wäre TREADED.
- Automatische Regenmischung: nur für extended Autos, wenn kein RAIN-Typ vorhanden und mindestens ein SLICK (oder SEMISLICK ohne TREADED) vorliegt (R `tyre_gen.rs:236-237`, `config.rs:304-314`). Sie wird mit dem nächsten freien Index angehängt (R `:267-275`), im Log "Creating rain tyres from: <Name>" (R `docs/csp/physics_config_and_api.md:441`). Ausnahme: 17 `drm_*`-Autos (Liste `tyre_gen.rs:203`, nicht relevant). Ein vorhandener RAIN-Typ verhindert die Erzeugung (Wiki `Cars-–-Tyre-Types.md:10`). Intermediate erzeugt CSP nicht.
- Slick im Nassen laut Doku: "terrible on anything wet" (Wiki `:8`). Wie schlecht, ist nicht angegeben.
- Bei Regen wählt CSP für den Spieler beim Start automatisch Regenreifen: `rain_fx.ini [BASIC] AUTOSELECT_RAIN_TYRES=1` "at the start of the drive only" (`gh/acc-extension-config/config/rain_fx.ini:10`). Log-Zeilen laut R: "Rain Extension: Found rain tire / Assuming slick tire", "type determined as ..." (`docs/csp/physics_tyres_suspension.md:154`; Wortlaut im eigenen CSP-Log nachsehen).
- Regenreifen ohne TYPE_HINT, aber mit Namen: Beispiel BMW im Repo hat bereits Mischungen 4 "intermediate" (`I`) und 5 "Wet" (`W`) (`Gameplay Mods/mechanical-failures/reference/cim_2008_bmw_sauber/data/tyres.ini:499-501, 619-621`) und trägt dort bereits `TREAD_COVER=0.3`, `TREAD_DEPTH=0.02` (Zeile 661-662, 706-707). Dessen Slick/Inter/Wet unterscheiden sich in `DY0` nur um 7 bzw. 9 Prozent (1,69 -> 1,57 -> 1,54), Thermik und Kurven identisch. Der Wert 0,02 m weicht deutlich von CSPs 0,007 m ab (Schätzung des Mod-Autors oder anderes Verständnis, unbekannt).

---

## 4. Wie liest ein Script Reifentyp und Nässe aus

Alle Felder aus dem SDK des Nutzers (`Tools/csp-reference/lua-sdk/`, CSP preview649), soweit nicht anders angegeben.

- Mischung des Autos: `ac.getCar(i).compoundIndex` (0-basiert, `ac_apps/lib.lua:5142`), `ac.getTyresName(i, idx)` (Kurzname, `:3062-3064`; idx -1 = aktuell), `ac.getTyresLongName(i, idx, includePostfix)` (`:3074-3077`), `ac.getTyresIndex(i, 'W')` (Index zu Kurzname, `ac_car_cphys/lib.lua:3066-3070`), `car:tyresName()`/`car:tyresLongName()` (`:7727-7730`), Event `ac.onTyresSetChange(carIndex, cb)` (`:3841`).
- Reifentyp: kein Feld. Möglich: `ac.INIConfig.carData(i, 'tyres.ini')` ("Returned files might be tweaked by things like custom physics virtual tyres", `ac_apps/lib.lua:7047-7054`), dann `[FRONT_<idx>]` lesen: `TYPE_HINT`, `NAME`, `SHORT_NAME`, `TREAD_*`, `_VIRTUAL_ORIGIN` (R `docs/csp/physics_tyres_suspension.md:286`: liefert die geänderte Fassung inklusive erzeugter Mischungen; ungetestet). Ohne explizites `TYPE_HINT` müsste das Script die Namensregel aus Punkt 3 nachbauen. Verlässlicher: `TYPE_HINT` selbst setzen oder, wie RARE, eine eigene Zuordnung pro Auto führen (`/tmp/claude-0/s/887984619433/scratchpad/agentRare/rare/RARE/src/classes/driver.lua:183-215`: `INTER_COMPOUND`/`WET_COMPOUND` je Auto-ID in `apps/lua/RARE/configs/<carID>.ini`).
- KI-Wahl: `ac.getCar(i).isAIUsingRainTyres` (`ac_apps/lib.lua:5040`), setzen `physics.setAIRainTyres(i, true/false)` "Hint AIs to put rain tyres on or off, overrides default behaviour" (`:15235-15238`). Welche Mischung gewählt wird (die erste RAIN-Mischung? die erzeugte?), ist nicht dokumentiert. Direkt umsetzen: `physics.setTyresCompound(i, wheels, idx)` "circumventing the current setup ... Might cause physics to explode" (`:14817-14821`); `physics.setAITyresHint(i, v)` ändert `ai.ini [TYRES] HINT` (`:15127`). Diese Funktionen brauchen `physics.allowed()` (`:15065`).
- Nässe global: `ac.getSim().rainIntensity`, `.rainWetness`, `.rainWater` (`:5369-5371`), `.roadGrip` (`:5365`), `.ambientTemperature`/`.roadTemperature` (`:5362-5363`). Wettertyp: `ac.WeatherType` (`:212-214`).
- Nässe pro Rad: `ac.getCar(i).wheels[k].waterThickness` (m, `:4894`), `.surfaceGrip`, `.tyreCoreTemperature`, `.tyreOptimumTemperature`, `.tyreWear`; Auto-Nässe `bodyWetness` (nur Optik, `:5127`).
- Schwellenwert aus der Praxis (kein CSP-Wert): RARE sperrt DRS bei `((rainWetness*10000*3.75)+(rainWater*100*12.5))*(rainIntensity/0.003 >= 1) > 40` (`/tmp/claude-0/s/887984619433/scratchpad/agentRare/rare/RARE/src/controllers/race_control.lua:58-62`). Eigenes Maß für "nass" sollte stattdessen mit `waterThickness` und Rundenzeitverlust im Test geeicht werden.
- Testhilfe: Die CSP-Debug-App hat Regler für Wetness und Water (`sdk/acc-lua-internal/included-apps/CspDebug/CspDebug.lua:707-711, 770-771`).

---

## 5. Muster: Intermediate- und Regenreifen-Abschnitt aus einem Slick-Abschnitt

Voraussetzung: `car.ini VERSION=extended-N`. Vorgehen: weichsten Slick-Abschnitt (zum Beispiel `[FRONT_1]`) und `[THERMAL_FRONT_1]` kopieren, an die Enden der Datei setzen, Index fortlaufend vergeben (hier: Auto hat Mischungen 0 bis 3, neue sind 4 und 5). Gleiches für `[REAR_n]`, `[THERMAL_REAR_n]`. Alles Unkommentierte bleibt wie im Quell-Slick. Werte mit "(S)" sind Schätzungen, mit "(CSP)" CSPs eigene Faktoren der erzeugten Regenmischung (Punkt 2.4).

```ini
[FRONT_4]
NAME=Intermediate
SHORT_NAME=I
TYPE_HINT=SEMISLICK                  ; CSP ordnet "intermediate" ohnehin SEMISLICK zu; explizit schützt vor Namensraten
; ... alle Schlüssel des Quell-Slicks (WIDTH, RADIUS, RATE, DAMP, DY0, DX0, DY_REF, DX_REF, PRESSURE_*, FZ0, LS_EXPY/X, FLEX, CAMBER_GAIN, ...)
GRIP_MULT=0.97                       ; (S) zwischen Slick 1,0 und Regen 0,96 (CSP); Schlüssel in Build 4210 ungeprüft
FRICTION_LIMIT_ANGLE=<Slick x 1.1>   ; (S) zwischen 1,0 und 1,2 (CSP)
RELAXATION_LENGTH=<Slick x 1.25>     ; (S) zwischen 1,0 und 1,5 (CSP)
TREAD_COVER=0.25                     ; (S) zwischen SEMISLICK-Vorgabe 0,15 und RAIN 0,35
TREAD_DEPTH=0.005                    ; (S) Meter
TREAD_CLEAR_K=2.0                    ; (S) zwischen 1,0 und 3,0
WEAR_CURVE=<wie Quell-Slick>

[THERMAL_FRONT_4]
; ... Schlüssel des Quell-Slicks
FRICTION_K=<Slick x 1.3>             ; (S) zwischen 1,0 und 1,6 (CSP)
ROLLING_K=<Slick x 1.07>             ; (S)
PERFORMANCE_CURVE=tcurve_inter.lut   ; (S) Kopie der Slick-Kurve, Optimum etwa 15 bis 20 Grad kälter
; (Reale Werte: Optimum Wet und Inter niedriger als Slick; Zahl ist Schätzung)

[FRONT_5]
NAME=Wet
SHORT_NAME=W
TYPE_HINT=RAIN
GRIP_MULT=0.96                       ; (CSP)
FRICTION_LIMIT_ANGLE=<Slick x 1.2>   ; (CSP)
RELAXATION_LENGTH=<Slick x 1.5>      ; (CSP)
TREAD_COVER=0.35                     ; (CSP)
TREAD_DEPTH=0.007                    ; (CSP) Meter
TREAD_CLEAR_K=3.0                    ; (CSP)

[THERMAL_FRONT_5]
FRICTION_K=<Slick x 1.6>             ; (CSP)
ROLLING_K=<Slick x 1.15>             ; (CSP)
PERFORMANCE_CURVE=tcurve_wet.lut     ; (S) Optimum etwa 25 bis 30 Grad kälter als Slick
```

Hinweise:
- Wenn der Wet-Abschnitt `TYPE_HINT=RAIN` trägt, erzeugt CSP keine eigene Regenmischung mehr (Wiki `Cars-–-Tyre-Types.md:10`). Soll CSP die Regenmischung selbst erzeugen und nur Intermediate selbst definiert werden, den Wet-Abschnitt weglassen: CSP hängt dann "Rain/WET" hinter die eigenen Mischungen (Index = Anzahl der Mischungen).
- Wet ohne eigene Zahlen: nichts tun (CSP erzeugt ihn) und nur den Intermediate selbst bauen.
- Wenn Grundwerte `DY0`/`DX0` des Intermediate/Wet wie im BMW 7 bis 9 Prozent unter dem Slick liegen, trifft der Nassnachteil über die Regenphysik zusätzlich: Doppelzählung vermeiden, Größenordnung im Spiel abstimmen (Vermutung, Grund: Punkt 2.4).
- Jede Zahl aus der Tabelle "(S)" ist im Spiel abzustimmen: Rundenzeiten Slick/Inter/Wet bei `rainWater` 0, 0,2, 0,5, 1,0 (CSP-Debug-Regler), Aufwärmzeit, Rutschneigung.
- Nach jeder Änderung `data.acd` neu packen (Projektregel: Original vorher als `.bak`, `data.acd` nicht überschreiben; CLAUDE.md "Konventionen").

---

## 6. Fallstricke

- Indizes: Mischungen sind `[FRONT]`, `[FRONT_1]`, `[FRONT_2]` ... ohne Lücke; CSP zählt, bis ein Abschnitt fehlt (R `tyre_gen.rs:396`, `take_while`); `REAR_n` und `THERMAL_*_n` müssen mitgehen. Neue Mischungen ans Ende, damit bestehende Indizes (RARE-Konfigurationen `SOFT_COMPOUND`/`INTER_COMPOUND`/`WET_COMPOUND`, Standardwert dort 5 und 6; `[COMPOUND_DEFAULT] INDEX`) stabil bleiben. Von CSP erzeugte Regenmischungen bekommen den nächsten Index nach den eigenen; das ändert sich, sobald der Nutzer eine weitere Mischung anhängt.
- Typ-Raten: Kurznamen mit "st" werden TREADED, Namen ohne "wet"/"rain" ohne `TYPE_HINT` werden SLICK. In allen F1-Mods `TYPE_HINT` explizit setzen.
- Doppelte Regenreifen: Hat ein Auto bereits einen RAIN-Typ, erzeugt CSP keinen; hat es keinen, und der Mod führt "Wet" unter einem Namen ohne "wet", legt CSP eine zusätzliche "Rain"/"WET" an (zwei Wets in der Pit-Auswahl).
- Intermediate ist für CSP ein SEMISLICK. Wiki: Semislicks "have some difficulties on wet surfaces" (`:9`). Für sehr nasse Strecken Rillenwerte (`TREAD_*`) mit hoher Priorität mitgeben; ob das reicht, ist offen.
- `ai_tyres.ini`: Abschnitte nach `SHORT_NAME` (BMW: `[I]`, `[W]` mit `MAX_KM`, `Gameplay Mods/.../data/ai_tyres.ini`). Für neue Kurznamen entsprechende Abschnitte ergänzen; was bei fehlendem Abschnitt passiert (zum Beispiel für CSPs "WET"), ist unbekannt.
- KI-Reifenwahl: `AUTOSELECT_RAIN_TYRES` gilt nur für den Spieler beim Start. Wie KI-Autos bei Rennstart und im Boxenstopp ihre Mischung wählen, ist in AC/CSP im Hook `updateTyres` (R `docs/csp/misc_ai_race.md:51-54`) und im Spiel vorgegeben; die in `new_behaviour.ini` genannte `PREFERRED_TYRES` gilt nur für den AI-Flood-Modus (Track Day, Verkehr), nicht fürs Rennen (`gh/acc-extension-config/config/new_behaviour.ini:59`, Abschnitt `[AI_FLOOD]`). Deshalb braucht die App eigene Logik (`physics.setAIRainTyres`, `physics.setTyresCompound`, Boxenstopp auslösen).
- Setup und Pit: Die Reifenwahl im Setup (Spinner "COMPOUND") und im Boxen-Menü leitet sich aus der Anzahl der Mischungen der `tyres.ini` ab; `setup.ini` hat dafür keinen Abschnitt (BMW `setup.ini`: nur Druck-Spinner). `ac.getSetupSpinners()` (`ac_apps/lib.lua:4139`) und `ac.setSetupSpinnerValue("COMPOUND", n)` (`:16149`; RARE benutzt ihn) setzen die Mischung. Reifendruckspannen (`PRESSURE_*` in `setup.ini` BMW 6 bis 28 psi) gelten für alle Mischungen gleich.
- Content Manager: Für "Use extended physics" siehe 1.1 (CM patcht die `car.ini` in `data.acd` und stellt sie nach dem Rennen wieder her; Abbruch könnte die Sicherung `data.acd~cm_bak_ep` hinterlassen).
- Online-Regeln: nicht relevant (Nutzer fährt offline).
- Version: Der Nutzer fährt Build 4210 (preview675). SDK ist preview649 (4184), die Dekompilat-Auswertung bezieht sich auf 4305 (0.3.2-preview2). `GRIP_MULT`, `TREAD_CLEAR_K` und die Namensregeln im eigenen Build prüfen (Log und "View tyres.ini" im Car-Debug).
- TyresFX-Profilbilder: Tyres FX wählt Profiltexturen für Regenreifen nach `SHORT_NAME`/Typ "WET" (`gh/acc-extension-config/config/cars/common/tyre_patterns.ini:5`, `config/cars/generic/generic_rain_tyres.ini`); eigene Mischungen mit anderem Kurznamen zeigen Profil nur, wenn die Autokonfiguration sie nennt. Betrifft nur die Optik.

---

## Offen / nur im Spiel prüfbar

1. Wirkt die Regenphysik bei einem nicht-extended Auto (zum Beispiel einem F1-Mod ohne `extended-` in `car.ini`)? Prüfung: CSP-Log nach "Rain Extension", "Creating rain tyres", "Rain physics" absuchen; Rundenzeit Slick bei `rainWater` 0,5 mit und ohne `extended-`.
2. Genaues Verhalten von Slick, SEMISLICK und RAIN bei verschiedenen `waterThickness` (Zeitverlust, Aquaplaning-Schwelle). Messung: `waterThickness` und Rundenzeiten in einer Lua-Probe mitschreiben; Wetness und Water im CSP-Debug fest vorgeben.
3. Bedeutung von `TREAD_CLEAR_K`, ob `TREAD_DEPTH` real in Metern gemeint ist (BMW 0,02, CSP 0,007), und ob die Grip-Schlüssel `GRIP_MULT`/`GRIP_MULT_X/Y` in Build 4210 wirken.
4. Welche Mischung CSP für `physics.setAIRainTyres(i, true)` wählt, wenn mehrere RAIN- oder SEMISLICK-Mischungen existieren, und wie KI-Autos im Rennen (ohne App) bei Nässe reagieren (`isAIUsingRainTyres` mitloggen).
5. Ob `ac.INIConfig.carData(i,'tyres.ini')` `TYPE_HINT` auch für erzeugte Mischungen liefert und in welcher Reihenfolge (Test: alle Abschnitte `FRONT_n` mit `NAME`, `TYPE_HINT`, `_VIRTUAL_ORIGIN` ins Log schreiben).
6. Wirkt Regen auf `ac.getSim().roadGrip`? Ist der Temperatur-Effekt (T im Dekompilat-Ausdruck, Punkt 1.3) Straßen- oder Lufttemperatur?
7. Wie viel Doppelzählung entsteht, wenn Inter/Wet ein niedrigeres `DY0` haben UND die Regenphysik wirkt (Vergleichsmessung: Wet mit `DY0` wie Slick gegen Wet mit `DY0` minus 8 Prozent, jeweils trocken und nass).
8. Optimale Betriebstemperatur und Aufwärmverhalten von Inter und Wet (reine Schätzung).
9. Ob die übrigen F1-Mods der Sammlung bereits Inter-/Wet-Mischungen tragen (Abschnittsliste der jeweiligen `tyres.ini` prüfen; im Repo liegt nur die Referenz des BMW).

## Quellen

- Wiki (offiziell): `scratchpad/wiki/acc-extension-config.wiki/` (`Cars-–-Tyre-Types.md`, `Cars-–-Tyre-Thermal-Models.md`, `Cars-–-Enabling-extended-physics.md`, `Tracks-–-RainFX.md`, `Tracks-–-Conditions.md`, `Misc-–-Server-extra-options.md`).
- CSP-Konfiguration: `scratchpad/gh/acc-extension-config/config/` (`rain_fx.ini`, `general.ini`, `data_manifest.ini`, `new_behaviour.ini`, `cars/common/tyre_patterns.ini`).
- Lua-SDK des Nutzers (preview649): `Tools/csp-reference/lua-sdk/ac_apps/lib.lua`, `ac_car_cphys/lib.lua`. CSPs eingebaute Lua-Module: `scratchpad/sdk/acc-lua-internal/` (`lua-shared/sim/weather.lua`, `included-apps/CspDebug/CspDebug.lua`).
- Content Manager Quelltext: `github.com/gro-ove/actools` (geklont nach `scratchpad/agentRegen/actools`).
- R = rustyAC, `github.com/thesupersupersigma/rustyAC` (Commit 8fc87a4, geklont nach `scratchpad/agentRegen/ex/rustyAC`): Fremdprojekt, das Assetto Corsa nachbaut und CSP 0.3.2-preview2 (Build 4305) per Dekompilat auswertet (`docs/csp/version.md`). Quellcode und Doku sind dort ausdrücklich als Interpretation (`[interp]`) gekennzeichnet, wo nicht belegt. Es wurde nur gelesen, nichts ausgeführt. Verlässlichkeit: Regeln für Typ-Raten und Regenmischung sind als Code mit Tests nachgebaut (hohe Verlässlichkeit für Build 4305); die Nassgrip-Formel ist ausdrücklich unbestätigt.
- Beispiel-Mod im Repo: `Gameplay Mods/mechanical-failures/reference/cim_2008_bmw_sauber/data/` (`tyres.ini`, `car.ini`, `ai_tyres.ini`, `setup.ini`).
- RARE (bestehende Lua-App): `scratchpad/agentRare/rare/RARE/src/`.
