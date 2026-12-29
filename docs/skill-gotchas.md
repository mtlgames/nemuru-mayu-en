# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/pipeline.md` (Extract): Nemuru Mayu uses opcode 0x42 for long messages, and the bytes 42 03 00 also end sentences. Check the length, payload and boundary before accepting a match.
- `references/platform-ps1.md`: a PS1 overlay can hold unaligned u32 text addresses and use ADDIU in the delay slot of JAL. A scan of aligned literals or adjacent instruction pairs misses both.
- `references/pipeline.md` (Extract): the battle name index ends in a sentinel and omits two valid records. Sweep the archive by record header too.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `references/emulator-qa.md`: in PCSX-Redux QA fork `--debugger` `L.on_exec` hooks, writing `PCSX.getRegisters().pc` does not redirect execution (the dynarec continues the compiled block); modify GPRs (`regs.GPR.n.a0`/`v0`) right before an existing branch or switch instruction instead.
