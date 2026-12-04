-- Regenlog: Messwerkzeug fuer das Regen-Projekt. Liest nur, ruft keine physics.set*-Funktion auf.
-- Alle Zeilen beginnen mit [regenlog] und landen in Dokumente\Assetto Corsa\logs\custom_shaders_patch.log.
--
-- Beantwortet:
--   1. Bekommt eine App Physik-Zugriff (physics.allowed()), je Session?
--   2. Welche Mischungen hat jedes Auto (Index, Kurzname, Name)?
--   3. Welche Mischung faehrt die KI bei Regen, wechselt sie von selbst, wann geht sie an die Box?
--   4. Wie verlaufen rainIntensity, rainWetness, rainWater und der Streckengrip?
--   5. Rundenzeiten je Auto mit Mischung und Naesse (fuer das Tempo-Verhaeltnis nass zu trocken).

local SESSION = { [0] = 'Undefined', 'Practice', 'Qualify', 'Race', 'Hotlap', 'TimeAttack', 'Drift', 'Drag' }
local RAIN_PERIOD = 10      -- Sekunden zwischen zwei Wetterzeilen, wenn sich nichts aendert
local RAIN_STEP = 0.02      -- Aenderung, ab der sofort eine Wetterzeile geschrieben wird

local clock = 0
local lastSession = -1
local lastRainLog = -1e9
local lastRain = { -1, -1, -1 }
local cars = {}
local announced = false

local function log(msg) ac.log('[regenlog] ' .. msg) end

local function allowed()
  if not physics or not physics.allowed then return 'physics.allowed fehlt' end
  local ok, v = pcall(physics.allowed)
  return ok and tostring(v) or 'Fehler'
end

local function tyreName(i, idx)
  local ok, v = pcall(ac.getTyresName, i, idx)
  return ok and v or nil
end

local function tyreLongName(i, idx)
  local ok, v = pcall(ac.getTyresLongName, i, idx, false)
  return ok and v or nil
end

