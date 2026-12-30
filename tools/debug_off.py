"""Verify that no debug tool or developer debug flag is compiled into build/nemuru_en.bin.

    python -X utf8 tools/debug_off.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import tour  # noqa: E402
import verify  # noqa: E402

DBG_FLAG = 0x8007BDC8 - verify.EXE_BASE
WARP_STAGE = 0x8007BDCA - verify.EXE_BASE


def main() -> int:
    built = ROOT / "build/nemuru_en.cue"
    if not built.with_suffix(".bin").exists():
        print("FAIL: build/nemuru_en.bin is missing", file=sys.stderr)
        return 1
    exe = tour.disc_file(built, "SLPS_025.97")
    if exe[DBG_FLAG] != 0:
        print(f"FAIL: developer debug flag at 0x8007BDC8 is {exe[DBG_FLAG]:#x}, expected 0", file=sys.stderr)
        return 1
    if exe[WARP_STAGE] != 0:
        print(f"FAIL: warp stage marker at 0x8007BDCA is {exe[WARP_STAGE]:#x}, expected 0", file=sys.stderr)
        return 1
    hook = (ROOT / "asm/hook.asm").read_text(encoding="utf-8")
    for token in ("8007BDC8", "8007BDCA", "warp.lua", "mapdebug"):
        if token in hook:
            print(f"FAIL: asm/hook.asm references debug symbol {token!r}", file=sys.stderr)
            return 1
    print("debug_off: ok (SLPS_025.97 debug flag 0, warp stage 0, no debug code in asm/hook.asm)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
