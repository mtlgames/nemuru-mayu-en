-- Plays a short list of steps after a debug warp and shoots where asked (tools/tour.py scenes).
--   --script tools/debug/scene.lua --var "SCENE='center_hub'" --var "SKEYS='talk circle 60 s'"
-- SCENE: a warp.lua scene, or '' to start at power-on (with --sav: a real boot from a memory card).
-- SKEYS, separated by spaces, counted from the moment the warp lands:
--   120              wait that many frames
--   s                shoot (s01.png, s02.png ...)
--   circle, l1+up    press for 6 frames, then let go for 10
--   down*4           the same, four times
--   circle*20/s      the same, shooting before each press
--   talk             press circle at each page of dialogue until none has waited for a button for 100 frames, so the two
--   talk/s           languages may differ in pages; /s shoots each page
--   801F3728=0B      wait until the byte holds the value (hex); the run fails after 3000 frames
--   8012AB06:=0100   write bytes (hex, in memory order)
--   call:801DDC3C    call the function at that address once, from the frame hook
--   @load            title_load with a card: load save 1 and stand in the Sanctuary, on DREAM
--   @labyrinth       the same, then into the labyrinth's gate
--   @items           stock the item store (8012A576: {u16 id, u8 count, u8 0}) with the longest names of each type
-- Text appears at once. UNSEAL=1 opens every Sanctuary command. Logs SCENE_DONE when every step has run.
dofile(ROOT .. "tools/debug/warp.lua")

local ROUTES = { load = "250 talk circle 120 talk circle 300 talk 400 talk 100" }
ROUTES.labyrinth = ROUTES.load .. " circle 150 talk circle 150 talk circle 900 talk 700 talk 300"
ROUTES.items = "8012A576:=570002000E00020004000200900002008A00020014000200B900020063010200CE000200CA000200C0000200"
  .. "BE000200480102004A010200470102004C0102004B0102004901020039010200220102008400020083000200820002008100020008010200"
  .. "070102000401020002010200010102005D0102001C01020019010200160102001B0102001A0102001D010200"
SKEYS = SKEYS:gsub("@(%a+)", ROUTES)

local mem = PCSX.getMemPtr()
local STAGE = 0x8007BDCA
local QUIET = 100
local steps, shots = {}, 0
for token in SKEYS:gmatch("%S+") do
  local addr, bytes = token:match("^(%x+):=(%x+)$")
  local wait_at, value = token:match("^(%x+)=(%x+)$")
  local keys, times, each = token:match("^([%a%d+]+)%*(%d+)(/?s?)$")
  if addr then steps[#steps + 1] = { poke = tonumber(addr, 16), bytes = bytes }
  elseif wait_at then steps[#steps + 1] = { byte = tonumber(wait_at, 16), value = tonumber(value, 16) }
  elseif token:match("^call:%x+$") then steps[#steps + 1] = { call = tonumber(token:sub(6), 16) }
  elseif token:match("^%d+$") then steps[#steps + 1] = { frames = tonumber(token) }
  elseif token == "s" then steps[#steps + 1] = { shot = true }
  elseif token == "talk" or token == "talk/s" then steps[#steps + 1] = { talk = true, shoot = token == "talk/s" }
  else
    for _ = 1, tonumber(times or 1) do
      if each == "/s" then steps[#steps + 1] = { frames = 40 }; steps[#steps + 1] = { shot = true } end
      steps[#steps + 1] = { press = keys or token }
    end
  end
end

local function shoot()
  shots = shots + 1
  L.shot(string.format("s%02d.png", shots))
end

local at, due, waited, done = 1, nil, 0, false
local paused, quiet_from = nil, nil -- the frame a page began to wait for a button; the last sign of dialogue
L.on_exec(0x80153C14, function()
  if mem[0x147390] == 4 and not paused then paused = L.frame end
end)
-- A warp skips the setup a real save has, so some lists hold junk where a string pointer belongs. Both discs then read
-- outside RAM and the emulator stops: give strlen and the drawer (below) an empty string instead (a zero in the EXE).
local function guard(reg)
  local g = PCSX.getRegisters().GPR.n
  local a = tonumber(g[reg])
  if a < 0x80000000 or a >= 0x80200000 then
    L.log(string.format("BAD_STRING %08X ra=%08X", a, tonumber(g.ra)))
    g[reg] = 0x8007BDCB
  end
end
L.on_exec(0x8005BCAC, function() guard("a0") end)
if UNSEAL then
  L.on_exec(0x80151698, function()
    if mem[0x147390] == 4 then PCSX.getRegisters().GPR.n.v0 = 1 end
  end)
end

L.on_frame(function(n)
  if mem[0x147390] == 4 then mem[0x16219D] = 0 mem[0x16219E] = 0 end
  if done or (SCENE ~= "" and mem[STAGE % 0x200000] == 0) then return end
  if due and n < due then return end
  due = nil
  while not due do
    local s = steps[at]
    if not s then
      done = true
      L.log("SCENE_DONE frame " .. n)
      L.stop()
      return
    end
    if s.talk then
      quiet_from = quiet_from or n
      if paused and n >= paused + 16 then  -- the last line reaches the screen about ten frames after the wait begins
        if s.shoot then shoot() end
        L.press("circle", 4)
        L.press("-", 6)
        paused, quiet_from, due = nil, n, n + 12
      elseif not paused and n >= quiet_from + QUIET then
        quiet_from = nil
        at = at + 1
      else return end
    elseif s.byte and mem[s.byte % 0x200000] ~= s.value then
      waited = waited + 1
      if waited > 3000 then L.fail(string.format("scene.lua: step %d: %08X never became %02X", at, s.byte, s.value)) end
      return
    else
      waited, paused = 0, nil
      at = at + 1
      if s.frames then due = n + s.frames
      elseif s.shot then shoot()
      elseif s.press then
        L.press(s.press, 6)
        L.press("-", 10)
        due = n + 16
      elseif s.poke then
        for i = 1, #s.bytes, 2 do
          mem[(s.poke + (i - 1) / 2) % 0x200000] = tonumber(s.bytes:sub(i, i + 1), 16)
        end
      elseif s.call then
        local r = PCSX.getRegisters()
        r.GPR.n.ra = r.pc
        r.pc = s.call
        due = n + 1
      end
    end
  end
end)

-- Every string the direct drawer is given, for the log.
local seen = {}
local function text(p)
  local t = {}
  for i = 0, 40 do
    local b = mem[(p + i) % 0x200000]
    if b == 0 then break end
    t[#t + 1] = string.format("%02X", b)
  end
  return table.concat(t)
end
L.on_exec(0x8005B6FC, function()
  guard("a3")
  local s = text(PCSX.getRegisters().GPR.n.a3)
  if s ~= "" and not seen[s] then seen[s] = true; L.log("DRAW " .. s) end
end)
