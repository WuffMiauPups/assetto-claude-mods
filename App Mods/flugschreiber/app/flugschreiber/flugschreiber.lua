-- Flugschreiber: zeichnet jede Session auf, damit Tests ohne Mitschreiben auswertbar sind.
-- Liest nur, ruft keine physics.set*-Funktion auf.
--
-- Ausgabe: Dokumente\Assetto Corsa\logs\flugschreiber\<Datum-Zeit>_<Strecke>_s<Index>_<Typ>.jsonl
--          eine Zeile je Ereignis (JSON), dazu <gleicher Name>_csplog.txt mit den Zeilen anderer Scripts
--          aus dem CSP-Log ([technik], [reliability] ...), weil das CSP-Log beim naechsten Start ueberschrieben wird.
-- Einsammeln und ins Repo bringen: tools/sammeln.py, auswerten: tools/auswerten.py.
--
-- Ereignisse (Feld "e"): start, auto, runde, ereignis, wetter, spur, marke, ende. Feld "t" = Sekunden seit App-Start.
-- Fahrweise aller Autos steckt je Runde im Feld "f" (Gasanteile, Blockierer, Durchdreher, Rutschen, TC, ABS ...).
-- Rohtelemetrie (Lenkung, Pedale, Schlupf, Radlasten, Reifentemperaturen, Fluegelbeiwerte ...) gewaehlter Autos:
-- <gleicher Name>_tel.csv, Spalten siehe TEL_HEADER und die drei Zusatzbloecke.

local APP_VERSION = '0.4'
local SESSION = { [0] = 'Undefined', 'Practice', 'Qualify', 'Race', 'Hotlap', 'TimeAttack', 'Drift', 'Drag' }
local FLUSH_PERIOD = 10       -- Sekunden zwischen zwei Schreibvorgaengen
local RAIN_PERIOD = 15        -- Sekunden zwischen Wetterzeilen bei Naesse
local RAIN_STEP = 0.02
local CSPLOG_FIRST = 20       -- erste Sicherung des CSP-Logs nach dem Laden (Startmeldungen der Auto-Scripts)
local CSPLOG_PERIOD = 300
local CSPLOG_TAGS = { '[technik]', '[reliability]', '[flugschreiber]', '[failures]', '[dirty' }
local CSPLOG_MAX_ERRORS = 200

-- Schwellen fuer die Fahrweise. Radgeschwindigkeit = |Winkelgeschwindigkeit| x Reifenradius, verglichen mit dem Tempo.
local LOCK_RATIO = 0.80       -- Rad dreht langsamer als 80 % des Tempos beim Bremsen = blockiert
local SPIN_RATIO = 1.20       -- Rad dreht schneller als 120 % des Tempos beim Gasgeben = dreht durch
local LOCK_MIN_S, SPIN_MIN_S, SLIDE_MIN_S = 0.15, 0.25, 0.30   -- Mindestdauer, ab der ein Ereignis zaehlt
local SLIDE_DEG = 8           -- Schwimmwinkel (Auto quer zur Fahrtrichtung) ab dem "quer" zaehlt
local EVENTS_PER_LAP = 25     -- hoechstens so viele Fahrweise-Ereignisse je Auto und Runde in die Datei
local TEL_FLUSH = 2           -- Sekunden zwischen zwei Schreibvorgaengen der Rohtelemetrie
local TEL_PART = 30           -- Sekunden je Teildatei, falls Anhaengen nicht moeglich ist
local TEL_MODES = { [0] = 'aus', 'Spieler', 'Spieler und Kamera-Auto', 'alle Autos' }
local TEL_HEADER = 't,i,runde,rz,sp,kmh,gas,bremse,lenk,gang,rpm,glat,glang,gier,schwimm,tc,abs,drs,'
  .. 'sr0,sr1,sr2,sr3,nd0,nd1,nd2,nd3,sa0,sa1,sa2,sa3,wr0,wr1,wr2,wr3'
-- Erweiterte Kanaele (abschaltbar): Federweg in mm, Radlast in N, Reifenkraft laengs und quer in N, Sprit, KERS, Ladedruck
local TEL_HEADER_EXT = ',fw0,fw1,fw2,fw3,last0,last1,last2,last3,fx0,fx1,fx2,fx3,fy0,fy1,fy2,fy3,sprit,kers,turbo'

