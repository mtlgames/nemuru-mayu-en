# Nemuru Mayu (`SLPS_025.97`) Save File Layout

All offsets and checksum rules are **verified** from disassembly of `SLPS_025.97` (`0x8003B924`–`0x8003BB58`,
`0x8003C68C`/`0x8003C6B4`, `0x80020144`–`0x800235B8`), `title.bin` (`0x801D11A8`), `center.bin` (`0x801CF2F8`–`0x801CF550`),
and byte-exact verification on a game-written PS1 memory card (`work/saves/base.mcd`).

## PS1 Memory Card Container (`.mcd`, 131,072 bytes = 16 × 8,192 B blocks)

- **Save filenames:** `BISLPS-02597MAYU-G0` through `G3` (4 save slots; `MAYU-GF` for gift transfer).
- **Size per save:** 2 blocks (`16,384` bytes = `0x4000`). Slot 1 in a fresh card occupies blocks 1–2 (`0x2000..0x6000`).
- **Directory frame (`0x80` + slot×`0x80`):** Standard PS1 MC directory entry; byte `0x7F` is the XOR of bytes `0x00..0x7E`.
- **Save header (`blk[0x000..0x200]`, 512 bytes = RAM `0x80128CF0..0x80128EF0`):** Stored verbatim without chained XOR:
  - `+0x00..0x03`: `SC\x13\x02` (3 icon frames, 2 blocks)
  - `+0x04..0x0C`: Slot title in Shift-JIS (`眠ル繭１\0`)
  - `+0x0D..0x21`: Protagonist name copy (displayed on Load screen, NUL-terminated)
  - `+0x22`: Active spirit ID (`0xFF` = none)
  - `+0x23`: Active spirit bond/level (`0x80021470`)
  - `+0x24`: Doll/progress byte (`0x2090`)
  - `+0x2D`: Saved dungeon map ID (`0xFF` = Sanctuary)
  - `+0x2E..0x2F` (`u16`): Play counter (`0x80021E20`)
  - `+0x30..0x31` (`u16`): Current HP (displayed on Load screen)
  - `+0x32..0x33` (`u16`): Max HP (displayed on Load screen)
  - `+0x34..0x3B` (`4×u16`): Base POWER, LIFE, TECH, SPEED (displayed on Load screen)
  - `+0x3C..0x43` (`4×u16`): Current POWER, LIFE, TECH, SPEED (displayed on Load screen)
  - `+0x60..0x1FF`: 16-color palette + 3 × 16×16 4bpp PS1 MC icons

## Chained-XOR Payload (`blk[0x200..0x2D00]`, 86 × 128-byte frames)

- Unpacks to `0x2A30` (`10,800`) bytes at RAM `0x80128EF0..0x8012B920` (`SAVE_BASE + 0x200..0x2C30`).
- Each 128-byte frame `i` (`0..85`) stores:
  - `frame[0]`: chained XOR checksum = `prev ^ frame[1] ^ frame[2] ^ ... ^ frame[127]`, where `prev = 0x00` for `i = 0` and `prev = frame_{i-1}[0]` for `i > 0` (`SLPS_025.97 @ 0x8003C68C` / `0x8003C6B4`).
  - `frame[1..127]`: 127 bytes of raw save payload (`85 × 127 + 5 = 10,800 = 0x2A30` bytes; trailing bytes in frame 85 are zero-padded).

## Verified Payload Fields (`SAVE_BASE = 0x80128CF0`; payload offset = `ram_off - 0x200`)

| `SAVE_BASE` offset | Payload offset | RAM address | Size | Meaning |
|---|---|---|---|---|
| `+0x0307` | `+0x0107` | `0x80128FF7` | `u8` | Sanctuary tutorial step (`0` = free hub) |
| `+0x031C` | `+0x011C` | `0x8012900C` | bitmask | Story / event flags (`word = id >> 5`, `bit = id & 31`; `0x80022CA8`/`CD8`/`D08`) |
| `+0x1338` | `+0x1138` | `0x8012A028` | `4×u8` | Saved dungeon coordinates (`x>>8, y>>8, z>>8, ang>>8`; `0x80022EE8`) |
| `+0x1779` | `+0x1579` | `0x8012A469` | 20 B | Protagonist name (NUL-terminated Shift-JIS/ASCII; `0x80020144`) |
| `+0x178E` | `+0x158E` | `0x8012A47E` | `u8` | Active spirit ID (`0xFF` = none, `0..3` = spirits; `0x80022548`) |
| `+0x1790` | `+0x1590` | `0x8012A480` | `u16` | Parameter growth seed (`0x180`) |
| `+0x179A` | `+0x159A` | `0x8012A48A` | `u16` | Base POWER |
| `+0x179C` | `+0x159C` | `0x8012A48C` | `u16` | Base LIFE |
| `+0x179E` | `+0x159E` | `0x8012A48E` | `u16` | Base TECH |
| `+0x17A0` | `+0x15A0` | `0x8012A490` | `u16` | Base SPEED |
| `+0x17A8` | `+0x15A8` | `0x8012A498` | `u16` | Max HP |
| `+0x1E16` | `+0x1C16` | `0x8012AB06` | `u16` | Current HP |
| `+0x1E18` | `+0x1C18` | `0x8012AB08` | `u16` | Image Points (`0..9999`, clamped by `0x80021894`) |
| `+0x1FB5` | `+0x1DB5` | `0x8012ACA5` | array | Magic / skill levels (`0x80022108`) |
| `+0x1FD0` | `+0x1DD0` | `0x8012ACC0` | 80 B | Bestiary Seen bitmask (640 bits; `0x8002356C`) |
| `+0x2020` | `+0x1E20` | `0x8012AD10` | 80 B | Bestiary Analyzed bitmask (640 bits; `0x8002356C`) |
| `+0x20A8` | `+0x1EA8` | `0x8012AD98` | `14×u16` | Equipment / inventory item IDs (`0xFFFF` = empty; `0x800211CC`) |
| `+0x20C6` | `+0x1EC6` | `0x8012ADB6` | `3×2 B` | Equipped slots (`(id, level)` pairs; `0x80021F7C`) |
