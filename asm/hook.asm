; Dialogue engine additions. tools/insert.py assembles this against a fresh copy of the disc files.
;
;   07 n, 0A n, 0B n   expand dictionary word (bank, n) as a sub-string
;   04 lo hi           the message continues out of line, at entry (lo-1) + (hi-1)*255 of EXT_TABLE
;
; CODE, DICT_OFFS, DICT_WORDS, EXT_TABLE and SCAN are free space in the unused kanji font, set by the caller.

.psx

PUSH_SUBSTRING  equ 0x80155D24  ; (string, resume) -> string
DIALOGUE_TABLE  equ 0x80160730  ; handlers by position in the control byte list at 8016070C
INSTANT_TABLE   equ 0x801607BC  ; same, for the renderer that draws a box at once
SCAN_LOAD       equ 0x801523CC  ; the voice-cue scanner reads the message here
SCAN_BACK       equ 0x801523D4
SCAN_LIMIT      equ 1000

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

.open EXE, 0x8000F800
.org CODE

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

; argument bytes of controls 00-1F (tbl/jp.tbl)
arguments:
  .byte 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 2, 2, 1
  .byte 1, 2, 1, 0, 0, 5, 7, 5, 1, 1, 0, 2, 1, 1, 2, 2
.align 4
.close
