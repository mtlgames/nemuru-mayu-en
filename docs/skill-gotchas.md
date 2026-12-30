# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/pipeline.md` (Extract): Nemuru Mayu uses opcode 0x42 for long messages, and the bytes 42 03 00 also end sentences. Check the length, payload and boundary before accepting a match.
- `references/platform-ps1.md`: a PS1 overlay can hold unaligned u32 text addresses and use ADDIU in the delay slot of JAL. A scan of aligned literals or adjacent instruction pairs misses both.
- `references/pipeline.md` (Extract): the battle name index ends in a sentinel and omits two valid records. Sweep the archive by record header too.
- `references/platform-ps1.md` (Text) — Check every glyph against the screen. The 8×12 renderer clips row 12, and FE followed by ASCII draws a heart instead of a bracket.
- `references/emulator-qa.md` (PCSX-Redux) — The driver reserves KEYS. Use MKEYS for inputs relative to a warp. A box from another overlay can be obscured by the dungeon HUD, so isolate it in the viewer and also tour its native screen.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `references/emulator-qa.md`: in PCSX-Redux QA fork `--debugger` `L.on_exec` hooks, writing `PCSX.getRegisters().pc` does not redirect execution (the dynarec continues the compiled block); modify GPRs (`regs.GPR.n.a0`/`v0`) right before an existing branch or switch instruction instead.
- `references/translation.md` (batches): games with parallel routes repeat scenes with only names changed. Translate one line per group and swap the glossary terms by script (1,640 lines here), but only into lines whose own Japanese holds the term: a line where the translator had corrected a misprint ("the curse" -> "Cirico's soul") carried that name into the other routes.
- `references/translation.md` (batches): a source misprint needs its own table (`source_slips.tsv`: id, wrong term, reason), or the glossary check forces the misprint into the English.
- `references/translation.md` (Review): ask the reviewer for a fenced `id<TAB>replacement` block. A script can then apply it, and a gate can list each suggestion that was neither taken nor ruled on.
- `references/graphics.md` (Survey): Phase 1 missed two code-assembled groups (a scrolling crawl, a plaque built from single-glyph sprites). The marker build found both. Transcriptions in a survey made from small stills were wrong in four rows; read them again at zoom before translating.
- `references/graphics.md`: look on the disc for a textless copy of a movie before painting out burned-in text.
- `references/platform-ps1.md`: an 8bpp image can carry its 512-byte palette between the size header and the packed stream; decode from header + 8 + 512 when header + 8 gives noise.
- `references/translation.md` (Story pass): `qa_gate.py` dates a verdict file by its content, so writing the same verdict again after a later edit does not count. Put the hash of the text in the note.
- `references/translation.md` (Story pass): a verdict written from "the suggested lines changed" passes text nobody read: later polish edits had changed 95 lines in 27 chapters. Keep a copy of the exact text sent to the reviewer beside the report, and accept a verdict only while the chapter still equals it (`tools/review.py story`).
- `references/translation.md` (batches): a box in the SKIP set hides its rows from split, lint and story pass alike. Test the composed strings of the whole script for Japanese; two save-slot labels had slipped through as `system`.
- `references/translation.md` (Review): check a reviewer's rewrite against the scene, not only the line. Codex turned an accusation about an absent third person into "You killed my father".
- `references/translation.md` (batches): scenes repeated per route expose misprinted speakers. Where three routes give two lines to one ruler and the fourth names two, the fourth is the slip.
- `references/translation.md` (batches): a speaker table is text too. `batches.py check` reads message bodies only, so "Sunlight Demon Solis" stood over a line about a fiend. Hold every label to the glossary in a test, and drop from a glossary row any alternate that no line uses: the spare "demon" would have passed it.
- `references/platform-ps1.md`: armips labels are case-insensitive and share the namespace with `-equ` symbols: a label `scan:` and `-equ SCAN` give a bare "Parse error".
- `references/platform-ps1.md` (STR): a movie and its textless twin share their first sectors, so finding a file in the image by its first sector lands in the wrong one. Match on a later frame.
- `references/platform-ps1.md` (MIPS hooks): `sw ra` in the delay slot of `jal` saves the new return address, so the routine never returns. Assemble and run hooks in a small interpreter test (`tests/mipsrun.py`).
- `references/emulator-qa.md`: PCSX-Redux ignores a `pc` set inside an exec breakpoint; set it (and `ra`) from `L.on_frame` to call a screen's routine directly. `L.dump_ppu` gives VRAM for finding free texture rows.
- `references/platform-ps1.md` (menu sprites): when a menu cuts text out of VRAM with its own sprites, longer English needs the sprite's x, w, u patched too; a width of 0 draws a 256 px band.
- `references/platform-ps1.md` (repointing): a `lui` in a branch delay slot belongs to the branch target and has a twin on the fall-through path; rewrite every `lui` that reaches the `addiu`.
- `references/pipeline.md` (§Checks): a write check that allows whatever the patcher wrote checks nothing; build the allowlist from the original. A resident font table may still be selectable somewhere (name-entry kanji) after the script stops using it.
- `scripts/jp_left.py`: exits 1 with no runs on a file over 4 MB; scan extracted text regions instead of the archive.
- `references/graphics.md` (movie text): burned-in Japanese can tint a soft rectangle around itself. Redraw every macroblock that differs from the clean movie, not only those under the letters.
- `references/emulator-qa.md`: PCSX-Redux run with `--debugger` pauses on a CPU fault; emu.py then reports a timeout with almost no CPU used. Run the same step on the original disc before blaming the patch.
- `scripts/vqa.py`: image pairs are prepared one at a time before any review starts; give the chunks to several processes (`tools/visual_review.py`).
- `references/emulator-qa.md` (string viewer): three viewer habits looked like bugs in the build to the reviewer: a page end appended after a jump out of line is never reached (missing first letters), trimming zeros cuts the last argument of a number code (text spills into the next string), and empty name registers give "Throwing away . Proceed?". Check the tool before the build.
- `references/platform-ps1.md` (menu sprites): a label drawn to VRAM and shown by a sprite is as wide as the original string, and the sprite is often placed by its centre: a wider one also needs a new x. Compare every such width with the English text in a test.
- `references/emulator-qa.md` (Visual QA): a reviewer reports each one-word last line. Let the wrapper try every break that keeps the line count, then tell the brief that what remains is unavoidable.
- `references/graphics.md`: PIL's `getlength` and `textbbox` ignore the rounded advance of one-bit drawing, so centre a drawn line on its measured ink.
- `SKILL.md` (TSV edits): the Edit tool drops a tab at the end of a line; end an edit inside a column.
