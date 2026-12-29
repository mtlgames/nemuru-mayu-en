"""Exercise both disc tools and compare the entire raw track, including XA and padding."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402


@pytest.mark.slow
@pytest.mark.skipif(not build.SOURCE.with_suffix(".bin").is_file(), reason="needs the original disc")
def test_identity():
    build.build(identity=True)
