; Dialogue engine additions. tools/insert.py assembles this against a fresh copy of the disc files.
;
;   07 n, 0A n, 0B n   expand dictionary word (bank, n) as a sub-string
;   04 lo hi           the message continues out of line, at entry (lo-1) + (hi-1)*255 of EXT_TABLE
;
;
; The level-1 kanji font holds the English data, so kanji (still selectable in the name entry) are drawn from the
; BIOS font instead, and narrow letters take codes of their own (tools/narrow.py).
;
; NARROW, CODE, DICT_OFFS, DICT_WORDS, EXT_TABLE and SCAN are inside the old kanji font, set by the caller.

.psx

GLYPH_LOOKUP    equ 0x8001FDBC  ; (code) -> 17-byte glyph
GLYPH_RESUME    equ 0x8001FDC4
CODE_CHECK      equ 0x8001FE8C  ; (code) -> the 12x11 renderer and the measurer have a two-byte glyph for it
KROM2RAWADD     equ 0x8003384C  ; BIOS B(51h): (code) -> 16x15 glyph in ROM

PUSH_SUBSTRING  equ 0x80155D24  ; (string, resume) -> string
DIALOGUE_TABLE  equ 0x80160730  ; handlers by position in the control byte list at 8016070C
INSTANT_TABLE   equ 0x801607BC  ; same, for the renderer that draws a box at once
SCAN_LOAD       equ 0x801523CC  ; the voice-cue scanner reads the message here
SCAN_BACK       equ 0x801523D4
SCAN_LIMIT      equ 1000

CLASS_LINE      equ 0x8015138C  ; (records, x, y, title, class) the save summary's class line
SPRITE_COLOURS  equ 0x80151558  ; (sprite record + 0x0E, title or class) its gradient
SPRITE_TEMPLATE equ 0x8014BB72  ; the class line's sprites as the original lays them out
MEMCPY          equ 0x800492F8
HIDDEN          equ 0x200       ; a sprite y that is off the screen
SECOND_ROW      equ 0xD8        ; free texture rows under every save summary (and the one after it)
WIDTH           equ 0x8005BB5C  ; (string) -> 4 px units
DRAW            equ 0x8005B6FC  ; (VRAM x, y, 0, string)
DOLL_WIDTH      equ 108         ; px, "Demon King's Doll" in the narrow font

.open GAME, 0x80147390
.org DIALOGUE_TABLE + 6*4       ; 04
  .word expand_external
.org DIALOGUE_TABLE + 9*4       ; 07
  .word expand_word
.org DIALOGUE_TABLE + 12*4      ; 0A, 0B
  .word expand_word
  .word expand_word
.org INSTANT_TABLE + 6*4
  .word expand_external
.org INSTANT_TABLE + 9*4
  .word expand_word
.org INSTANT_TABLE + 12*4
  .word expand_word
  .word expand_word
.org SCAN_LOAD
  j     spell_out
  nop
.close

.open GAME, 0x80147390
.org CLASS_LINE
  j     draw_class_line
  nop
.close

; The load and save panels, three copies of one routine. The name is measured by name_fit; the location's sprite is
; as wide as the measured text (the original took 6 px a byte, which only two-byte characters are).
.open TITLE, 0x80163058
.org 0x801D0F58
  jal   name_fit
.org 0x801D1138
  jal   WIDTH
.org 0x801D1148
  sll   v0, v0, 2
  .fill 5 * 4, 0
.close

.open CENTER, 0x80163058
.org 0x801CFCC4
  jal   name_fit
.org 0x801CFEA4
  jal   WIDTH
.org 0x801CFEB4
  sll   v0, v0, 2
  .fill 5 * 4, 0
; The doll screen's name. The original joins class and suffix in 16 bytes of stack and shows 72 px; DOLL_NAMES holds
; the five names whole. The suffix's own lui/addiu pair stays between the patches, loading a1 for nobody.
.org 0x801D3464
  li    v0, DOLL_WIDTH / 4      ; of the texture it clears
.org 0x801D34B4
  lui   t0, hi(DOLL_NAMES)
  addiu t0, t0, lo(DOLL_NAMES)
  sll   t1, s0, 2               ; s0 = class
  addu  t1, t0, t1
  lw    a3, 0(t1)
  nop
.org 0x801D34D0
  nop
