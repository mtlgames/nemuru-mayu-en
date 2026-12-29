"""Generate game-written base memory card (if missing) and edited stress saves in work/saves/.

Usage:
    python -X utf8 tools/debug/make_saves.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVES = ROOT / "work" / "saves"
BASE = SAVES / "base.mcd"
ROM = ROOT / "rom" / "Nemuru Mayu (Japan).cue"


def ensure_base() -> None:
    if BASE.exists():
        return
    SAVES.mkdir(parents=True, exist_ok=True)
    out = ROOT / "work" / "qa" / "make_save_base"
    r = subprocess.run(
        [
            sys.executable, "-X", "utf8", str(ROOT / "tools" / "skill.py"),
            "emu.py", str(ROM), "--out", str(out), "--debugger",
            "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
            "--var", "SCENE='center_data'",
            "--frames", "2800", "--mash", "55", "--mash-key", "circle",
        ],
        cwd=ROOT,
    )
    if r.returncode != 0:
        sys.exit(f"Failed to capture base save via center_data (exit {r.returncode})")
    shutil.copy(out / "memcard1.mcd", BASE)


def main() -> int:
    ensure_base()
    save_py = str(ROOT / "tools" / "debug" / "save.py")
    jobs = [
        [
            sys.executable, "-X", "utf8", save_py, str(BASE),
            "-o", str(SAVES / "stress_max.mcd"),
            "--hp", "999", "--max-hp", "999", "--ip", "9999",
            "--stats", "999,999,999,999", "--spirit", "0",
            "--all-bestiary", "--all-magic",
        ],
        [
            sys.executable, "-X", "utf8", save_py, str(BASE),
            "-o", str(SAVES / "stress_mid.mcd"),
            "--hp", "450", "--max-hp", "500", "--ip", "1234",
            "--stats", "120,130,140,150", "--spirit", "1",
            "--flags", "0x16c,0x16e",
        ],
    ]
    for cmd in jobs:
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