local function compoundList(i)
  local out = {}
  for idx = 0, 11 do
    local short = tyreName(i, idx)
    if not short or short == '' then break end
    out[#out + 1] = string.format('%d:%s (%s)', idx, short, tostring(tyreLongName(i, idx) or '?'))
  end
  return table.concat(out, '; ')
end

local function wearAndWater(car)
  local wear, water = 0, 0
  for w = 0, 3 do
    local wh = car.wheels[w]
    wear = wear + (wh.tyreWear or 0) / 4
    water = math.max(water, wh.waterThickness or 0)
  end
  return wear, water
end

local function rainText(sim)
  return string.format('regen=%.3f naesse=%.3f wasser=%.3f grip=%.3f luft=%.1f strecke=%.1f wind=%.0f',
    sim.rainIntensity or -1, sim.rainWetness or -1, sim.rainWater or -1, sim.roadGrip or -1,
    sim.ambientTemperature or -1, sim.roadTemperature or -1, sim.windSpeedKmh or -1)
end

local function snapshot(car)
  return {
    compound = car.compoundIndex,
    rainTyres = car.isAIUsingRainTyres,
    toPits = car.isAIGoingToPits,
    inPit = car.isInPit,
    inPitlane = car.isInPitlane,
    laps = car.lapCount,
  }
end

local function announceSession(sim)
  log(string.format('SESSION index=%d typ=%s physics.allowed=%s autos=%d strecke=%s/%s csp=%s (%s) | %s',
    sim.currentSessionIndex or -1, SESSION[sim.raceSessionType] or tostring(sim.raceSessionType), allowed(),
    sim.carsCount, tostring(ac.getTrackID()), tostring(ac.getTrackLayout()),
    tostring(ac.getPatchVersion()), tostring(ac.getPatchVersionCode()), rainText(sim)))
  cars = {}
  for i = 0, sim.carsCount - 1 do
    local car = ac.getCar(i)
    if car then
      cars[i] = snapshot(car)
      log(string.format('AUTO %d %s fahrer=%s ki=%s level=%.2f mischung=%d (%s) regenreifen=%s | %s',
        i, tostring(ac.getCarID(i)), tostring(ac.getDriverName(i)), tostring(car.isAIControlled), car.aiLevel or -1,
        car.compoundIndex or -1, tostring(tyreName(i, -1)), tostring(car.isAIUsingRainTyres), compoundList(i)))
    end
  end
end

local function carLine(i, car, what, sim)
  local wear, water = wearAndWater(car)
  log(string.format('%s t=%.0f auto=%d %s runde=%d pos=%d mischung=%d (%s) regenreifen=%s willbox=%s box=%s gasse=%s verschleiss=%.3f wasserfilm=%.4f | %s',
    what, clock, i, tostring(ac.getCarID(i)), car.lapCount or -1, car.racePosition or -1, car.compoundIndex or -1,
    tostring(tyreName(i, -1)), tostring(car.isAIUsingRainTyres), tostring(car.isAIGoingToPits), tostring(car.isInPit),
    tostring(car.isInPitlane), wear, water, rainText(sim)))
end

function script.update(dt)
  clock = clock + dt
  local sim = ac.getSim()
  if not sim then return end

  -- Erste Session: ac.onSessionStart feuert laut SDK nicht beim Laden, deshalb selbst am Index erkennen.
  if not announced or sim.currentSessionIndex ~= lastSession then
    announced = true
    lastSession = sim.currentSessionIndex
    announceSession(sim)
  end

  local r = { sim.rainIntensity or 0, sim.rainWetness or 0, sim.rainWater or 0 }
  local changed = math.abs(r[1] - lastRain[1]) > RAIN_STEP or math.abs(r[2] - lastRain[2]) > RAIN_STEP
    or math.abs(r[3] - lastRain[3]) > RAIN_STEP
  local wet = r[1] > 0 or r[2] > 0 or r[3] > 0
  if changed or (wet and clock - lastRainLog > RAIN_PERIOD) or clock - lastRainLog > 120 then
    lastRain, lastRainLog = r, clock
    log(string.format('WETTER t=%.0f %s', clock, rainText(sim)))
  end

  for i = 0, sim.carsCount - 1 do
    local car, old = ac.getCar(i), cars[i]
    if car and old then
      if car.compoundIndex ~= old.compound then carLine(i, car, 'MISCHUNG ' .. tostring(old.compound) .. '->' .. tostring(car.compoundIndex), sim) end
      if car.isAIUsingRainTyres ~= old.rainTyres then carLine(i, car, 'REGENREIFEN ' .. tostring(car.isAIUsingRainTyres), sim) end
      if car.isAIGoingToPits ~= old.toPits then carLine(i, car, 'WILLBOX ' .. tostring(car.isAIGoingToPits), sim) end
      if car.isInPit ~= old.inPit then carLine(i, car, car.isInPit and 'BOX an' or 'BOX ab', sim) end
      if car.isInPitlane ~= old.inPitlane then carLine(i, car, car.isInPitlane and 'GASSE ein' or 'GASSE aus', sim) end
      if car.lapCount ~= old.laps then
        carLine(i, car, string.format('RUNDE zeit=%.3f', (car.previousLapTimeMs or 0) / 1000), sim)
      end
      cars[i] = snapshot(car)
    elseif car then
      cars[i] = snapshot(car)
    end
  end
end

ac.onSessionStart(function(index, restarted)
  log('onSessionStart index=' .. tostring(index) .. ' neustart=' .. tostring(restarted))
  announced = false
end)

function script.windowMain(dt)
  local sim = ac.getSim()
  ui.text('physics.allowed(): ' .. allowed() .. '   Session: ' .. (SESSION[sim.raceSessionType] or '?'))
  ui.text(string.format('Regen %.2f  Naesse %.2f  Wasser %.2f  Grip %.3f', sim.rainIntensity or -1, sim.rainWetness or -1,
    sim.rainWater or -1, sim.roadGrip or -1))
  ui.separator()
  for i = 0, sim.carsCount - 1 do
    local car = ac.getCar(i)
    if car then
      ui.text(string.format('%2d  P%-2d  %-4s idx %d  Regenreifen %s  %s%s', i, car.racePosition or 0, tostring(tyreName(i, -1)),
        car.compoundIndex or -1, car.isAIUsingRainTyres and 'ja' or 'nein', car.isInPitlane and 'Box  ' or '',
        tostring(ac.getDriverName(i))))
    end
  end
end

log('geladen, physics.allowed() = ' .. allowed())
