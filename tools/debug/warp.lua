-- Debug warp for Nemuru Mayu (SLPS_025.97): from a cold boot, wait for title.bin entry, then warp directly to any
-- scene, menu, Sanctuary facility, opened list entry, dungeon floor, evmenu event, battle, or credits.
--   python -X utf8 tools/skill.py emu.py "rom/Nemuru Mayu (Japan).cue" --out work/qa/warp --debugger \
--       --script tools/debug/warp.lua --var "SCENE='center_bestiary_entry'" --frames 2000 --sheet
--   options (--var NAME=1): GOD (pin HP/IP), NOENC (disable random encounters), FAST (max stats)
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL; this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>".

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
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

-- Key verified RAM addresses (SLPS_025.97 / game.bin / overlays):
--   0x80147390 (u32): Slot 1 overlay ID (0x04=game.bin, 0x05=opening.bin, 0x06=ending.bin)
--   0x80163058 (u32): Slot 2 overlay ID (0x07=title.bin, 0x08=prolog.bin, 0x09=center.bin, 0x0A=dungeon.bin)
--   0x801F3728 (u32): Slot 3 overlay ID (0x0B=battle.bin, 0x0C=mapdebug.bin, 0x0D..0x1D=evmenu00..16.bin)
--   0x8007BDC8 (u8) : Developer debug mode flag (1 = 2P Start opens title debug / mapdebug)
--   0x80128CF0      : Save / game-state block base (0x2C30 bytes; HP @ +0x1E16, MaxHP @ +0x17A8, IP @ +0x1E18)
--   0x801B60EC (u32): Current map ID in dungeon.bin (0..109)
--   0x801B6E94 (u8) : Random encounter step trigger in dungeon.bin (0 = no encounter)
--   0x8007BDCA (u8) : Unused EXE tail byte -> synthetic warp-stage marker for scene verification
local SLOT2_ID   = 0x80163058
local SLOT3_ID   = 0x801F3728
local DBG_FLAG   = 0x8007BDC8
local SAVE_BASE  = 0x80128CF0
local HP_ADDR    = SAVE_BASE + 0x1E16
local MAXHP_ADDR = SAVE_BASE + 0x17A8
local IP_ADDR    = SAVE_BASE + 0x1E18
local DNG_MAP_ID = 0x801B60EC
local DNG_ENC    = 0x801B6E94
local WARP_STAGE = 0x8007BDCA

