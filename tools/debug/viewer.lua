-- String viewer for Nemuru Mayu (SLPS_025.97): boots cold to dungeon.bin, opens the game's own dialogue box
-- (game.bin @ 0x80156804 / 0x8015682C), and renders an arbitrary batch of strings one by one, logging
-- "TEXT <id>" for textcover.py and taking a screenshot of every page right when ctrl 0x03 (wait-for-button) fires.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py "rom/Nemuru Mayu (Japan).cue" --out work/qa/viewer --debugger \
--       --script tools/debug/viewer.lua --var "VIEW_FILE='work/qa/viewer_batch.tsv'" --frames 6000 --sheet
--
-- VIEW_FILE format (TSV, UTF-8, '#' comments ignored):
--   id<TAB>hex_bytes[<TAB>ids]  (raw Shift-JIS/control-code bytes as hex, e.g. "center_001\t83438359..."; the ids
--                            logged for it, comma separated, when one page shows several strings)
--   OR pass VIEW_ADDRS='0x80010C40,0x80010C4C' to display live NUL-terminated RAM strings directly.
--
-- Optional vars:
--   VIEW_WARP=212   (dungeon warp_id for backdrop, default 212 = Dream Tower 1F)
--   VIEW_INSTANT=1  (prepend 0x14 instant-speed code, default 1)
--   VIEW_BOX=0x4F98 (use an existing game.bin window descriptor by file offset)

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function peek32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local SLOT2_ID = 0x80163058
local VM_BUF   = 0x801B4188   -- 0x1E00 bytes; we put VM op chain at +0, current string at +0x1600 (2 KB)
local STR_BUF  = 0x801B5788   -- safe top 2 KB inside dungeon.bin's VM script buffer
local BUTTON   = STR_BUF - 0x10  -- "○"
local REGS     = 0x80162FE4   -- message registers
local FLOORS   = 0x80061768   -- table of floor names
local SAMPLE_FLOOR, SAMPLE_ITEM = 20, 20
local function poke32(a, v)
  for i = 0, 3 do poke(a + i, math.floor(v / 256 ^ i)) end
end
local WARP_ID  = VIEW_WARP or 212
local INSTANT  = (VIEW_INSTANT == nil) and 1 or VIEW_INSTANT

if VIEW_BOX then
  L.on_exec(0x8015256C, function()
    local g = PCSX.getRegisters().GPR.n
    if g.ra == 0x8015681C then
      g.a1 = 0x80147390 + VIEW_BOX
      -- Keep right-side panels clear of the dungeon HUD on this test backdrop.
      if VIEW_CENTER then
        poke(g.a1+4, 0)
        poke(g.a1+5, 0)
      end
      -- Use the front ordering-table layer on the dungeon backdrop. The
      -- bare 56E4 texture normally has a separate UI consumer. Give it
      -- 528C's frame (same size and VRAM origin) for the probe only.
      if VIEW_LAYER then
        poke(g.a1+8, 28)
        poke(g.a1+28, 20)
        if VIEW_BOX == 0x56E4 then
          for _, off in ipairs({0, 20, 36}) do
            for j = 0, 3 do poke(g.a1+off+j, peek(0x80147390+0x528C+off+j)) end
          end
        end
      end
      L.log(string.format("VIEW_BOX %04X", VIEW_BOX))
    end
  end)
end

-- Parse batch of { id = "...", bytes = { ... } } or { id = "...", ram_addr = 0x80... }
local items = {}

