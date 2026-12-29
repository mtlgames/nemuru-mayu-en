# Game flow, RAM state variables, debug menus, and dialogue hooks

All addresses below are **verified** by MIPS disassembly of `SLPS_025.97`, `game.bin`, `title.bin`, `center.bin`,
`dungeon.bin`, `battle.bin`, and `mapdebug.bin`, and confirmed live in PCSX-Redux (`tools/debug/warp.lua`,
`tools/debug/viewer.lua`, `tools/debug/save.py`).

## Key RAM addresses

| Address | Size | Meaning |
|---|---|---|
| `0x80147390` | `u32` | Slot 1 overlay ID (`0x04`=`game.bin`, `0x05`=`opening.bin`, `0x06`=`ending.bin`) |
| `0x80163058` | `u32` | Slot 2 overlay ID (`0x07`=`title.bin`, `0x08`=`prolog.bin`, `0x09`=`center.bin`, `0x0A`=`dungeon.bin`) |
| `0x801F3728` | `u32` | Slot 3 overlay ID (`0x0B`=`battle.bin`, `0x0C`=`mapdebug.bin`, `0x0D`..`0x1D`=`evmenu00`..`16.bin`) |
| `0x8007BDC8` | `u8` | **Developer debug mode flag** (unlocked via `Up Up Down Down L1 R2 R1 L2` on title; enables 2P START debug menus on title and in dungeon) |
| `0x80144E38` | struct | 1P controller state (`+0x02` `u16` = newly pressed button bitmask; Circle=`0x20`, Start=`0x0800`) |
| `0x80144F64` | struct | 2P controller state (`+0x02` `u16` = newly pressed; `0x0800` opens title debug / `mapdebug.bin`) |
| `0x80128CF0` | `0x2C30` B | Global save / game-state block (`SAVE_BASE`; detailed field map in `tools/debug/save_layout.md`) |
| `0x801B4188` | `0x1E00` B | `dungeon.bin` active VM bytecode execution buffer |
| `0x801B603A` | `u16` | Forced battle `enemy_id` (with `0x801B603C`=`dir`, `0x801B603D`=`dist`; written by `0x801C78FC`) |
| `0x801B60EC` | `u32` | Current dungeon map ID (`0..109`; floor names indexed by `SLPS_025.97 @ 0x80061768`) |
| `0x801B6E94` | `u8` | Dungeon random-encounter step trigger (zeroing disables random encounters) |
| `0x80162174` | struct | Dialogue box slot 0 state (`0`=closed, `4`=active, `5`=finished; read by `game.bin @ 0x801522DC`) |

## Main loop and overlay dispatchers

- **`SLPS_025.97 @ 0x8001CC10`:** loads `opening.bin`, loads `game.bin`, runs `0x8001CC94` (`title.bin`), calls
  `game.bin @ 0x8014D950(ret)`.
- **`title.bin @ 0x801CE898(skip_flag)`:**
  - At `0x801CE8A0`, if `$a0 == 1`, skips Asmik Ace logo (`0x801CE9EC`), copyright (`0x801CEB3C`), opening FMV
    (`0x801CEC28`), and "PUSH ANY BUTTON" screen (`0x801CECD0`), jumping directly to the Zodiac ring (`0x801CF09C`).
  - Returns `$v0` into `SLPS_025.97 @ 0x8001CCF4` (11-entry jump table at `0x80010030` for `$v0 = -6..+4`):
    `0`=New Game (`prolog.bin`), `1`=Config, `2`=Load, `3`=Staff & Contest Credits, `-1`=Sound Debug, `-2`=Movie Debug,
    `-3`=Sanctuary quick-start (`game.bin @ 0x8014D950(-1)`), `-4`=Dungeon quick-start (`-2`), `-5`=Prolog Dungeon (`-3`).
- **`center.bin @ 0x801BEF30` (Sanctuary hub):**
  - `0x801BF264`: `bnez $v0, 0x801bf2b0` skips the first-visit tutorial dialogue when `$v0 != 0`.
  - `0x801BEF6C`: 9-entry jump table at `0x80183870` (`$v0 = -1..7`): `0`=DREAM, `1`=DATA (Save/Load/Gift),
    `2`=PARAMETER, `3`=CONFIG, `4`=ITEM (`0x801D5C00` sealed-command gate; `0x801D5A6C` sub-ring `0`=LOOK, `1`=EQUIP,
    `2`=IP-EXCHANGE, `3`=TRANSFORM), `5`=CONNECT, `6`=MAGIC, `7`=FILING (Bestiary `enmfile.bin`).
- **`dungeon.bin @ 0x801BD944(mode)`:**
  - `mode = -1` (`0x801BDA5C`) copies the entry VM script at `0x8014D81A` (`06 1c 00 06 10 00 23 ff ff 38 02 00`) into
    `0x801B4188` and runs the VM loop (`0x801C72F8`, opcode table `0x801EF020`, 159 entries):
    - `0x06 <u16>` / `0x07 <u16>`: clear / set story flag (`0x80022D08` / `0x80022CD8`).
    - `0x10 <u8 len> <bytes> 00`: open dialogue box (`0x80156804`) and run string (`0x8015682C`).
    - `0x13 <u16 enemy_id> <u16 obj_id>`: launch `battle.bin` (`0xFFFF` = direct encounter, no map object).
    - `0x23 <u16 warp_id>`: load map + spawn position from the 16-byte warp table at `0x801EDFA0` (106 unique maps).
    - `0x38 <sub_op>`: transition dispatcher (`0x00`/`0x01`/`0x03` = 2 bytes; `0x02` = 5 bytes).
    - `0x49`: end VM script and enter free-roam dungeon exploration (`START` = Pause/Camp menu; `2P START` with
      `DBG_FLAG=1` = `DEBUG MAIN MENU 1` / `mapdebug.bin`).
    - `0x6D` (`evmenu02` Observatory), `0x76 <u8>` (`evmenu11` Hideout IP charge), `0x80` (`evmenu15` Mist event),
      `0x97` (`evmenu16` Lawrence's shadow).

## Dialogue viewer hook (`tools/debug/viewer.lua`)

- `game.bin @ 0x8015682C($a0 = str_ptr, $a1 = can_skip)` renders any NUL-terminated string in dialogue box slot 0.
- `game.bin @ 0x80153C14` fires once per `0x03` (wait-for-button) control code once the page finishes drawing into
  VRAM. Prepending `0x14` (instant text speed) and appending `0x03 0x06 0x00` lets `viewer.lua` display and shoot up
  to 1,000 arbitrary strings per cold boot and log `TEXT <id>` for `textcover.py`.
