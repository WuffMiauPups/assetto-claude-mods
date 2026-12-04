-- Technik-Tricks für F1-Autos (CSP-Auto-Physik-Script, Modul): Quali-Modus, F-Duct, Test T1.
-- Wird von tools/technik_script.py als Block in das script.lua der data.acd eingebettet
-- (eigene Markierungszeilen mit Präfix technik-block, lokales Modul __technik, eigener Hook auf script.update/reset;
-- läuft damit neben dem Hook von mechanical-failures/tools/install.py, dort heißt das Modul __failures).
-- Konfiguration: technik.ini im Datenordner des Autos. Fehlt die Datei oder ein Abschnitt, passiert nichts.
--
-- Geprüft gegen Tools/csp-reference/lua-sdk/ac_car_cphys/lib.lua (preview649), Zeilennummern dort:
--   ac.setExtraTorque(torque)              9730  Zusatzmoment am Motor, "added after all the other logic"
--   ac.setWingGain(wingIndex, cd, cl)      9462  überschreibt CD_GAIN/CL_GAIN aus aero.ini
--   ac.accessCarPhysics()                  9384  Rückgabe ac.StateCphysCar (Klasse ab 10138):
--       .rpm 10151, .speedKmh 10149, .gas 10180, .steer 10182 (Einheit dort NICHT angegeben), .limiterInAction 10173
--   car (Global)                           10228 ac.StateCar: .index 4585, .isAIControlled 4693,
--       .steer 4642 (Lenkradwinkel in Grad, Grafik-Thread), :id() 7375 (Ordnername des Autos)
--       .wings[i].cd/.cl 4884/4885/4907 (nur lesen, für die Diagnosezeile)
--   ac.getSim().raceSessionType            5026  (ac.getSim 4411), ac.SessionType.Qualify = 2 (Zeile 901)
--   ac.INIConfig.carData(index, name)      6696  :get(section, key, default) 6580ff (Standardwert bestimmt den Typ)
--   ac.log(...)                            5229
--   script.update(dt) / script.reset()     10237 / 10238 (Aufruf je Physik-Frame, dt etwa 0.003 s)
--
-- ACHTUNG Flügel: mechanical-failures (script/dirty_air.lua, applyGains) ruft ebenfalls ac.setWingGain auf, und
-- zwar für seine vorderen/hinteren Flügel. Beide Module dürfen nie denselben Flügel steuern: sonst überschreibt
-- das spätere im selben Frame das frühere. Der Installer baut den F-Duct deshalb nicht in Autos ein, die den
-- mechanical-failures-Hook tragen.
-- OFFEN bis Test T4: ob setWingGain Multiplikatoren (1 = unverändert, Annahme hier und in dirty_air.lua) oder
-- absolute Werte erwartet. Bei absoluten Werten GAIN_ABSOLUT=1 setzen, sonst stellt der F-Duct den Flügel auf 1.0. Dieses Modul ruft setWingGain nur, solange die Überblendung läuft
-- und einmal beim Zurückkehren auf 1; im Ruhezustand (Faktor 1) fasst es den Flügel nicht an.

local M = {}

local cfg = {
  qualiPS = 0,                 -- [QUALI_MODUS] PS
  testPS = 0, testNurKI = 1,   -- [TEST] EXTRA_PS, NUR_KI
  rpmMin = 5000,               -- Untergrenze der Drehzahl in der Momentrechnung (Moment bleibt begrenzt)
  maxNm = 400,                 -- Obergrenze des Zusatzmoments in Nm
  fduct = false, wings = {}, cdFaktor = 1, clFaktor = 1,
  minKmh = 200, gasMin = 0.95, lenkMax = 15,   -- LENK_MAX in Grad Lenkradwinkel (Schätzung)
  blendZeit = 0.3,
  gainAbsolut = false,         -- [F_DUCT] GAIN_ABSOLUT=1: setWingGain als absolute Werte behandeln (Basis aus aero.ini)
}
local base = {}              -- je Flügel {cd, cl}, bei Multiplikator-Semantik immer {1, 1}