-- PROJECT 2: Per-scene definitions
--   title_press : stop at "眠ル繭 PUSH ANY BUTTON" title screen
--   title_ring  : stop at main Zodiac ring menu (NEW / CONFIG / LOAD / CREDIT)
--   title_ret   : value returned from title.bin @ 0x801CE898 into SLPS_025.97 @ 0x8001CCF4
--                 (0=NEW/prolog, 1=CONFIG, 2=LOAD, 3=CREDITS, -3=center, -4=dungeon, -5=prolog_dng)
--   center_ret  : value returned from Sanctuary hub @ 0x801BEF6C
--                 (0=DREAM, 1=DATA, 2=PARAMETER, 3=CONFIG, 4=ITEM, 5=CONNECT, 6=MAGIC, 7=FILING)
--   unlock_all  : populate bestiary (640 bits seen+analyzed), magic slots, IP & high stats
--   dng_warp    : warp_id in dungeon.bin @ 0x801EDFA0 (0..255)
--   dng_battle  : enemy_id to launch immediately via VM op 0x13
--   dng_vm_ops  : extra VM op bytes appended after warp + fade (0x23 <w> 0x38 0x01)
--   dng_camp    : open in-dungeon START camp menu once field loads
--   dng_mapdbg  : open leftover developer mapdebug.bin once field loads
--   after_keys  : list of {delay_frames, button_spec} played after reaching the target hook
local SCENES = {
  -- Title & Prologue
  title_press          = { title_press = true, stage = 0x01 },
  title_ring           = { title_ring = true, stage = 0x02 },
  title_config         = { title_ret = 1, stage = 0x03 },
  title_load           = { title_ret = 2, stage = 0x04 },
  title_credits        = { title_ret = 3, stage = 0x05 },
  prologue_intro       = { title_ret = 0, stage = 0x06 },

  -- Sanctuary Hub & all 8 facilities + opened list entries
  center_hub           = { title_ret = -3, stage = 0x10 },
  center_dream         = { title_ret = -3, center_ret = 0, stage = 0x11 },
  center_data          = { title_ret = -3, center_ret = 1, stage = 0x12 },
  center_parameter     = { title_ret = -3, center_ret = 2, unlock_all = true, stage = 0x13 },
  center_config        = { title_ret = -3, center_ret = 3, stage = 0x14 },
  center_item          = { title_ret = -3, center_ret = 4, unlock_all = true, stage = 0x15 },
  center_item_equip    = { title_ret = -3, center_ret = 4, item_ret = 1, unlock_all = true, stage = 0x16,
                           after_keys = { {110, "circle"}, {70, "circle"}, {70, "circle"} } },
  center_connect       = { title_ret = -3, center_ret = 5, unlock_all = true, stage = 0x17 },
  center_magic         = { title_ret = -3, center_ret = 6, unlock_all = true, stage = 0x18 },
  center_filing        = { title_ret = -3, center_ret = 7, unlock_all = true, stage = 0x19 },
  center_bestiary_list = { title_ret = -3, center_ret = 7, unlock_all = true, stage = 0x1A,
                           after_keys = { {110, "circle"}, {70, "circle"}, {70, "circle"}, {70, "circle"}, {90, "circle"}, {90, "circle"} } },
  center_bestiary_entry= { title_ret = -3, center_ret = 7, unlock_all = true, stage = 0x1B,
                           after_keys = { {110, "circle"}, {70, "circle"}, {70, "circle"}, {70, "circle"}, {90, "circle"}, {90, "circle"}, {110, "circle"} } },
  center_bestiary_lore = { title_ret = -3, center_ret = 7, unlock_all = true, stage = 0x1C,
                           after_keys = { {110, "circle"}, {70, "circle"}, {70, "circle"}, {70, "circle"}, {90, "circle"}, {90, "circle"}, {110, "circle"}, {110, "circle"} } },

  -- Dungeons (all 4 realms + Tower of Dreams + Paradise + Hall of Mirrors)
  dng_red_1f           = { title_ret = -4, dng_warp = 1, stage = 0x20 },
  dng_white_1f         = { title_ret = -4, dng_warp = 54, stage = 0x21 },
  dng_blue_1f          = { title_ret = -4, dng_warp = 107, stage = 0x22 },
  dng_black_1f         = { title_ret = -4, dng_warp = 159, stage = 0x23 },
  dng_tower_1f         = { title_ret = -4, dng_warp = 212, stage = 0x24 },
  dng_paradise         = { title_ret = -4, dng_warp = 239, stage = 0x25 },
  dng_mirror           = { title_ret = -4, dng_warp = 251, stage = 0x26 },

  -- In-dungeon camp menu, evmenu overlays, battles, and mapdebug
  dng_camp_menu        = { title_ret = -4, dng_warp = 212, dng_camp = true, stage = 0x30 },
  evmenu_observatory   = { title_ret = -4, dng_warp = 212, dng_vm_ops = { 0x6D }, stage = 0x31 },
  evmenu_hideout       = { title_ret = -4, dng_warp = 239, dng_vm_ops = { 0x76, 0x00 }, stage = 0x32 },
  evmenu_mist          = { title_ret = -4, dng_warp = 1,   dng_vm_ops = { 0x80 }, stage = 0x33 },
  battle_normal        = { title_ret = -4, dng_warp = 212, dng_battle = 50, stage = 0x34 },
  battle_boss          = { title_ret = -4, dng_warp = 239, dng_battle = 31, stage = 0x35 },
  mapdebug_menu        = { title_ret = -4, dng_warp = 212, dng_mapdbg = true, stage = 0x36 },
}

