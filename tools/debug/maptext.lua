-- Shows every message, choice menu and yes/no prompt of one map, run by the event interpreter itself from the event
-- chunk the game loaded for that map (tools/tour.py maps writes the list and calls this).
--   --script tools/debug/maptext.lua --var "SCENE='warp_1'" --var "ITEMS='work/qa/.../items.tsv'"
-- ITEMS: kind (text, choice, yesno; open: an empty message that opens a menu's box) <TAB> offset of the command from the grid (hex) <TAB> its opcode (hex)
--        <TAB> 1 to close the box first <TAB> script ids, comma separated
-- MAP_ID (optional): load this map in place of the warp's own, for the maps no warp leads to.
-- CHUNK_FILE, CHUNK_AT (optional): grid and events of another map, put CHUNK_AT bytes into the loaded map's chunk, for the
--        maps that crash on loading. As far back as they fit: the field goes on reading the front of its own chunk.
-- Logs "TEXT <id>" as each command starts and shoots every page once it is drawn: p<item>_<id>_<page>.png.
dofile(ROOT .. "tools/debug/warp.lua")

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end

local CHUNK  = 0x80163178  -- where dungeon.bin loads a map: its grid, then its event chunk
local VM_BUF = 0x801B4188  -- the running script, 0x1E00 bytes
local CLOSE  = VM_BUF + 0x1D00  -- 11: close the box
local HOLD   = VM_BUF + 0x1D10  -- 10 with a pause and no text: keeps an unfinished page on screen

local SHIFT  = CHUNK_AT or 0

local items = {}
for line in io.lines(ROOT .. ITEMS) do
  local kind, at, op, close, ids = line:match("^(%a+)\t(%x+)\t(%x+)\t(%d)\t([^\r]+)")
  items[#items + 1] = { kind = kind, addr = CHUNK + SHIFT + tonumber(at, 16), op = tonumber(op, 16), close = close == "1",
                        ids = ids, name = ids:match("^[^,]+") }
end

local cur, page, started, finished = 0, 0, false, false
local closed, held = false, true
local shot_at, press_at, busy = nil, nil, false
local quiet = 0

if MAP_ID then
  L.on_exec(0x801C7480, function() PCSX.getRegisters().GPR.n.v0 = MAP_ID end)
end

-- The interpreter's fetch: s0 is the address of the next command.
L.on_exec(0x801C73B8, function()
  local g = PCSX.getRegisters().GPR.n
  if finished or mem[0x163058] ~= 10 then return end
  if not started then
    if peek(g.s0) ~= 0x49 then return end  -- 49 ends the warp script: the map is loaded and faded in
    started = true
    if CHUNK_FILE then
      local f = io.open(ROOT .. CHUNK_FILE, "rb")
      local bytes = f:read("*a")
      f:close()
      for i = 1, #bytes do poke(CHUNK + SHIFT + i - 1, bytes:byte(i)) end
    end
    for i, b in ipairs({ 0x11 }) do poke(CLOSE + i - 1, b) end
    for i, b in ipairs({ 0x10, 0x03, 0x1A, 0x01, 0x14, 0x00 }) do poke(HOLD + i - 1, b) end
    for _, it in ipairs(items) do
      if peek(it.addr) ~= it.op then
        error(string.format("maptext.lua: %s: opcode %02X at %08X, expected %02X", it.name, peek(it.addr), it.addr, it.op))
      end
    end
    L.shot("field.png")
    L.log("TOUR_START count=" .. #items .. " frame " .. L.frame)
  end
  quiet = 0
  if not held then  -- the last command left text on screen without waiting for a button
    held = true
    page = page + 1
    shot_at = L.frame + 12
    g.s0 = HOLD
    return
  end
  local it = items[cur + 1]
  if not it or it.close and not closed then
    closed = true
    g.s0 = CLOSE
    if not it then
      finished = true
      L.log("TOUR_DONE count=" .. #items .. " frame " .. L.frame)
      L.stop()
    end
    return
  end
  cur, page, closed = cur + 1, 0, false
  busy = false
  held = it.kind ~= "text"
  g.s0 = it.addr
  for id in it.ids:gmatch("[^,]+") do L.log("TEXT " .. id) end
end)

local function page_ready(delay)
  if not started or finished or busy then return end
  busy = true
  page = page + 1
  shot_at = L.frame + delay
  press_at = shot_at + 1
end

L.on_exec(0x80153C14, function()  -- 03: waits for a button
  held = true
  page_ready(16)  -- the last line reaches the screen about ten frames after the wait begins
end)
L.on_exec(0x80157F28, function()  -- a character is drawn
  if started and not finished then held = false; quiet = 0 end
end)
local function menu()
  held = true
  page_ready(16)
end
L.on_exec(0x801575D4, menu)  -- 3A: choice menu input
L.on_exec(0x80150A74, menu)  -- 37: yes / no

L.on_frame(function(n)
  if not started or finished then return end
  quiet = quiet + 1
  poke(0x8016219D, 0)  -- frames per letter of box 0, and its countdown: whole pages at once
  poke(0x8016219E, 0)
  if shot_at and n >= shot_at then
    shot_at = nil
    L.shot(string.format("p%04d_%s_%d.png", cur, items[cur].name, page))
  end
  if press_at and n >= press_at then
    press_at = nil
    busy = false
    quiet = 0
    L.press("circle", 4)
    L.press("-", 2)
  end
  if quiet > 1200 then
    L.fail(string.format("maptext.lua: stuck at %s (item %d of %d), frame %d", items[cur] and items[cur].name or "?",
                         cur, #items, n))
  end
end)
