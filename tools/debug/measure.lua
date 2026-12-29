-- Use instead of warp.lua for a marker tour. Track direct draws and box capacities.
dofile(ROOT .. "tools/debug/warp.lua")
local mem = PCSX.getMemPtr()
local seen = {}
if MKEYS then
  local buttons = {c="circle", x="cross", t="triangle", s="square", d="down", u="up", r="right", l="left"}
  L.on_frame(function(n)
    local dt = n - (KEYSTART or 1650)
    if dt >= 0 and dt % 90 == 0 then
      local key = buttons[MKEYS:sub(dt/90+1, dt/90+1)]
      if key then L.press(key, 6) end
    end
  end)
end
local function logOnce(s)
  if not seen[s] then L.log(s); seen[s] = true end
end
local function sample(p)
  local s = ""
  for i = 0, 31 do
    local b = mem[(p + i) % 0x200000]
    if b == 0 and i > 4 then break end
    s = s .. ((b >= 32 and b < 127) and string.char(b) or ".")
  end
  return s
end
L.on_exec(0x8005B6FC, function()
  local g = PCSX.getRegisters().GPR.n
  if g.ra ~= 0x80157FA0 and g.ra ~= 0x801556EC then
    logOnce(string.format("DRAW %08X %08X %d %d %s", g.ra, g.a3, g.a0, g.a1, sample(g.a3)))
  end
end)
-- Replay the map's own 3A choice layout after the initial warp/fade.
if CHOICES then
  local injected = false
  L.on_exec(0x801C73B4, function()
    if injected or mem[0x163058] ~= 10 then return end
    injected = true
    local p = 0x1B4188
    local function emit(b) mem[p] = b; p = p + 1 end
    for _, b in ipairs({0x23,212,0,0x38,1,0x10,2,0x10,1,0,0x3a,#CHOICES,#CHOICES}) do emit(b) end
    for i, option in ipairs(CHOICES) do
      emit(option[1]); emit(option[2]); emit(i+5); emit(0); emit(#option[3])
      for j = 1, #option[3] do emit(option[3]:byte(j)) end
      emit(0)
    end
    for i = 1, 64 do emit(0) end
    emit(0x49)
  end)
end
L.on_exec(0x80152310, function()
  local g = PCSX.getRegisters().GPR.n
  local p = 0x162174 + 920 * (g.a0 % 256)
  logOnce(string.format("BOX %08X %08X %d %dx%d %s", g.ra, g.a1, g.a0,
    mem[p + 0x16], mem[p + 0x17], sample(g.a1)))
end)