.org 0x801D34E8
  nop
.org 0x8019B6D6                 ; width of its sprite
  .byte DOLL_WIDTH
; Labels whose sprite was as wide as the Japanese text. A sprite is centred on its place, so each gets the width of
; its own English text (tests/test_hook.py compares them).
; Dream > GUIDE: the six goals, in the list and alone once chosen
.org 0x80187E3E :: .byte 144
.org 0x80187E43 :: .byte 144
.org 0x80187E48 :: .byte 168
.org 0x80187E4D :: .byte 132
.org 0x80187E52 :: .byte 120
.org 0x80187E57 :: .byte 144
.org 0x80187E61 :: .byte 144
.org 0x80187E66 :: .byte 144
.org 0x80187E6B :: .byte 168
.org 0x80187E70 :: .byte 132
.org 0x80187E75 :: .byte 120
.org 0x80187E7A :: .byte 144
; their centres (low byte of x), so that all still start at x = -88; the last two kept their width
.org 0x80188D01 :: .byte -16
.org 0x80188D0A :: .byte -16
.org 0x80188D13 :: .byte -4
.org 0x80188D1C :: .byte -22
.org 0x80188D71 :: .byte -16
.org 0x80188DAB :: .byte -16
.org 0x80188DF7 :: .byte -4
.org 0x80188E0D :: .byte -22
.org 0x801AFC34 :: .byte 36     ; "Effect" on its plate beside an item's description
; The weapon types of ITEM > TRANSFORM share one string of 108 px, with the weapon's kind right behind it. Four cells
; of 24 px and one of 12: the short one was the fourth, now it is the fifth ("Bow").
.org 0x801AF69B :: .byte 0x39   ; low byte of the fourth's shape: 24 px
.org 0x801AF6A6 :: .byte 0x34   ; the fifth's: 12 px
.org 0x801AF6AA :: .byte 96     ; where the fifth starts
.close

.open EVMENU, 0x801F3728
.org 0x801F5598
  jal   name_fit
.org 0x801F5778
  jal   WIDTH
.org 0x801F5788
  sll   v0, v0, 2
  .fill 5 * 4, 0
.close

.open EXE, 0x8000F800
.org GLYPH_LOOKUP
  j     glyph
  nop
.org CODE_CHECK
  j     is_glyph
  nop

.org CODE
.area CODE_ROOM