-- Reifen (abschaltbar): je Rad Kerntemperatur, Oberflaeche innen/mitte/aussen in Grad C, Druck in psi, Bremstemperatur,
-- dy (Wert des Reifenmodells quer, Bedeutung im SDK nicht beschrieben), dazu wd = groesste Wasserdicke unter einem Rad in mm
local TEL_WINGS = 8           -- so viele Fluegel aus aero.ini bekommen eigene Spalten
local function cols(names, n)
  local t = {}
  for _, name in ipairs(names) do for k = 0, n - 1 do t[#t + 1] = name .. k end end
  return ',' .. table.concat(t, ',')
end
local TEL_HEADER_TEMP = cols({ 'tk', 'ti', 'tm', 'ta', 'p', 'tb', 'dy' }, 4) .. ',wd'
-- Aero (abschaltbar): Bodenfreiheit vorn/hinten in mm, Beiwerte des Autos (aeroLiftFront, aeroLiftRear, aeroDrag, roh),
-- Luftdichte (mit Windschatten), je Fluegel Auftriebsbeiwert wcl (negativ = Abtrieb) und Widerstandsbeiwert wcd, Flaeche
-- schon eingerechnet. Kraft = 0,5 x rho x v^2 x Beiwert; das rechnet tools/telemetrie.py --aero.
local TEL_HEADER_AERO = ',bf0,bf1,alv,alh,ad,rho' .. cols({ 'wcl', 'wcd' }, TEL_WINGS)
local TEL_EMPTY_AERO = string.rep(',', 6 + 2 * TEL_WINGS)

local cfg = ac.storage({ spur = false, spurSek = 2, csplog = true, telModus = 2, telHz = 30, telHzAndere = 10,
  telErweitert = true, telTemp = true, telAero = true, ver = 0 })
if (cfg.ver or 0) < 4 then   -- Vorgabe seit 0.4: 30 Werte je Sekunde, auch wenn eine aeltere Version 10 gespeichert hat
  cfg.telHz, cfg.ver = 30, 4
end
local dir = ac.getFolder(ac.FolderID.Logs) .. '/flugschreiber'
local cspLogPath = ac.getFolder(ac.FolderID.Logs) .. '/custom_shaders_patch.log'

local clock = 0
local lines, dirty, ioOk, saved = {}, false, true, 0
local fileBase, fileName = nil, ''
local lastFlush, lastRainLog, lastSpur, lastCspLog = 0, -1e9, 0, -1e9
local lastRain = { -1, -1, -1 }
local lastSession, restartPending, started = -1, false, false
local cars = {}
local note = ''
local telBuf, telMode, telPart, lastTelFlush, telRows = {}, nil, 0, 0, 0
local telNext, telNextB = 0, 0
local telExt, telTemp, telAero, telHeader = true, true, true, ''
local wingCount = {}
local EMPTY = {}

-- ---------------------------------------------------------------- JSON, bewusst klein gehalten
local function num(v)
  if v ~= v or v == math.huge or v == -math.huge then return 'null' end
  if v == math.floor(v) and math.abs(v) < 1e15 then return string.format('%d', v) end
  local s = string.format('%.4f', v):gsub('0+$', ''):gsub('%.$', '')
  return s
end

local function str(s)
  return '"' .. tostring(s):gsub('[%c"\\]', function(c)
    if c == '"' then return '\\"' elseif c == '\\' then return '\\\\' elseif c == '\n' then return '\\n' end
    return ' '
  end) .. '"'
end

local enc, driveSummary, telWrite   -- weiter unten definiert, vorher schon benutzt
local function encBody(t)
  local out = {}
  for k, v in pairs(t) do out[#out + 1] = str(k) .. ':' .. enc(v) end
  table.sort(out)
  return table.concat(out, ',')
end

enc = function(v)
  local ty = type(v)
  if ty == 'number' then return num(v) end
  if ty == 'boolean' then return v and 'true' or 'false' end
  if ty == 'string' then return str(v) end
  if ty == 'table' then
    if v == EMPTY then return '[]' end
    if v[1] ~= nil then
      local out = {}
      for i = 1, #v do out[i] = enc(v[i]) end
      return '[' .. table.concat(out, ',') .. ']'
    end
    return '{' .. encBody(v) .. '}'
  end
  return 'null'
end

local function emit(event, data)
  local body = data and encBody(data) or ''
  local line = '{"e":"' .. event .. '","t":' .. num(math.floor(clock * 10) / 10) .. (body ~= '' and (',' .. body) or '') .. '}'
  lines[#lines + 1] = line
  dirty = true
  if not ioOk then ac.log('[flugschreiber] ' .. line) end
end

local function flush(force)
  if not fileBase or not dirty then return end
  if not force and clock - lastFlush < FLUSH_PERIOD then return end
  lastFlush = clock
  if ioOk then
    local ok, res = pcall(io.save, fileBase .. '.jsonl', table.concat(lines, '\n') .. '\n')
    if ok and res then
      dirty, saved = false, #lines
    else
      ioOk = false
      ac.log('[flugschreiber] Datei nicht schreibbar (' .. tostring(res) .. '), schreibe ab jetzt ins CSP-Log')
      for _, l in ipairs(lines) do ac.log('[flugschreiber] ' .. l) end
    end
  end
end

-- ---------------------------------------------------------------- Hilfen
local errorsSeen, errorCount = {}, 0

-- Ein Fehler in einem Teil (z. B. ein Feld, das es in dieser CSP-Version nicht gibt) darf die Aufzeichnung nicht
-- beenden. Jeder verschiedene Fehler wird einmal ins CSP-Log und in die Datei geschrieben.
local function noteError(name, err)
  local key = name .. ': ' .. tostring(err)
  if not errorsSeen[key] and errorCount < 30 then
    errorsSeen[key], errorCount = true, errorCount + 1
    ac.log('[flugschreiber] error in ' .. key)
    lines[#lines + 1] = '{"e":"fehler","teil":' .. str(name) .. ',"text":' .. str(tostring(err)) .. '}'
    dirty = true
  end
end

local function guard(name, fn, ...)
  local ok, err = pcall(fn, ...)
  if ok then return true end
  noteError(name, err)
  return false
end

local function safe(fn, ...)
  local ok, v = pcall(fn, ...)
  if ok then return v end
  return nil
end

local function allowed()
  if not physics or not physics.allowed then return 'fehlt' end
  local v = safe(physics.allowed)
  return v == nil and 'Fehler' or tostring(v)
end

local function r(v, digits)
  if type(v) ~= 'number' then return -1 end
  local m = 10 ^ (digits or 3)
  return math.floor(v * m + 0.5) / m
end

local function compounds(i)
  local out = {}
  for idx = 0, 11 do
    local short = safe(ac.getTyresName, i, idx)
    if not short or short == '' then break end
    out[#out + 1] = { i = idx, k = short, n = tostring(safe(ac.getTyresLongName, i, idx, false) or '') }
  end
  return #out > 0 and out or EMPTY
end

local function weather(sim)
  return { r(sim.rainIntensity), r(sim.rainWetness), r(sim.rainWater), r(sim.roadGrip), r(sim.ambientTemperature, 1),
    r(sim.roadTemperature, 1), r(sim.windSpeedKmh, 0) }
end

local function wheelValues(car, field, digits)
  local out = {}
  for w = 0, 3 do out[w + 1] = r(safe(function() return car.wheels[w][field] end), digits) end
  return out
end

local function splits(car)
  local s, out = car.lastSplits, {}
  if not s then return EMPTY end
  local n = safe(function() return #s end) or 0
  for k = 0, n - 1 do out[#out + 1] = s[k] end
  return #out > 0 and out or EMPTY
end

local function newDrive()
  return { T = 0, full = 0, part = 0, coast = 0, brake = 0, lockF = 0, lockR = 0, nLock = 0, spin = 0, nSpin = 0,
    slide = 0, nSlide = 0, limF = 0, limR = 0, ndF = 0, ndR = 0, tc = 0, abs = 0, limiter = 0, drs = 0, shifts = 0,
    steer = 0, gLat = 0, gBrake = 0, gAcc = 0, vmin = 1e9, ev = 0 }
end

local function newState(car)
  return {
    d = newDrive(), gear = car.gear, lockT = 0, spinT = 0, slideT = 0, slideMax = 0,
    compound = car.compoundIndex, rainTyres = car.isAIUsingRainTyres, toPits = car.isAIGoingToPits,
    inPit = car.isInPit, inPitlane = car.isInPitlane, laps = car.lapCount, retired = car.isRetired,
    engineDead = (car.engineLifeLeft or 1) <= 0,
    vmax = 0, vmaxPos = 0, offs = 0, contacts = 0, pitLap = car.isInPitlane, wasOut = false, wasHit = false,
    lastOff = -1e9, lastHit = -1e9, pitEnter = clock, boxEnter = clock, stops = 0, fuel = car.fuel or 0,
    best = 0, pos = car.racePosition or 0, total = 0,
  }
end

local function carEvent(i, car, typ, extra)
  local d = extra or {}
  d.i, d.typ, d.runde, d.pos, d.mi = i, typ, car.lapCount, car.racePosition, car.compoundIndex
  d.sp = r(car.splinePosition)
  emit('ereignis', d)
end

-- ---------------------------------------------------------------- CSP-Log anderer Scripts sichern
local function saveCspLog()
  lastCspLog = clock
  if not cfg.csplog or not fileBase or not ioOk then return 0 end
  local text = safe(io.load, cspLogPath)
  if not text then return 0 end
  local out, errors = {}, 0
  for line in text:gmatch('[^\r\n]+') do
    local keep = false
    for _, tag in ipairs(CSPLOG_TAGS) do
      if line:find(tag, 1, true) then keep = true break end
    end
    if not keep and errors < CSPLOG_MAX_ERRORS and line:lower():find('error', 1, true) then
      keep, errors = true, errors + 1
    end
    if keep then out[#out + 1] = line end
  end
  pcall(io.save, fileBase .. '_csplog.txt', table.concat(out, '\n') .. '\n')
  return #out
end

-- ---------------------------------------------------------------- Session-Anfang und -Ende
local function endSession(reason)
  if not fileBase then return end
  local res = {}
  for i, st in pairs(cars) do
    res[#res + 1] = { i = i, pos = st.pos, runden = st.laps, best = st.best, stopps = st.stops, aus = st.retired }
  end
  table.sort(res, function(a, b) return a.i < b.i end)
  emit('ende', { grund = reason, autos = #res > 0 and res or EMPTY, telemetrie = telRows })
  guard('telemetrie schreiben', telWrite, true)
  saveCspLog()
  flush(true)
end

local function startSession(sim)
  endSession('neue Session')
  lines, cars = {}, {}
  errorsSeen, errorCount = {}, 0   -- jede Datei nennt ihre Fehler selbst
  telBuf, telMode, telPart, telRows, lastTelFlush = {}, nil, 0, 0, clock
  telNext, telNextB, wingCount = clock, clock, {}
  -- gilt fuer die ganze Session, damit die Spalten einer Datei gleich bleiben
  telExt, telTemp, telAero = cfg.telErweitert ~= false, cfg.telTemp ~= false, cfg.telAero ~= false
  telHeader = TEL_HEADER .. (telExt and TEL_HEADER_EXT or '') .. (telTemp and TEL_HEADER_TEMP or '') .. (telAero and TEL_HEADER_AERO or '')
  local idx, typ = sim.currentSessionIndex or 0, SESSION[sim.raceSessionType] or tostring(sim.raceSessionType)
  local track = tostring(ac.getTrackFullID and ac.getTrackFullID('-') or ac.getTrackID()):gsub('[^%w_%-]', '_')
  local stamp = safe(os.date, '%Y%m%d-%H%M%S') or tostring(math.floor(sim.systemTime or 0))
  fileName = string.format('%s_%s_s%d_%s', stamp, track, idx, typ)
  fileBase = dir .. '/' .. fileName
  pcall(io.createDir, dir)
  local ses = safe(ac.getSession, idx)
  emit('start', {
    app = APP_VERSION, csp = tostring(ac.getPatchVersion()), build = ac.getPatchVersionCode(), zeit = stamp,
    strecke = tostring(ac.getTrackID()), layout = tostring(ac.getTrackLayout()), session = idx, typ = typ,
    runden = ses and ses.laps or -1, minuten = ses and r(ses.durationMinutes, 1) or -1,
    physik = allowed(), io = tostring(safe(io.available)), autos = sim.carsCount, online = sim.isOnlineRace,
    wetter = weather(sim), spur = cfg.spur and cfg.spurSek or 0,
    telemetrie = TEL_MODES[cfg.telModus or 0] or '?', hz = cfg.telHz, hz_andere = cfg.telHzAndere, erweitert = telExt,
    reifen = telTemp, aero = telAero,
  })
  for i = 0, sim.carsCount - 1 do
    local car = ac.getCar(i)
    if car then guard('autozeile', function()
      cars[i] = newState(car)
      emit('auto', {
        i = i, id = tostring(ac.getCarID(i)), skin = tostring(safe(ac.getCarSkinID, i) or ''),
        fahrer = tostring(ac.getDriverName(i)), ki = car.isAIControlled, level = r(car.aiLevel), aggr = r(car.aiAggression),
        masse = r(car.mass, 0), ballast = r(car.ballast, 1), restriktor = r(car.restrictor, 1), mi = car.compoundIndex,
        regenreifen = car.isAIUsingRainTyres, mischungen = compounds(i), pos = car.racePosition,
      })
    end) end
  end
  lastRain, lastRainLog = { -1, -1, -1 }, -1e9
  flush(true)
end

-- ---------------------------------------------------------------- je Frame
local function updateMotion(i, car, st, sim)
  local kmh = car.speedKmh or 0
  if kmh > st.vmax then st.vmax, st.vmaxPos = kmh, car.splinePosition or 0 end
  st.pos = car.racePosition or st.pos

  local out = (car.wheelsOutside or 0) >= 4 and not car.isInPitlane
  if out and not st.wasOut and clock - st.lastOff > 3 then
    st.offs, st.lastOff = st.offs + 1, clock
    carEvent(i, car, 'neben', { kmh = r(kmh, 0) })
  end
  st.wasOut = out

  local hit = (car.collidedWith or -1) ~= -1
  if hit and not st.wasHit and clock - st.lastHit > 2 then
    st.contacts, st.lastHit = st.contacts + 1, clock
    carEvent(i, car, 'kontakt', { kmh = r(kmh, 0), mit = car.collidedWith - 1, tiefe = r(car.collisionDepth) })
  end
  st.wasHit = hit
end

local function updateEvents(i, car, st, sim)
  local kmh = car.speedKmh or 0
  if car.compoundIndex ~= st.compound then
    carEvent(i, car, 'mischung', { von = st.compound, kurz = tostring(safe(ac.getTyresName, i, -1) or ''), w = weather(sim) })
    st.compound = car.compoundIndex
  end
  if car.isAIUsingRainTyres ~= st.rainTyres then
    st.rainTyres = car.isAIUsingRainTyres
    carEvent(i, car, 'regenreifen', { an = st.rainTyres, w = weather(sim) })
  end
  if car.isAIGoingToPits ~= st.toPits then
    st.toPits = car.isAIGoingToPits
    carEvent(i, car, 'willbox', { an = st.toPits, w = weather(sim) })
  end
  if car.isInPitlane ~= st.inPitlane then
    st.inPitlane = car.isInPitlane
    if st.inPitlane then
      st.pitEnter, st.pitLap = clock, true
      carEvent(i, car, 'gasse_ein', { verschleiss = wheelValues(car, 'tyreWear', 3), sprit = r(car.fuel, 1) })
    else
      carEvent(i, car, 'gasse_aus', { dauer = r(clock - st.pitEnter, 1), sprit = r(car.fuel, 1) })
    end
  end
  if car.isInPit ~= st.inPit then
    st.inPit = car.isInPit
    if st.inPit then
      st.boxEnter, st.stops = clock, st.stops + 1
      carEvent(i, car, 'box_an')
    else
      carEvent(i, car, 'box_ab', { dauer = r(clock - st.boxEnter, 1), sprit = r(car.fuel, 1) })
    end
  end
  if car.isRetired ~= st.retired then
    st.retired = car.isRetired
    carEvent(i, car, 'ausfall', { an = st.retired, motor = r(car.engineLifeLeft, 0), schaden = { r(car.damage[0], 0),
      r(car.damage[1], 0), r(car.damage[2], 0), r(car.damage[3], 0) } })
  end
  local dead = (car.engineLifeLeft or 1) <= 0
  if dead and not st.engineDead then carEvent(i, car, 'motor', { kmh = r(kmh, 0) }) end
  st.engineDead = dead
end

-- Fahrweise: laeuft fuer jedes Auto in jedem Frame, schreibt nur Zaehler fort und meldet laengere Episoden.
local function episode(i, car, st, d, key, active, dt, minS, typ, extra)
  if active then
    if st[key] == 0 then st[key .. 'Sp'], st[key .. 'Kmh'] = car.splinePosition or 0, car.speedKmh or 0 end
    st[key] = st[key] + dt
  elseif st[key] > 0 then
    if st[key] >= minS then
      d[extra.count] = d[extra.count] + 1
      if d.ev < EVENTS_PER_LAP then
        d.ev = d.ev + 1
        local data = { dauer = r(st[key], 2), kmh = r(st[key .. 'Kmh'], 0), von = r(st[key .. 'Sp'], 4) }
        if extra.fill then extra.fill(data) end
        carEvent(i, car, typ, data)
      end
    end
    st[key] = 0
  end
end

local function updateDrive(i, car, st, sim, dt)
  if car.isInPitlane then return end
  local d, gas, brake, kmh = st.d, car.gas or 0, car.brake or 0, car.speedKmh or 0
  d.T = d.T + dt
  if brake >= 0.05 then d.brake = d.brake + dt
  elseif gas >= 0.98 then d.full = d.full + dt
  elseif gas < 0.05 then d.coast = d.coast + dt
  else d.part = d.part + dt end
  if kmh < d.vmin then d.vmin = kmh end

  local lockF, lockR, spin = false, false, false
  local ms = math.max(kmh / 3.6, 1)
  if kmh > 20 then
    for w = 0, 3 do
      local wh = car.wheels[w]
      local ratio = math.abs(wh.angularSpeed or 0) * (wh.tyreRadius or 0.33) / ms
      if brake > 0.1 and kmh > 40 and ratio < LOCK_RATIO then
        if w < 2 then lockF = true else lockR = true end
      end
      if gas > 0.2 and ratio > SPIN_RATIO then spin = true end
    end
  end
  if lockF then d.lockF = d.lockF + dt end
  if lockR then d.lockR = d.lockR + dt end
  if spin then d.spin = d.spin + dt end
  st.lockAxle = (lockF or lockR) and ((lockF and lockR) and 'beide' or (lockF and 'vorn' or 'hinten')) or st.lockAxle
  episode(i, car, st, d, 'lockT', lockF or lockR, dt, LOCK_MIN_S, 'blockiert',
    { count = 'nLock', fill = function(x) x.achse = st.lockAxle end })
  episode(i, car, st, d, 'spinT', spin, dt, SPIN_MIN_S, 'durchdreher', { count = 'nSpin' })

  local ndF = math.max(car.wheels[0].ndSlip or 0, car.wheels[1].ndSlip or 0)
  local ndR = math.max(car.wheels[2].ndSlip or 0, car.wheels[3].ndSlip or 0)
  if kmh > 40 then
    if ndF > 1 then d.limF = d.limF + dt end
    if ndR > 1 then d.limR = d.limR + dt end
    if ndF > d.ndF then d.ndF = ndF end
    if ndR > d.ndR then d.ndR = ndR end
  end

  local lv = car.localVelocity
  local angle = kmh > 60 and math.abs(math.deg(math.atan2(lv.x, math.abs(lv.z)))) or 0
  local sliding = angle > SLIDE_DEG
  if sliding then
    d.slide = d.slide + dt
    if angle > st.slideMax then st.slideMax = angle end
  end
  episode(i, car, st, d, 'slideT', sliding, dt, SLIDE_MIN_S, 'quer',
    { count = 'nSlide', fill = function(x) x.winkel = r(st.slideMax, 1) st.slideMax = 0 end })

  if car.physicsAvailable then
    if car.tractionControlInAction then d.tc = d.tc + dt end
    if car.absInAction then d.abs = d.abs + dt end
    if car.drsActive then d.drs = d.drs + dt end
  end
  if car.isEngineLimiterOn then d.limiter = d.limiter + dt end
  if car.gear ~= st.gear then d.shifts, st.gear = d.shifts + 1, car.gear end
  if kmh > 30 and math.abs(car.steer or 0) > d.steer then d.steer = math.abs(car.steer) end
  local acc = car.acceleration
  if math.abs(acc.x) > d.gLat then d.gLat = math.abs(acc.x) end
  if -acc.z > d.gBrake then d.gBrake = -acc.z end
  if acc.z > d.gAcc then d.gAcc = acc.z end
end

-- Zusammenfassung der Fahrweise einer Runde. Anteile in Prozent der Zeit auf der Strecke, Zeiten in Sekunden.
function driveSummary(d)
  local T = math.max(d.T, 0.001)
  return {
    zeit = r(d.T, 1), vollgas = r(d.full / T * 100, 1), teilgas = r(d.part / T * 100, 1), rollen = r(d.coast / T * 100, 1),
    bremse = r(d.brake / T * 100, 1), block_n = d.nLock, block_v = r(d.lockF, 2), block_h = r(d.lockR, 2),
    spin_n = d.nSpin, spin_s = r(d.spin, 2), quer_n = d.nSlide, quer_s = r(d.slide, 2), limit_v = r(d.limF, 2),
    limit_h = r(d.limR, 2), nd_v = r(d.ndF, 2), nd_h = r(d.ndR, 2), tc = r(d.tc, 2), abs = r(d.abs, 2),
    begrenzer = r(d.limiter, 2), drs = r(d.drs, 1), schalt = d.shifts, lenk = r(d.steer, 0), glat = r(d.gLat, 2),
    gbrems = r(d.gBrake, 2), gbeschl = r(d.gAcc, 2), vmin = r(d.vmin < 1e8 and d.vmin or 0, 0),
  }
end

-- Reifenblock der Rohtelemetrie.
local function telTempPart(w)
  local function q(key) return w[0][key] or 0, w[1][key] or 0, w[2][key] or 0, w[3][key] or 0 end
  local a1, a2, a3, a4 = q('tyreCoreTemperature')
  local b1, b2, b3, b4 = q('tyreInsideTemperature')
  local c1, c2, c3, c4 = q('tyreMiddleTemperature')
  local d1, d2, d3, d4 = q('tyreOutsideTemperature')
  local e1, e2, e3, e4 = q('tyrePressure')
  local f1, f2, f3, f4 = q('brakeTemperature')
  local g1, g2, g3, g4 = q('dy')
  local h1, h2, h3, h4 = q('waterThickness')
  return string.format(',%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,'
    .. '%.2f,%.2f,%.2f,%.2f,%.0f,%.0f,%.0f,%.0f,%.3f,%.3f,%.3f,%.3f,%.2f',
    a1, a2, a3, a4, b1, b2, b3, b4, c1, c2, c3, c4, d1, d2, d3, d4, e1, e2, e3, e4, f1, f2, f3, f4, g1, g2, g3, g4,
    math.max(h1, h2, h3, h4) * 1000)
end

-- Fluegel eines Autos einmal je Session beschreiben: Anzahl laut Physik, Namen und Lage aus aero.ini.
local function describeWings(i, ph)
  local n = 0
  pcall(function() n = #ph.wings end)
  wingCount[i] = n
  local list = {}
  pcall(function()
    local ini = ac.INIConfig.carData(i, 'aero.ini')
    for k = 0, n - 1 do
      local sec = 'WING_' .. k
      list[#list + 1] = { k = k, name = tostring(ini:get(sec, 'NAME', '')), sehne = r(ini:get(sec, 'CHORD', 0)),
        spanne = r(ini:get(sec, 'SPAN', 0)), z = r(ini:get(sec, 'POSITION', 0, 3)) }
    end
  end)
  emit('aero', { i = i, fluegel = n, spalten = math.min(n, TEL_WINGS), liste = #list > 0 and list or EMPTY })
  return n
end

-- Aeroblock der Rohtelemetrie. Laeuft unter pcall: faellt er aus, bleiben die Spalten leer und der Rest der Zeile steht.
local function telAeroPart(i, car)
  local ph = ac.getCarPhysics(i)
  local rh = car.rideHeight
  local n = wingCount[i]
  if n == nil and ph then n = describeWings(i, ph) end
  local out = { string.format(',%.1f,%.1f,%.4f,%.4f,%.4f,%.4f', (rh[0] or 0) * 1000, (rh[1] or 0) * 1000,
    car.aeroLiftFront or 0, car.aeroLiftRear or 0, car.aeroDrag or 0, ph and ph.airDensity or 0) }
  local cd = {}
  for k = 0, TEL_WINGS - 1 do
    if ph and n and k < n then
      local wing = ph.wings[k]
      out[#out + 1] = string.format('%.4f', wing.cl)
      cd[#cd + 1] = string.format('%.4f', wing.cd)
    else
      out[#out + 1], cd[#cd + 1] = '', ''
    end
  end
  return out[1] .. ',' .. table.concat(out, ',', 2) .. ',' .. table.concat(cd, ',')
end

-- Rohtelemetrie: eine Zeile je gewaehltem Auto und Abtastschritt.
local function telRow(i, car)
  local lv, acc, w = car.localVelocity, car.acceleration, car.wheels
  local kmh = car.speedKmh or 0
  local phys = car.physicsAvailable
  local function wr(k) return math.abs(w[k].angularSpeed or 0) * (w[k].tyreRadius or 0.33) * 3.6 end
  local ext = ''
  if telExt then
    ext = string.format(',%.1f,%.1f,%.1f,%.1f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.2f,%.2f,%.2f',
      (w[0].suspensionTravel or 0) * 1000, (w[1].suspensionTravel or 0) * 1000, (w[2].suspensionTravel or 0) * 1000,
      (w[3].suspensionTravel or 0) * 1000, w[0].load or 0, w[1].load or 0, w[2].load or 0, w[3].load or 0,
      w[0].fx or 0, w[1].fx or 0, w[2].fx or 0, w[3].fx or 0, w[0].fy or 0, w[1].fy or 0, w[2].fy or 0, w[3].fy or 0,
      car.fuel or 0, car.kersCharge or 0, car.turboBoost or 0)
  end
  if telTemp then ext = ext .. telTempPart(w) end
  if telAero then
    local ok, part = pcall(telAeroPart, i, car)
    if not ok then
      noteError('telemetrie aero', part)
      part = TEL_EMPTY_AERO
    end
    ext = ext .. part
  end
  return string.format('%.2f,%d,%d,%.2f,%.5f,%.1f,%.2f,%.2f,%.1f,%d,%d,%.2f,%.2f,%.3f,%.1f,%d,%d,%d,'
    .. '%.3f,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f',
    clock, i, car.lapCount or 0, (car.lapTimeMs or 0) / 1000, car.splinePosition or 0, kmh, car.gas or 0, car.brake or 0,
    car.steer or 0, car.gear or 0, car.rpm or 0, acc.x, acc.z, car.localAngularVelocity.y,
    kmh > 20 and math.deg(math.atan2(lv.x, math.abs(lv.z))) or 0,
    (phys and car.tractionControlInAction) and 1 or 0, (phys and car.absInAction) and 1 or 0, (phys and car.drsActive) and 1 or 0,
    w[0].slipRatio or 0, w[1].slipRatio or 0, w[2].slipRatio or 0, w[3].slipRatio or 0,
    w[0].ndSlip or 0, w[1].ndSlip or 0, w[2].ndSlip or 0, w[3].ndSlip or 0,
    w[0].slipAngle or 0, w[1].slipAngle or 0, w[2].slipAngle or 0, w[3].slipAngle or 0, wr(0), wr(1), wr(2), wr(3)) .. ext
end

function telWrite(force)
  if #telBuf == 0 or not fileBase or not ioOk then return end
  if telMode == nil then
    local ok, f = pcall(io.open, fileBase .. '_tel.csv', 'a')
    if ok and f then
      f:write(telHeader .. '\n')
      f:close()
      telMode = 'anhaengen'
    else
      telMode = 'teile'
    end
  end
  if telMode == 'anhaengen' then
    if not force and clock - lastTelFlush < TEL_FLUSH then return end
    local ok, f = pcall(io.open, fileBase .. '_tel.csv', 'a')
    if ok and f then
      f:write(table.concat(telBuf, '\n') .. '\n')
      f:close()
    end
  else
    if not force and clock - lastTelFlush < TEL_PART then return end
    telPart = telPart + 1
    pcall(io.save, string.format('%s_tel_p%04d.csv', fileBase, telPart), telHeader .. '\n' .. table.concat(telBuf, '\n') .. '\n')
  end
  telBuf, lastTelFlush = {}, clock
end

local function telSample(sim)
  local mode = cfg.telModus or 0
  if mode == 0 then return end
  -- Zwei Takte: Spieler und Kamera-Auto mit telHz, die uebrigen Autos (nur Stufe 3) mit telHzAndere.
  -- Der naechste Zeitpunkt wird fortgeschrieben statt neu gesetzt, damit der Takt im Mittel stimmt.
  local hz = math.max(cfg.telHz or 30, 1)
  local dueA, dueB = clock >= telNext, mode == 3 and clock >= telNextB
  if not dueA and not dueB then return end
  if dueA then telNext = math.max(telNext + 1 / hz, clock) end
  if dueB then telNextB = math.max(telNextB + 1 / math.max(math.min(cfg.telHzAndere or 10, hz), 1), clock) end
  local focus = sim.focusedCar or -1
  for i = 0, sim.carsCount - 1 do
    local main = i == 0 or (mode >= 2 and i == focus)
    if (main and dueA) or (mode == 3 and not main and dueB) then
      local car = ac.getCar(i)
      if car and not car.isInPit then
        telBuf[#telBuf + 1] = telRow(i, car)
        telRows = telRows + 1
      end
    end
  end
end

local function updateLap(i, car, st, sim)
  if car.lapCount ~= st.laps then
    if car.lapCount > st.laps then
      local ms = car.previousLapTimeMs or 0
      if ms > 0 and (st.best == 0 or ms < st.best) and car.isLastLapValid ~= false then st.best = ms end
      st.total = st.total + ms
      emit('runde', {
        i = i, runde = car.lapCount, ms = ms, ok = car.isLastLapValid, splits = splits(car), pos = car.racePosition,
        mi = car.compoundIndex, kurz = tostring(safe(ac.getTyresName, i, -1) or ''), regenreifen = car.isAIUsingRainTyres,
        vmax = r(st.vmax, 1), vmaxsp = r(st.vmaxPos), box = st.pitLap, neben = st.offs, kontakt = st.contacts,
        sprit = r(car.fuel, 2), verbrauch = r(st.fuel - (car.fuel or 0), 2), verschleiss = wheelValues(car, 'tyreWear', 4),
        vkm = wheelValues(car, 'tyreVirtualKM', 2), kern = wheelValues(car, 'tyreCoreTemperature', 0),
        wasser = wheelValues(car, 'waterThickness', 4), motor = r(car.engineLifeLeft, 0), w = weather(sim),
        ti = wheelValues(car, 'tyreInsideTemperature', 0), tm = wheelValues(car, 'tyreMiddleTemperature', 0),
        ta = wheelValues(car, 'tyreOutsideTemperature', 0), druck = wheelValues(car, 'tyrePressure', 1),
        platt = wheelValues(car, 'tyreFlatSpot', 3), grain = wheelValues(car, 'tyreGrain', 2),
        blister = wheelValues(car, 'tyreBlister', 2), bremst = wheelValues(car, 'brakeTemperature', 0), f = driveSummary(st.d),
      })
    end
    st.laps, st.vmax, st.vmaxPos, st.offs, st.contacts = car.lapCount, 0, 0, 0, 0
    st.d = newDrive()
    st.pitLap, st.fuel = car.isInPitlane, car.fuel or 0
  end
end

function script.update(dt)
  clock = clock + dt
  local sim = ac.getSim()
  if not sim or sim.isReplayActive or sim.isPaused then return end

  if not started or restartPending or sim.currentSessionIndex ~= lastSession then
    started, restartPending, lastSession = true, false, sim.currentSessionIndex
    guard('start', startSession, sim)
  end

  local rain = { sim.rainIntensity or 0, sim.rainWetness or 0, sim.rainWater or 0 }
  local changed = math.abs(rain[1] - lastRain[1]) > RAIN_STEP or math.abs(rain[2] - lastRain[2]) > RAIN_STEP
    or math.abs(rain[3] - lastRain[3]) > RAIN_STEP
  local wet = rain[1] > 0 or rain[2] > 0 or rain[3] > 0
  if changed or (wet and clock - lastRainLog > RAIN_PERIOD) or clock - lastRainLog > 300 then
    lastRain, lastRainLog = rain, clock
    emit('wetter', { w = weather(sim) })
  end

  for i = 0, sim.carsCount - 1 do
    local car = ac.getCar(i)
    if car then
      if not cars[i] then guard('zustand', function() cars[i] = newState(car) end) end
      local st = cars[i]
      if st then
        guard('bewegung', updateMotion, i, car, st, sim)
        guard('ereignisse', updateEvents, i, car, st, sim)
        guard('fahrweise', updateDrive, i, car, st, sim, dt)
        guard('runde', updateLap, i, car, st, sim)
      end
    end
  end

  if cfg.spur and clock - lastSpur >= cfg.spurSek then
    lastSpur = clock
    local p, v = {}, {}
    for i = 0, sim.carsCount - 1 do
      local car = ac.getCar(i)
      p[i + 1] = car and math.floor((car.splinePosition or 0) * 10000) or -1
      v[i + 1] = car and math.floor(car.speedKmh or 0) or -1
    end
    emit('spur', { p = p, v = v })
  end

  guard('telemetrie', telSample, sim)
  guard('telemetrie schreiben', telWrite, false)

  if (lastCspLog < 0 and clock > CSPLOG_FIRST) or (lastCspLog >= 0 and clock - lastCspLog > CSPLOG_PERIOD) then saveCspLog() end
  flush(false)
end

ac.onSessionStart(function() restartPending = true end)
if ac.onRelease then ac.onRelease(function() endSession('App beendet') end) end

-- ---------------------------------------------------------------- Fenster
function script.windowMain(dt)
  local sim = ac.getSim()
  ui.text('Datei: ' .. (fileName ~= '' and fileName or 'noch keine'))
  ui.text(string.format('Zeilen %d (gesichert %d)   Dateizugriff %s   Physik-Zugriff %s', #lines, saved, ioOk and 'ja' or 'NEIN, nur CSP-Log',
    allowed()))
  ui.text(string.format('Session %s   Regen %.2f  Naesse %.2f  Wasser %.2f  Grip %.3f', SESSION[sim.raceSessionType] or '?',
    sim.rainIntensity or -1, sim.rainWetness or -1, sim.rainWater or -1, sim.roadGrip or -1))
  ui.separator()
  ui.text('Notiz zum Test (landet als Markierung in der Datei):')
  note = ui.inputText('##notiz', note)
  if ui.button('Markierung setzen') then
    emit('marke', { text = note, w = weather(sim) })
    flush(true)
  end
  ui.sameLine()
  if ui.button('Jetzt sichern') then
    local n = saveCspLog()
    flush(true)
    ac.log('[flugschreiber] gesichert, ' .. tostring(n) .. ' Zeilen aus dem CSP-Log')
  end
  ui.sameLine()
  if ui.button('Ordner zeigen') and fileBase then pcall(os.showInExplorer, fileBase .. '.jsonl') end
  ui.separator()
  ui.text('Rohtelemetrie: ' .. (TEL_MODES[cfg.telModus or 0] or '?') .. string.format(', %d Zeilen', telRows))
  cfg.telModus = ui.slider('##telmodus', cfg.telModus or 0, 0, 3, 'Stufe %.0f', true)
  if (cfg.telModus or 0) > 0 then
    cfg.telHz = ui.slider('##telhz', cfg.telHz or 30, 2, 30, 'Spieler und Kamera-Auto: %.0f Werte je Sekunde', true)
    if cfg.telModus == 3 then
      cfg.telHzAndere = ui.slider('##telhzb', cfg.telHzAndere or 10, 1, 30, 'uebrige Autos: %.0f Werte je Sekunde', true)
    end
    ui.text('Zusatzbloecke, gelten ab der naechsten Session:')
    if ui.checkbox('Federweg, Radlast, Reifenkraefte, Sprit, KERS', cfg.telErweitert) then cfg.telErweitert = not cfg.telErweitert end
    if ui.checkbox('Reifen: Temperaturen, Druck, Bremsen, Wasser', cfg.telTemp) then cfg.telTemp = not cfg.telTemp end
    if ui.checkbox('Aero: Fluegelbeiwerte, Luftdichte, Bodenfreiheit', cfg.telAero) then cfg.telAero = not cfg.telAero end
  end
  if ui.checkbox('Spur aufzeichnen (Position und Tempo aller Autos)', cfg.spur) then cfg.spur = not cfg.spur end
  if cfg.spur then
    cfg.spurSek = ui.slider('##spursek', cfg.spurSek, 1, 10, 'alle %.0f s', true)
  end
  if ui.checkbox('Zeilen anderer Scripts aus dem CSP-Log mitsichern', cfg.csplog) then cfg.csplog = not cfg.csplog end
end

ac.log('[flugschreiber] geladen, Version ' .. APP_VERSION .. ', Ordner ' .. dir)