local function hex_to_bytes(h)
  local t = {}
  h = h:gsub("%s+", "")
  for i = 1, #h, 2 do
    t[#t + 1] = tonumber(h:sub(i, i + 1), 16)
  end
  return t
end

if VIEW_FILE and VIEW_FILE ~= "" then
  local path = (VIEW_FILE:match("^%a:") or VIEW_FILE:match("^/")) and VIEW_FILE or (ROOT .. VIEW_FILE)
  local f = io.open(path, "r")
  if not f then error("viewer.lua: cannot open VIEW_FILE " .. tostring(path)) end
  for line in f:lines() do
    local s = line:gsub("\r$", "")
    if s ~= "" and not s:match("^%s*#") then
      local id, hx, ids = s:match("^([^\t]+)\t(%x+)\t?([^\t]*)$")
      if id and hx then
        items[#items + 1] = { id = id, bytes = hex_to_bytes(hx), ids = ids ~= "" and ids or id }
      end
    end
  end
  f:close()
elseif VIEW_ADDRS and VIEW_ADDRS ~= "" then
  for tok in VIEW_ADDRS:gmatch("[^,]+") do
    local a = tonumber(tok)
    if a then items[#items + 1] = { id = string.format("%08X", a), ram_addr = a } end
  end
else
  -- Default built-in smoke test: 3 live strings from SLPS_025.97 floor table
  items = {
    { id = "80010D28", ram_addr = 0x80010D28 },
    { id = "80010C68", ram_addr = 0x80010C68 },
    { id = "80010C5C", ram_addr = 0x80010C5C },
  }
end

if #items == 0 then error("viewer.lua: empty item list") end
if #items > 1000 then error("viewer.lua: max 1000 strings per cold boot (split into blocks)") end

-- 04 lo hi at the end: the rest is out of line (asm/hook.asm) and doesn't come back to the page end added below. A
-- second message without letters, 1A 01 3C, then keeps the text on screen: its long wait takes the shot.
local COUNT = #items
do
  local all = {}
  for no, it in ipairs(items) do
    it.no = no
    all[#all + 1] = it
    local b = it.bytes
    if b and #b >= 3 and b[#b - 2] == 4 and b[#b] > 0 and b[#b] <= 8 then
      it.far = true
      all[#all + 1] = { id = it.id, no = no, hold = true }
    end
  end
  items = all
  if #items > 1390 then error("viewer.lua: too many out-of-line strings for one boot") end  -- 4 bytes each before BUTTON
end

local intro_skipped = false
local ring_entered = false
local title_dispatched = false
local dng_dispatched = false
local vm_patched = false
local ring_press_at = nil

local cur_idx = 0
local cur_page = 0
local waiting_page = false
local shot_at = nil
local press_at = nil
local clear_wait_at = nil
local all_done = false

-- 1. Skip logos / movie -> Zodiac ring menu
L.on_exec(0x801CE8A0, function()
  if peek32(SLOT2_ID) ~= 0x07 or intro_skipped then return end
  intro_skipped = true
  PCSX.getRegisters().GPR.n.a0 = 1
end)

L.on_exec(0x801CF09C, function()
  if peek32(SLOT2_ID) ~= 0x07 or ring_entered then return end
  ring_entered = true
  ring_press_at = L.frame + 40
end)

-- 2. Return -4 from title -> enter dungeon.bin (mode -1)
L.on_exec(0x8001CCF4, function()
  if title_dispatched then return end
  title_dispatched = true
  PCSX.getRegisters().GPR.n.v0 = -4
end)

-- 3. Right before dungeon.bin copies the entry VM script into VM_BUF (0x801BDA5C), write warp + fade + 1 dummy op 0x10
L.on_exec(0x801BDA5C, function()
  if peek32(SLOT2_ID) ~= 0x0A or dng_dispatched then return end
  dng_dispatched = true
  -- Seed a non-empty protagonist name at 0x8012A469 (呪われし者) so ctrl 0x08 always expands cleanly
  local def_name = { 0x8E, 0xF4, 0x82, 0xED, 0x82, 0xEA, 0x82, 0xB5, 0x8E, 0xD2, 0x00 }
  if peek(0x8012A469) == 0 then
    for i = 1, #def_name do poke(0x8012A469 + i - 1, def_name[i]) end
  end
  local base = 0x8014D81A
  local ops = { 0x23, WARP_ID % 256, math.floor(WARP_ID / 256), 0x38, 0x01, 0x10, 0x01, 0x20, 0x00, 0x49 }
  for i = 1, #ops do poke(base + i - 1, ops[i]) end
end)

-- 4. Right after 0x800492F8 copies the script into VM_BUF (at 0x801C73B4, start of VM loop), expand the op 0x10 chain
--    to #items slots (4 bytes each: 10 01 20 00) followed by 49 (end VM).
L.on_exec(0x801C73B4, function()
  if peek32(SLOT2_ID) ~= 0x0A or vm_patched then return end
  vm_patched = true
  local pos = VM_BUF + 5  -- right after 23 <w_lo> <w_hi> 38 01 (5 bytes)
  if VIEW_VM then  -- one raw script command (hex), such as a 3A choice menu copied from the built map.bin
    for byte in VIEW_VM:gmatch("%x%x") do
      poke(pos, tonumber(byte, 16))
      pos = pos + 1
    end
    poke(pos, 0x49)
    L.log("VIEWER_VM frame " .. L.frame)
    return
  end
  for i = 1, #items do
    poke(pos + 0, 0x10)
    poke(pos + 1, 0x01)
    poke(pos + 2, 0x20)
    poke(pos + 3, 0x00)
    pos = pos + 4
  end
  poke(pos, 0x49)
  L.log("VIEWER_START count=" .. #items .. " frame " .. L.frame)
end)

-- 5. Hook 0x8015682C (run dialogue string in box 0): substitute STR_BUF filled with items[cur_idx]
L.on_exec(0x8015682C, function()
  if not vm_patched or all_done then return end
  cur_idx = cur_idx + 1
  if cur_idx > #items then
    all_done = true
    L.log("VIEWER_DONE count=" .. COUNT .. " frame " .. L.frame)
    L.stop()
    return
  end
  cur_page = 0
  waiting_page = false
  shot_at = nil
  press_at = nil
  clear_wait_at = nil
  local it = items[cur_idx]
  local raw = {}
  if INSTANT ~= 0 then raw[#raw + 1] = 0x14 end  -- instant text speed
  if it.bytes then
    for i = 1, #it.bytes do raw[#raw + 1] = it.bytes[i] end
  elseif it.ram_addr then
    local a = it.ram_addr
    for i = 0, 1800 do
      local b = peek(a + i)
      if b == 0 then break end
      raw[#raw + 1] = b
    end
  end
  -- Bytes from the file have no terminator: a zero at the end is the last argument of a 15 number.
  -- 01 00 at the end waits until the game closes the box ("Checking the memory card"): replaced by the page end.
  if raw[#raw] == 0 and raw[#raw - 1] == 0x01 and raw[#raw - 5] ~= 0x15 then
    raw[#raw], raw[#raw - 1] = nil, nil
  end
  -- Ensure every string pauses on 0x03 (so ctrl_03_wait shoots it!) and clears the box with 0x06 before next string
  local last1 = raw[#raw]
  local last2 = raw[#raw - 1]
  if VIEW_BOX and not (last1 == 0x03 or (last2 == 0x03 and last1 == 0x06)) then
    -- The game's item windows never wait for a button, so they have no arrow tile: a long wait takes the shot.
    for _, b in ipairs({ 0x1A, 0x01, 0x3C, 0x06 }) do raw[#raw + 1] = b end
  elseif last1 == 0x03 then
    raw[#raw + 1] = 0x06
  elseif not (last2 == 0x03 and last1 == 0x06) then
    raw[#raw + 1] = 0x03
    raw[#raw + 1] = 0x06
  end
  raw[#raw + 1] = 0x00

  -- Sample values for the names a message takes from the registers: 1C reg = a string (a floor, then a button),
  -- 11 reg 80 = the number of an item. Not after 07, whose argument is a dictionary word.
  for reg = 0, 2 do poke32(REGS + 4 * reg, 0) end
  for i = 1, #raw - 2 do
    local reg = raw[i + 1]
    if raw[i - 1] ~= 0x07 and reg < 3 then
      if raw[i] == 0x1C then
        poke32(REGS + 4 * reg, reg == 0 and peek32(FLOORS + 4 * SAMPLE_FLOOR) or BUTTON)
      elseif raw[i] == 0x11 and raw[i + 2] == 0x80 then
        poke32(REGS + 4 * reg, SAMPLE_ITEM)
      end
    end
  end
  for i, b in ipairs({ 0x81, 0x9B, 0 }) do poke(BUTTON + i - 1, b) end
  if it.hold then raw = { 0x1A, 0x01, 0x3C, 0x06, 0x00 } end
  if #raw > 0x800 then error("viewer.lua: string too large " .. it.id) end
  for i = 1, #raw do poke(STR_BUF + i - 1, raw[i]) end
  PCSX.getRegisters().GPR.n.a0 = STR_BUF
  if it.hold then return end
  for id in (it.ids or it.id):gmatch("[^,]+") do L.log("TEXT " .. id) end
end)

-- Width probes for fields without a wait arrow use 01 1E before the page end.
local ink_at, ink_idx = nil, 0
if VIEW_BOX then
  L.on_exec(0x80153A68, function()
    if vm_patched and cur_idx > ink_idx then
      ink_idx = cur_idx
      ink_at = L.frame + 20
    end
  end)
end

-- A long timed wait (01 78) can end a page with no button press: shoot that page too.
local wait_at = nil
L.on_exec(0x80153A68, function()
  if vm_patched and cur_idx > 0 and not all_done and peek(PCSX.getRegisters().GPR.n.a0 + 1) >= 0x20 then
    wait_at = L.frame + 16  -- the box is on screen about 10 frames after its text is drawn
  end
end)

-- 6. Hook 0x80153C14 (ctrl 0x03 wait-for-button): fires when a page finishes drawing.
--    Wait 10 frames for VRAM upload + box fade-in, shoot, then release latch and press Circle to advance.
L.on_exec(0x80153C14, function()
  if not vm_patched or cur_idx < 1 or all_done or waiting_page then return end
  waiting_page = true
  cur_page = cur_page + 1
  shot_at = L.frame + 10
  press_at = L.frame + 14
end)

-- 7. Stop cleanly right after the last item's 0x8015682C returns (at 0x801568BC)
L.on_exec(0x801568BC, function()
  if vm_patched and cur_idx >= #items and not all_done then
    all_done = true
    L.log("VIEWER_DONE count=" .. COUNT .. " frame " .. L.frame)
    L.stop()
  end
end)

L.on_frame(function(n)
  if vm_patched and INSTANT ~= 0 then  -- {reset} at the start of a line brings the normal speed back
    poke(0x8016219D, 0)
    poke(0x8016219E, 0)
  end
  if wait_at and n >= wait_at then
    wait_at = nil
    cur_page = cur_page + 1
    L.shot(string.format("v%04d_%s_p%d.png", items[cur_idx].no, items[cur_idx].id:gsub("[^%w_%-]", "_"), cur_page))
  end
  if ink_at and n >= ink_at then
    L.shot(items[ink_idx].id:gsub("[^%w_%-]", "_") .. "_ink.png")
    ink_at = nil
  end
  if ring_press_at and n >= ring_press_at and not title_dispatched then
    L.press("circle", 6)
    ring_press_at = n + 30
  end
  if shot_at and n >= shot_at then
    shot_at = nil
    local it = items[cur_idx]
    local safe_id = it.id:gsub("[^%w_%-]", "_")
    L.shot(string.format("v%04d_%s_p%d.png", it.no, safe_id, cur_page))
  end
  if press_at and n >= press_at then
    press_at = nil
    waiting_page = false
    L.press("circle", 6)
  end
end)