is_glyph:
  andi  t0, a0, 0xFFFF
  addiu v0, t0, 0x7EC0          ; 8140..9872, as before
  andi  v0, v0, 0xFFFF
  sltiu v0, v0, 0x1733
  bnez  v0, @@done
  ori   v1, zero, 0x8540        ; narrow leads 85, 86
  subu  v1, t0, v1              ; (bounds past 7FFF don't fit a signed immediate)
  sltiu v0, v1, 0x200
  bnez  v0, @@done
  ori   v1, zero, 0xEB00        ; narrow leads EB..EF
  subu  v1, t0, v1
  sltiu v0, v1, 0x500
@@done:
  jr    ra
  nop

; a0 = Shift-JIS code
glyph:
  andi  t0, a0, 0xFFFF
  srl   t1, t0, 8
  addiu t2, t1, -0x85           ; k = the lead's place in LEADS
  sltiu v0, t2, 2
  bnez  v0, @@narrow
  nop
  addiu t2, t1, -0xEB
  sltiu v0, t2, 5
  bnez  v0, @@narrow
  addiu t2, t2, 2
  ori   v0, zero, 0x889F        ; level-1 kanji, 889F..9872
  subu  v0, t0, v0
  sltiu v0, v0, 0x9873 - 0x889F
  bnez  v0, draw_kanji
  nop
  addiu sp, sp, -0x20           ; the two instructions under the jump
  j     GLYPH_RESUME
  sw    s0, 0x10(sp)
@@narrow:                       ; NARROW + 17 * (188 * k + trail - 0x40 - (trail >= 0x80))
  li    t3, 188
  multu t2, t3
  andi  t4, t0, 0xFF
  sltiu t5, t4, 0x80
  xori  t5, t5, 1
  addiu t4, t4, -0x40
  subu  t4, t4, t5
  mflo  t2
  addu  t2, t2, t4
  sll   t4, t2, 4
  addu  t4, t4, t2
  li    v0, NARROW
  jr    ra
  addu  v0, v0, t4

; Shrink the BIOS 16x15 glyph to 11x11 by folding the most alike neighbouring lines together, rows first, then
; columns. 0x10(sp): up to 15 rows. 0x30(sp): up to 15 columns.
draw_kanji:
  addiu sp, sp, -0x58
  sw    ra, 0x54(sp)            ; before the call: in its delay slot ra is already the new one
  jal   KROM2RAWADD
  nop
  li    t0, 0
@@load:
  lbu   t1, 0(v0)
  lbu   t2, 1(v0)
  addiu v0, v0, 2
  sll   t1, t1, 8
  or    t1, t1, t2
  srl   t1, t1, 1               ; the right-hand column is always blank
  addu  t3, sp, t0
  sh    t1, 0x10(t3)
  addiu t0, t0, 2
  sltiu t4, t0, 30
  bnez  t4, @@load
  nop
  jal   shrink
  addiu a0, sp, 0x10
  addiu a0, sp, 0x10
  addiu a1, sp, 0x30
  li    a2, 11
  jal   turn
  li    a3, 15
  jal   shrink
  addiu a0, sp, 0x30
  addiu a0, sp, 0x30
  addiu a1, sp, 0x10
  li    a2, 11
  jal   turn
  li    a3, 11
  ; pack 11 rows of 12 pixels, the right one blank
  li    v0, shrunk
  move  t9, v0
  li    t0, 0                   ; row offset
  li    t1, 0                   ; bits
  li    t2, 0                   ; how many of them are unwritten
@@row:
  addu  t3, sp, t0
  lhu   t4, 0x10(t3)
  sll   t1, t1, 12
  sll   t4, t4, 1
  or    t1, t1, t4
  addiu t2, t2, 12
@@byte:
  addiu t2, t2, -8
  srlv  t5, t1, t2
  sb    t5, 0(t9)
  sltiu t6, t2, 8
  beqz  t6, @@byte
  addiu t9, t9, 1
  addiu t0, t0, 2
  sltiu t3, t0, 22
  bnez  t3, @@row
  nop
  sll   t5, t1, 4               ; 132 bits: four are left
  sb    t5, 0(t9)
  lw    ra, 0x54(sp)
  nop
  jr    ra
  addiu sp, sp, 0x58

; a0 = 15 lines. Fold the closest neighbouring pair (first of the fewest differing pixels) until 11 are left.
shrink:
  li    t9, 15
@@again:
  li    t8, 0x7FFF              ; fewest differing pixels so far
  li    t7, 0                   ; and where
  li    t0, 0
@@scan:
  addu  t1, a0, t0
  lhu   t2, 0(t1)
  lhu   t3, 2(t1)
  li    t4, 0
  xor   t2, t2, t3
@@bits:
  beqz  t2, @@counted
  addiu t5, t2, -1
  and   t2, t2, t5
  b     @@bits
  addiu t4, t4, 1
@@counted:
  slt   t5, t4, t8
  beqz  t5, @@next
  nop
  move  t8, t4
  move  t7, t0
@@next:
  addiu t0, t0, 2
  addiu t1, t9, -1
  sll   t1, t1, 1
  slt   t5, t0, t1
  bnez  t5, @@scan
  nop
  addu  t1, a0, t7
  lhu   t2, 0(t1)
  lhu   t3, 2(t1)
  addiu t9, t9, -1
  or    t2, t2, t3
  sh    t2, 0(t1)
  sll   t6, t9, 1
  addiu t0, t7, 2
@@move:                         ; close the gap
  slt   t5, t0, t6
  beqz  t5, @@moved
  addu  t1, a0, t0
  lhu   t2, 2(t1)
  addiu t0, t0, 2
  b     @@move
  sh    t2, 0(t1)
@@moved:
  li    t1, 11
  bne   t9, t1, @@again
  nop
  jr    ra
  nop

; a0 = a2 lines of a3 pixels (the highest bit is the first), a1 = the a3 lines of a2 pixels seen the other way.
turn:
  li    t0, 0
@@x:
  li    t1, 0
  li    t2, 0
  addiu t3, a3, -1
  subu  t3, t3, t0
@@y:
  sll   t4, t2, 1
  addu  t4, t4, a0
  lhu   t5, 0(t4)
  addiu t2, t2, 1
  srlv  t5, t5, t3
  andi  t5, t5, 1
  sll   t1, t1, 1
  slt   t4, t2, a2
  bnez  t4, @@y
  or    t1, t1, t5
  sll   t4, t0, 1
  addu  t4, t4, a1
  sh    t1, 0(t4)
  addiu t0, t0, 1
  slt   t4, t0, a3
  bnez  t4, @@x
  nop
  jr    ra
  nop

; a0 = the code byte. Returns the address of the dictionary word, having pushed the message after the code.
expand_word:
  lbu   v0, 0(a0)
  lbu   v1, 1(a0)
  addiu t0, v0, -7
  beqz  t0, @@bank
  li    t0, 0
  addiu t0, v0, -9              ; 0A -> 1, 0B -> 2
@@bank:
  sll   t1, t0, 8
  subu  t1, t1, t0              ; bank * 255
  addu  t1, t1, v1
  sll   t1, t1, 1
  li    t2, DICT_OFFS - 2
  addu  t1, t1, t2
  lhu   t1, 0(t1)
  addiu a1, a0, 2
  li    a0, DICT_WORDS
  j     PUSH_SUBSTRING
  addu  a0, a0, t1

expand_external:
  lbu   v0, 1(a0)
  lbu   v1, 2(a0)
  nop
  addiu v1, v1, -1
  sll   t0, v1, 8
  subu  t0, t0, v1              ; (hi - 1) * 255
  addu  t0, t0, v0
  sll   t0, t0, 2
  li    t1, EXT_TABLE - 4
  addu  t0, t0, t1
  lw    v0, 0(t0)
  nop
  jr    ra
  nop

; a1 = message. Spell it out into SCAN, so the scanner sees the words. Keeps a0-a3.
spell_out:
  move  t0, a1                 ; source
  li    t1, SCAN                ; destination
  li    t2, SCAN + SCAN_LIMIT
  li    t3, 0                   ; where to resume after a dictionary word
@@next:
  lbu   v0, 0(t0)
  addiu t0, t0, 1
  bnez  v0, @@byte
  sltiu v1, v0, 0x20
  beqz  t3, @@done
  nop
  move  t0, t3
  b     @@next
  li    t3, 0
@@byte:
  beqz  v1, @@copy
  addiu t4, v0, -4
  beqz  t4, @@external
  addiu t4, v0, -7
  beqz  t4, @@word
  li    t5, 0
  addiu t4, v0, -0x0A
  sltiu t6, t4, 2
  bnez  t6, @@word
  addiu t5, v0, -9
  ; another control: copy it with its arguments, so that none is read as a code
  la    t4, arguments
  addu  t4, t4, v0
  lbu   t4, 0(t4)
  nop
@@argument:
  sb    v0, 0(t1)
  addiu t1, t1, 1
  sltu  t6, t1, t2
  beqz  t6, @@done
  nop
  beqz  t4, @@next
  addiu t4, t4, -1
  lbu   v0, 0(t0)
  addiu t0, t0, 1
  b     @@argument
  nop
@@copy:
  sb    v0, 0(t1)
  addiu t1, t1, 1
  sltu  t6, t1, t2
  bnez  t6, @@next
  nop
  b     @@done
  nop
@@word:                         ; t5 = bank
  lbu   v1, 0(t0)
  addiu t3, t0, 1
  sll   t6, t5, 8
  subu  t6, t6, t5
  addu  t6, t6, v1
  sll   t6, t6, 1
  li    t4, DICT_OFFS - 2
  addu  t6, t6, t4
  lhu   t6, 0(t6)
  li    t0, DICT_WORDS
  b     @@next
  addu  t0, t0, t6
@@external:
  lbu   v0, 0(t0)
  lbu   v1, 1(t0)
  nop
  addiu v1, v1, -1
  sll   t4, v1, 8
  subu  t4, t4, v1
  addu  t4, t4, v0
  sll   t4, t4, 2
  li    t5, EXT_TABLE - 4
  addu  t4, t4, t5
  lw    t0, 0(t4)
  b     @@next
  nop
@@done:
  sb    zero, 0(t1)
  li    a1, SCAN
  lbu   v0, 0(a1)
  j     SCAN_BACK
  nop

; The save summary's class line, "[title]class.ability", replaces 8015138C (game.bin), which gave each title a fixed
; 24 px. TITLES holds narrow strings: 6 titles, 5 classes with the separator, the 5 without it, 6 abilities. A line
; over 128 px (the texture row's free width, up to the "LIFE POINT" label) puts the ability below, without the
; separator; it is drawn into a free texture row and reached by the sprite's v.
; a0 = three records of two sprites (x, y, w, u, v at +4, and at +0x10), a1, a2 = VRAM x (4 px units) and y,
; a3 = title, 0x10(sp) = class. Returns the units of the first line, which the caller centres.
draw_class_line:
  addiu sp, sp, -0x40
  sw    ra, 0x3C(sp)
  sw    s0, 0x1C(sp)
  sw    s1, 0x20(sp)
  sw    s2, 0x24(sp)
  sw    s3, 0x28(sp)
  sw    s4, 0x2C(sp)
  sw    s5, 0x30(sp)            ; units of the title
  sw    s6, 0x34(sp)            ; and with the class
  sw    s7, 0x38(sp)            ; units of the ability
  move  s0, a0
  move  s1, a1
  move  s2, a2
  move  s3, a3
  lw    s4, 0x50(sp)
  li    a1, SPRITE_TEMPLATE     ; as the original did: a0 is still the records
  jal   MEMCPY
  li    a2, 0x6E
  sll   s4, s4, 2               ; from here on, the class's offset in its tables
  li    t0, TITLES
  sll   t1, s3, 2
  addu  t0, t0, t1
  lw    a0, 0(t0)
  nop
  sw    a0, 0x10(sp)
  jal   WIDTH
  nop
  move  s5, v0
  move  a0, s1
  move  a1, s2
  lw    a3, 0x10(sp)
  jal   DRAW
  li    a2, 0

  li    t0, TITLES + 24         ; class with the separator
  addu  t0, t0, s4
  lw    a0, 0(t0)
  nop
  sw    a0, 0x10(sp)
  jal   WIDTH
  nop
  addu  s6, s5, v0
  li    t0, TITLES + 64         ; ability
  sll   t1, s3, 2
  addu  t0, t0, t1
  lw    a0, 0(t0)
  nop
  sw    a0, 0x14(sp)
  jal   WIDTH
  nop
  move  s7, v0
  addu  t0, s6, s7
  slti  t0, t0, 33
  bnez  t0, @@class
  sw    zero, 0x18(sp)          ; the second line's texture row, 0 for a single line
  slti  t0, s2, 0xB4            ; the second of two class lines (duel screen) has its own row
  bnez  t0, @@row
  li    t1, SECOND_ROW
  li    t1, SECOND_ROW + 12
@@row:
  sw    t1, 0x18(sp)
  li    t0, TITLES + 44         ; two lines: the class alone
  addu  t0, t0, s4
  lw    a0, 0(t0)
  nop
  sw    a0, 0x10(sp)
  jal   WIDTH
  nop
  addu  s6, s5, v0
@@class:
  addu  a0, s1, s5
  move  a1, s2
  lw    a3, 0x10(sp)
  jal   DRAW
  li    a2, 0

  lw    t0, 0x18(sp)            ; the ability follows the class, or starts the free row
  addu  a0, s1, s6
  beqz  t0, @@ability
  move  a1, s2
  move  a0, s1
  move  a1, t0
@@ability:
  lw    a3, 0x14(sp)
  jal   DRAW
  li    a2, 0

  addiu a0, s0, 0x0E
  jal   SPRITE_COLOURS
  move  a1, s3
  addiu a0, s0, 0x32
  jal   SPRITE_COLOURS
  srl   a1, s4, 2
  addiu a0, s0, 0x56
  jal   SPRITE_COLOURS
  move  a1, s3

  lw    t0, 0x18(sp)
  nop
  sltiu t0, t0, 1               ; t0 = one line
  sll   t1, s5, 2               ; px of the title
  sll   t2, s6, 2               ; of title and class
  sll   t3, s7, 2               ; of the ability
  bnez  t0, @@place
  li    t4, -6                  ; y of the first line
  li    t4, -13
@@place:
  ; A zero width draws a 256 px band, so each name is split across its two sprites (12 px and the rest, every one
  ; being longer) and the separator's sprite, whose dot the class string carries, is put off the screen.
  li    t9, 12
  sh    zero, 4(s0)
  sh    t4, 6(s0)
  sb    t9, 8(s0)
  sb    zero, 0x0A(s0)
  sh    t9, 0x10(s0)
  sh    t4, 0x12(s0)
  subu  t6, t1, t9
  sb    t6, 0x14(s0)
  sb    t9, 0x16(s0)

  sh    t1, 0x28(s0)
  sh    t4, 0x2A(s0)
  sb    t9, 0x2C(s0)
  sb    t1, 0x2E(s0)
  addu  t6, t1, t9
  sh    t6, 0x34(s0)
  sh    t4, 0x36(s0)
  sb    t6, 0x3A(s0)
  subu  t6, t2, t6
  sb    t6, 0x38(s0)

  li    t6, HIDDEN
  sh    t6, 0x4E(s0)
  sb    t3, 0x5C(s0)
  sb    t2, 0x5E(s0)
  sh    t2, 0x58(s0)
  li    t7, -6
  sh    t7, 0x5A(s0)
  bnez  t0, @@return
  addu  v0, s6, s7
  subu  t6, t2, t3              ; two lines: the ability centred under the first
  sra   t6, t6, 1
  sh    t6, 0x58(s0)
  li    t7, -4                  ; clear of the duel screen's divider
  sh    t7, 0x5A(s0)
  sb    zero, 0x5E(s0)
  lw    t6, 0x18(sp)
  nop
  subu  t6, t6, s2
  sb    t6, 0x5F(s0)
  move  v0, s6
@@return:
  lw    ra, 0x3C(sp)
  lw    s0, 0x1C(sp)
  lw    s1, 0x20(sp)
  lw    s2, 0x24(sp)
  lw    s3, 0x28(sp)
  lw    s4, 0x2C(sp)
  lw    s5, 0x30(sp)
  lw    s6, 0x34(sp)
  lw    s7, 0x38(sp)
  jr    ra
  addiu sp, sp, 0x40

; Stands in for the measuring call before the save summary draws the name, into a 120 px texture. s0 = a0 = name.
; A wider one gets its leading default "Cursed One" in the narrow font (NAME_PAIRS: two letters, their code), which
; leaves the longest name 120 px, and s0 points at that copy. Returns the units.
name_fit:
  addiu sp, sp, -0x18
  sw    ra, 0x14(sp)
  jal   WIDTH
  nop
  slti  t0, v0, 31
  bnez  t0, @@out
  nop
  move  t0, s0
  li    t1, NAME_BUFFER
@@pair:
  lbu   t2, 0(t0)
  lbu   t3, 1(t0)
  nop
  beqz  t2, @@rest
  sltiu t4, t2, 0x80
  beqz  t4, @@rest
  li    t5, 2                   ; bytes taken
  addiu t4, t3, -1
  sltiu t4, t4, 0x7F            ; a second ASCII letter
  bnez  t4, @@key
  nop
  li    t3, 0x20
  li    t5, 1
@@key:
  li    t6, NAME_PAIRS
  li    t7, 10
@@find:
  lbu   t8, 0(t6)
  lbu   t9, 1(t6)
  bne   t8, t2, @@no
  nop
  bne   t9, t3, @@no
  nop
  lbu   t8, 2(t6)
  lbu   t9, 3(t6)
  sb    t8, 0(t1)
  sb    t9, 1(t1)
  addiu t1, t1, 2
  b     @@pair
  addu  t0, t0, t5
@@no:
  addiu t7, t7, -1
  bnez  t7, @@find
  addiu t6, t6, 4
@@rest:
  lbu   t2, 0(t0)
  addiu t0, t0, 1
  sb    t2, 0(t1)
  bnez  t2, @@rest
  addiu t1, t1, 1
  li    s0, NAME_BUFFER
  jal   WIDTH
  move  a0, s0
@@out:
  lw    ra, 0x14(sp)
  nop
  jr    ra
  addiu sp, sp, 0x18

; argument bytes of controls 00-1F (tbl/jp.tbl)
arguments:
  .byte 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 2, 2, 1
  .byte 1, 2, 1, 0, 0, 5, 7, 5, 1, 1, 0, 2, 1, 1, 2, 2
shrunk:                         ; the glyph draw_kanji returns
  .fill 17, 0
.align 4
.endarea
.close
