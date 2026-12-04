-- Flugschreiber: zeichnet jede Session auf, damit Tests ohne Mitschreiben auswertbar sind.
-- Liest nur, ruft keine physics.set*-Funktion auf.
--
-- Ausgabe: Dokumente\Assetto Corsa\logs\flugschreiber\<Datum-Zeit>_<Strecke>_s<Index>_<Typ>.jsonl
--          eine Zeile je Ereignis (JSON), dazu <gleicher Name>_csplog.txt mit den Zeilen anderer Scripts
--          aus dem CSP-Log ([technik], [reliability] ...), weil das CSP-Log beim naechsten Start ueberschrieben wird.
-- Einsammeln und ins Repo bringen: tools/sammeln.py, auswerten: tools/auswerten.py.
--
-- Ereignisse (Feld "e"): start, auto, runde, ereignis, wetter, spur, marke, ende. Feld "t" = Sekunden seit App-Start.

local APP_VERSION = '0.1'
local SESSION = { [0] = 'Undefined', 'Practice', 'Qualify', 'Race', 'Hotlap', 'TimeAttack', 'Drift', 'Drag' }
local FLUSH_PERIOD = 10       -- Sekunden zwischen zwei Schreibvorgaengen
local RAIN_PERIOD = 15        -- Sekunden zwischen Wetterzeilen bei Naesse
local RAIN_STEP = 0.02
local CSPLOG_FIRST = 20       -- erste Sicherung des CSP-Logs nach dem Laden (Startmeldungen der Auto-Scripts)
local CSPLOG_PERIOD = 300
local CSPLOG_TAGS = { '[technik]', '[reliability]', '[flugschreiber]', '[failures]', '[dirty' }
local CSPLOG_MAX_ERRORS = 200

local cfg = ac.storage({ spur = false, spurSek = 2, csplog = true })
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

local enc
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
local function guard(name, fn, ...)
  local ok, err = pcall(fn, ...)
  if ok then return true end
  local key = name .. ': ' .. tostring(err)
  if not errorsSeen[key] and errorCount < 30 then
    errorsSeen[key], errorCount = true, errorCount + 1
    ac.log('[flugschreiber] error in ' .. key)
    lines[#lines + 1] = '{"e":"fehler","teil":' .. str(name) .. ',"text":' .. str(tostring(err)) .. '}'
    dirty = true
  end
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

local function newState(car)
  return {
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
  emit('ende', { grund = reason, autos = #res > 0 and res or EMPTY })
  saveCspLog()
  flush(true)
end

local function startSession(sim)
  endSession('neue Session')
  lines, cars = {}, {}
  errorsSeen, errorCount = {}, 0   -- jede Datei nennt ihre Fehler selbst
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
      })
    end
    st.laps, st.vmax, st.vmaxPos, st.offs, st.contacts = car.lapCount, 0, 0, 0, 0
    st.pitLap, st.fuel = car.isInPitlane, car.fuel or 0
  end
end

function script.update(dt)
  clock = clock + dt
  local sim = ac.getSim()
  if not sim or sim.isReplayActive then return end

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
  if ui.checkbox('Spur aufzeichnen (Position und Tempo aller Autos)', cfg.spur) then cfg.spur = not cfg.spur end
  if cfg.spur then
    cfg.spurSek = ui.slider('##spursek', cfg.spurSek, 1, 10, 'alle %.0f s', true)
  end
  if ui.checkbox('Zeilen anderer Scripts aus dem CSP-Log mitsichern', cfg.csplog) then cfg.csplog = not cfg.csplog end
end

ac.log('[flugschreiber] geladen, Version ' .. APP_VERSION .. ', Ordner ' .. dir)