-- PROJECT 4: Opt-in cheats
local function cheats()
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
end

local cfg = (SCENE and SCENE ~= "") and SCENES[SCENE] or nil
local warped = (SCENE == nil or SCENE == "")
if not cfg and not warped then
  -- 'warp_<n>': any entry of the warp table, with nothing after the fade
  local n = SCENE:match("^warp_(%d+)$")
  if n then cfg = { title_ret = -4, dng_warp = tonumber(n), dng_vm_ops = {}, stage = 0x27 } end
  -- 'vm_<n>_<hex>': the same, then these event commands (docs/re/debug-and-state.md lists the opcodes)
  local at, code = SCENE:match("^vm_(%d+)_(%x+)$")
  if at then
    local ops = {}
    for byte in code:gmatch("%x%x") do ops[#ops + 1] = tonumber(byte, 16) end
    cfg = { title_ret = -4, dng_warp = tonumber(at), dng_vm_ops = ops, stage = 0x28 }
  end
  -- 'battle_<n>_<enemy>': the same, then a battle with that enemy
  local map, enemy = SCENE:match("^battle_(%d+)_(%d+)$")
  if map then cfg = { title_ret = -4, dng_warp = tonumber(map), dng_battle = tonumber(enemy), stage = 0x29 } end
end
if not warped and not cfg then error("warp.lua: no scene " .. tostring(SCENE)) end

local intro_skipped = false
local logo_dismissed = false
local ring_entered = false
local title_dispatched = false
local center_entered = false
local center_dispatched = false
local dng_dispatched = false
local dng_post_done = false
local ring_press_at = nil
local center_press_at = nil
local after_queue = {}
local after_next_at = nil

local function schedule_after()
  if cfg and cfg.after_keys and #cfg.after_keys > 0 then
    for i = 1, #cfg.after_keys do after_queue[i] = cfg.after_keys[i] end
    after_next_at = L.frame + after_queue[1][1]
  end
end

local function seed_unlocks()
  for i = 0, 79 do
    poke(SAVE_BASE + 0x1FD0 + i, 0xFF)
    poke(SAVE_BASE + 0x2020 + i, 0xFF)
  end
  for i = 0, 26 do
    poke(SAVE_BASE + 0x1FB5 + i, 0x10)
  end
  -- Seed equipment/inventory items @ SAVE_BASE + 0x20A8 (14 x u16)
  local items = { 0x000F, 0x0017, 0x0020, 0x0030, 0x0040, 0x0050, 0x0122, 0x0150 }
  for i = 1, #items do
    poke16(SAVE_BASE + 0x20A8 + (i - 1) * 2, items[i])
  end
  poke16(IP_ADDR, 5000)
end

-- Hook 1: Inside title.bin @ 0x801CE8A0 (beq $a0, $v0, 0x801ce948).
--   For title_press: let logo run 1 frame -> skip Copyright+FMV at 0x801CE8B0 -> land on "PUSH ANY BUTTON".
--   For all other scenes: set $a0 = 1 -> jump straight to Zodiac ring menu!
if cfg and cfg.title_press then
  L.on_exec(0x801CEA74, function()
    if peek32(SLOT2_ID) ~= 0x07 or logo_dismissed then return end
    logo_dismissed = true
    L.press("start", 6)
  end)
  L.on_exec(0x801CE8B0, function()
    if peek32(SLOT2_ID) ~= 0x07 or intro_skipped then return end
    intro_skipped = true
    PCSX.getRegisters().GPR.n.v0 = 1  -- branch straight to 0x801CE8D8 (sound init + title screen!)
  end)
  L.on_exec(0x801CED54, function()
    if peek32(SLOT2_ID) ~= 0x07 or warped then return end
    warped = true
    poke(DBG_FLAG, 1)
    poke(WARP_STAGE, cfg.stage or 1)
    L.log("WARP " .. SCENE .. " frame " .. L.frame)
  end)
elseif cfg then
  L.on_exec(0x801CE8A0, function()
    if peek32(SLOT2_ID) ~= 0x07 or intro_skipped then return end
    intro_skipped = true
    poke(DBG_FLAG, 1)
    PCSX.getRegisters().GPR.n.a0 = 1
    L.log("SKIP_INTRO frame " .. L.frame)
  end)
end

-- Hook 2: Inside title.bin @ 0x801CF09C (Zodiac ring menu entry).
if cfg and not cfg.title_press then
  L.on_exec(0x801CF09C, function()
    if peek32(SLOT2_ID) ~= 0x07 or ring_entered then return end
    ring_entered = true
    if cfg.title_ring then
      warped = true
      poke(WARP_STAGE, cfg.stage or 2)
      L.log("WARP " .. SCENE .. " frame " .. L.frame)
    elseif cfg.title_ret ~= nil then
      ring_press_at = L.frame + 40
      L.log("RING_READY frame " .. L.frame)
    end
  end)
end

-- Hook 3: Inside SLPS_025.97 @ 0x8001CCF4 (switch on title.bin return value $v0).
if cfg and cfg.title_ret ~= nil then
  L.on_exec(0x8001CCF4, function()
    if title_dispatched then return end
    title_dispatched = true
    PCSX.getRegisters().GPR.n.v0 = cfg.title_ret
    if cfg.center_ret == nil and cfg.dng_warp == nil and cfg.dng_battle == nil then
      warped = true
      poke(WARP_STAGE, cfg.stage or 3)
      schedule_after()
    end
    L.log("TITLE_RET " .. SCENE .. " v0=" .. tostring(cfg.title_ret) .. " frame " .. L.frame)
  end)
end

-- Hook 4: Inside center.bin: skip first-visit tutorial (0x801BF264) and force Sanctuary facility (0x801BEF6C).
if cfg and cfg.center_ret ~= nil then
  L.on_exec(0x801BF264, function()
    if peek32(SLOT2_ID) ~= 0x09 or center_entered then return end
    PCSX.getRegisters().GPR.n.v0 = 1
  end)
  L.on_exec(0x801BF2B8, function()
    if peek32(SLOT2_ID) ~= 0x09 or center_entered then return end
    center_entered = true
    if cfg.unlock_all then seed_unlocks() end
    center_press_at = L.frame + 15
    L.log("CENTER_READY frame " .. L.frame)
  end)
  L.on_exec(0x801BEF6C, function()
    if peek32(SLOT2_ID) ~= 0x09 or center_dispatched then return end
    center_dispatched = true
    PCSX.getRegisters().GPR.n.v0 = cfg.center_ret
    warped = true
    poke(WARP_STAGE, cfg.stage or 0x11)
    schedule_after()
    L.log("CENTER_RET " .. SCENE .. " v0=" .. tostring(cfg.center_ret) .. " frame " .. L.frame)
  end)
  if cfg.item_ret ~= nil then
    local item_dispatched = false
    L.on_exec(0x801D5C00, function()
      if peek32(SLOT2_ID) ~= 0x09 or item_dispatched then return end
      PCSX.getRegisters().GPR.n.v0 = 1  -- bypass "command sealed" check
    end)
    L.on_exec(0x801D5A6C, function()
      if peek32(SLOT2_ID) ~= 0x09 or item_dispatched then return end
      item_dispatched = true
      PCSX.getRegisters().GPR.n.v0 = cfg.item_ret
      L.log("ITEM_RET " .. SCENE .. " v0=" .. tostring(cfg.item_ret) .. " frame " .. L.frame)
    end)
  end
end

-- Hook 5: Inside dungeon.bin @ 0x801BDA5C (mode=-1 entry script @ 0x8014D81A).
if cfg and (cfg.dng_warp ~= nil or cfg.dng_battle ~= nil or cfg.dng_vm_ops ~= nil) then
  L.on_exec(0x801BDA5C, function()
    if peek32(SLOT2_ID) ~= 0x0A or dng_dispatched then return end
    dng_dispatched = true
    poke(DBG_FLAG, 1)
    -- Seed protagonist name so any dialogue/evmenu renders cleanly
    local def_name = { 0x8E, 0xF4, 0x82, 0xED, 0x82, 0xEA, 0x82, 0xB5, 0x8E, 0xD2, 0x00 }
    if peek(0x8012A469) == 0 then
      for i = 1, #def_name do poke(0x8012A469 + i - 1, def_name[i]) end
    end
    local base = 0x8014D81A
    local w = cfg.dng_warp or 1
    if cfg.dng_battle ~= nil then
      -- 23 <w_lo> <w_hi>  38 01  13 <e_lo> <e_hi> ff ff  49
      local e = cfg.dng_battle
      local ops = { 0x23, w % 256, math.floor(w / 256), 0x38, 0x01, 0x13, e % 256, math.floor(e / 256), 0xFF, 0xFF, 0x49 }
      for i = 1, #ops do poke(base + i - 1, ops[i]) end
      poke16(0x801B603A, e)
      poke(0x801B603C, 0)
      poke(0x801B603D, 1)
    elseif cfg.dng_vm_ops ~= nil then
      -- 23 <w_lo> <w_hi>  38 01  <dng_vm_ops...>  49
      local ops = { 0x23, w % 256, math.floor(w / 256), 0x38, 0x01 }
      for i = 1, #cfg.dng_vm_ops do ops[#ops + 1] = cfg.dng_vm_ops[i] end
      ops[#ops + 1] = 0x49
      for i = 1, #ops do poke(base + i - 1, ops[i]) end
    elseif cfg.dng_camp or cfg.dng_mapdbg then
      -- 06 10 00  23 <w>  38 01  49 enters dungeon free-roam directly so Hook 6 triggers camp/mapdebug
      local short_ops = { 0x06, 0x10, 0x00, 0x23, w % 256, math.floor(w / 256), 0x38, 0x01, 0x49 }
      for i = 1, #short_ops do poke(base + i - 1, short_ops[i]) end
    else
      -- Keep original 0x8014D81A script (06 1c 00  06 10 00  23 <w>  38 02 00) for all standard map warps
      poke(base + 6, 0x23)
      poke(base + 7, w % 256)
      poke(base + 8, math.floor(w / 256))
    end
    if not cfg.dng_camp and not cfg.dng_mapdbg then
      warped = true
      poke(WARP_STAGE, cfg.stage or 0x20)
      schedule_after()
    end
    L.log("DNG_WARP " .. SCENE .. " warp=" .. tostring(w) .. " frame " .. L.frame)
  end)
end

-- Hook 6: In-dungeon field loop (0x801D97E8 reads 1P pad, 0x801D9754 checks DBG_FLAG + 2P START).
if cfg and (cfg.dng_camp or cfg.dng_mapdbg) then
  L.on_exec(0x801D9758, function()
    if peek32(SLOT2_ID) ~= 0x0A or dng_post_done then return end
    dng_post_done = true
    poke(DBG_FLAG, 1)
    if cfg.dng_camp then
      L.press("start", 6)
    elseif cfg.dng_mapdbg then
      -- 0x801D976C reads lhu $v0, 2(0x80144F64) = 0x80144F66; bit 0x0800 = 2P START -> opens mapdebug.bin!
      poke16(0x80144F66, 0x0800)
    end
    warped = true
    poke(WARP_STAGE, cfg.stage or 0x30)
    L.log("DNG_POST " .. SCENE .. " frame " .. L.frame)
  end)
end

local last
L.on_frame(function(n)
  cheats()
  if ring_press_at and n >= ring_press_at and not title_dispatched then
    L.press("circle", 6)
    ring_press_at = n + 30
  end
  if center_press_at and n >= center_press_at and not center_dispatched then
    L.press("circle", 6)
    center_press_at = n + 30
  end
  if after_next_at and n >= after_next_at then
    local step = table.remove(after_queue, 1)
    if step then L.press(step[2], 6) end
    if #after_queue > 0 then
      after_next_at = n + after_queue[1][1]
    else
      after_next_at = nil
    end
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