local phys = ac.accessCarPhysics()
local blend = 0          -- 0 = Flügel normal, 1 = F-Duct voll offen
local lastBlend = 0
local logged, logTimer = false, 0
local extraSet = 0       -- zuletzt gesetztes Zusatzmoment (nur für den Log/Debug)
local diagTimer, diagCount = 0, 0   -- Diagnosezeilen: nur bei [TEST] LOG=1, alle 2 s, höchstens 40 Zeilen

local function parseList(s)
  local out = {}
  if type(s) == 'number' then return { math.floor(s) } end
  if type(s) == 'table' then       -- INIConfig kann 'WINGS=3,7' als Liste liefern (wie in dirty_air.lua)
    for _, v in ipairs(s) do
      local n = tonumber(v)
      if n then out[#out + 1] = math.floor(n) end
    end
    return out
  end
  for token in tostring(s or ''):gmatch('[^,%s]+') do
    local n = tonumber(token)
    if n then out[#out + 1] = math.floor(n) end
  end
  return out
end

local function loadConfig()
  local ok, ini = pcall(ac.INIConfig.carData, car.index, 'technik.ini')
  if not ok or not ini then return end
  local function get(sec, key, default)
    local ok2, v = pcall(ini.get, ini, sec, key, default)
    if ok2 and v ~= nil then return v end
    return default
  end
  cfg.qualiPS = get('QUALI_MODUS', 'PS', 0)
  cfg.testPS = get('TEST', 'EXTRA_PS', 0)
  cfg.testNurKI = get('TEST', 'NUR_KI', 1)
  cfg.testLog = get('TEST', 'LOG', 0) == 1
  cfg.rpmMin = get('QUALI_MODUS', 'RPM_MIN', get('TEST', 'RPM_MIN', cfg.rpmMin))
  cfg.maxNm = get('QUALI_MODUS', 'MAX_NM', get('TEST', 'MAX_NM', cfg.maxNm))
  cfg.wings = parseList(get('F_DUCT', 'WINGS', ''))
  cfg.cdFaktor = get('F_DUCT', 'CD_FAKTOR', 1)
  cfg.clFaktor = get('F_DUCT', 'CL_FAKTOR', 1)
  cfg.minKmh = get('F_DUCT', 'MIN_KMH', cfg.minKmh)
  cfg.gasMin = get('F_DUCT', 'GAS_MIN', cfg.gasMin)
  cfg.lenkMax = get('F_DUCT', 'LENK_MAX', cfg.lenkMax)
  cfg.fduct = #cfg.wings > 0 and (cfg.cdFaktor ~= 1 or cfg.clFaktor ~= 1)
  cfg.gainAbsolut = get('F_DUCT', 'GAIN_ABSOLUT', 0) == 1
  -- Unklar im SDK (Zeile 9462: "overriding values set in aero.ini"): Multiplikator oder absoluter Wert?
  -- dirty_air.lua geht von Multiplikator aus (1 = unverändert). Mit GAIN_ABSOLUT=1 wird die Basis aus aero.ini gelesen.
  for _, i in ipairs(cfg.wings) do
    base[i] = { 1, 1 }
    if cfg.gainAbsolut then
      local ok3, aero = pcall(ac.INIConfig.carData, car.index, 'aero.ini')
      if ok3 and aero then
        base[i] = { aero:get('WING_' .. i, 'CD_GAIN', 1), aero:get('WING_' .. i, 'CL_GAIN', 1) }
      end
    end
  end
end

local function isQualify()
  local sim_ = ac.getSim()
  return sim_ ~= nil and sim_.raceSessionType == ac.SessionType.Qualify
end

-- Konstante Zusatzleistung ps als Moment: P = M * omega  ->  M = ps * 735.5 / omega, mal Gas
local function torqueFor(ps)
  if phys.limiterInAction then return 0 end     -- Feld 10173; sonst schiebt das Zusatzmoment über den Begrenzer
  local rpm = math.max(phys.rpm or 0, cfg.rpmMin)
  local omega = rpm * 2 * math.pi / 60
  local nm = ps * 735.5 / omega * math.max(0, math.min(1, phys.gas or 0))
  return math.min(nm, cfg.maxNm)
end

local function applyFduct(dt)
  local want = 0
  if phys.speedKmh >= cfg.minKmh and phys.gas >= cfg.gasMin and math.abs(car.steer or 0) <= cfg.lenkMax then want = 1 end
  local step = dt / cfg.blendZeit
  if blend < want then blend = math.min(want, blend + step)
  elseif blend > want then blend = math.max(want, blend - step) end
  -- nur schreiben, solange sich etwas ändert (damit ein anderes Modul den Flügel im Ruhezustand behalten kann)
  if blend ~= lastBlend then
    local cd = 1 + (cfg.cdFaktor - 1) * blend
    local cl = 1 + (cfg.clFaktor - 1) * blend
    for _, i in ipairs(cfg.wings) do ac.setWingGain(i, base[i][1] * cd, base[i][2] * cl) end
    lastBlend = blend
  end
end

local function logOnce()
  local id = '?'
  local ok, v = pcall(function() return car:id() end)
  if ok and v then id = v end
  ac.log(string.format('[technik] car %d %s KI=%s quali=%s fduct=%s test=%s', car.index, id,
    tostring(car.isAIControlled), tostring(cfg.qualiPS), cfg.fduct and 'on' or 'off', tostring(cfg.testPS)))
end

function M.init()
  pcall(loadConfig)
end

function M.update(dt)
  if not logged then       -- erst nach ~1 s, damit isAIControlled (Grafik-Thread) gesetzt ist
    logTimer = logTimer + dt
    if logTimer >= 1.0 then logged = true; logOnce() end
  end

  local ps = 0
  if cfg.qualiPS > 0 and isQualify() then ps = ps + cfg.qualiPS end
  if cfg.testPS > 0 and (cfg.testNurKI ~= 1 or car.isAIControlled) then ps = ps + cfg.testPS end
  if ps > 0 then
    extraSet = torqueFor(ps)
    ac.setExtraTorque(extraSet)
  elseif extraSet ~= 0 then      -- Zusatzmoment zurücknehmen, sobald nichts mehr gilt (andere Session)
    extraSet = 0
    ac.setExtraTorque(0)
  end

  if cfg.fduct then applyFduct(dt) end

  -- Diagnose für die Tests T1 und T4: zeigt, ob Gas und Moment bei diesem Auto wirklich ankommen
  if cfg.testLog and diagCount < 40 then
    diagTimer = diagTimer + dt
    if diagTimer >= 2.0 then
      diagTimer = 0; diagCount = diagCount + 1
      local cd, cl = -1, -1      -- Beiwerte des ersten F-Duct-Flügels (car.wings, 4907, ab 0 gezählt): für Test T4
      if cfg.wings[1] then
        pcall(function() local w = car.wings[cfg.wings[1]]; cd, cl = w.cd, w.cl end)
      end
      ac.log(string.format('[technik] car %d KI=%s %.0f km/h rpm %.0f gas %.2f Zusatzmoment %.1f Nm F-Duct %.2f Fluegel cd %.4f cl %.4f',
        car.index, tostring(car.isAIControlled), phys.speedKmh or 0, phys.rpm or 0, phys.gas or 0, extraSet, blend, cd, cl))
    end
  end
end

function M.reset()
  blend = 0
  if cfg.fduct and lastBlend ~= 0 then
    for _, i in ipairs(cfg.wings) do ac.setWingGain(i, base[i][1], base[i][2]) end
    lastBlend = 0
  end
end

M.init()
return M
