# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `references/emulator-qa.md`: in PCSX-Redux QA fork `--debugger` `L.on_exec` hooks, writing `PCSX.getRegisters().pc` does not redirect execution (the dynarec continues the compiled block); modify GPRs (`regs.GPR.n.a0`/`v0`) right before an existing branch or switch instruction instead.
