-- Opt-in playtest cheat for Nemuru Mayu (SLPS_025.97): no warp, no debugger required.
--   play.py SESSION --rom build/nemuru_en.cue --script tools/debug/cheat.lua --var GOD=1 [--var FAST=1] [--var NOENC=1]
local mem = PCSX.getMemPtr()
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function peek16(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256
end
local function poke16(a, v)
  local o = a % 0x200000
  v = v % 65536
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256)
end
local function peek32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local SLOT2_ID   = 0x80163058
local SAVE_BASE  = 0x80128CF0
local HP_ADDR    = SAVE_BASE + 0x1E16
local MAXHP_ADDR = SAVE_BASE + 0x17A8
local IP_ADDR    = SAVE_BASE + 0x1E18
local DNG_ENC    = 0x801B6E94

L.on_frame(function()
  if GOD then
    local mhp = peek16(MAXHP_ADDR)
    if mhp > 0 then poke16(HP_ADDR, mhp) end
    poke16(IP_ADDR, 9999)
  end
  if NOENC and peek32(SLOT2_ID) == 0x0A then
    poke(DNG_ENC, 0)
  end
  if FAST then
    poke16(0x8012A48A, 999)
    poke16(0x8012A48C, 999)
    poke16(0x8012A48E, 999)
    poke16(0x8012A490, 999)
    poke16(MAXHP_ADDR, 999)
    poke16(HP_ADDR, 999)
    poke16(IP_ADDR, 9999)
  end
end)
