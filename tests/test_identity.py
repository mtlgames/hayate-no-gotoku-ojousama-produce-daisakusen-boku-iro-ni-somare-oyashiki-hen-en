"""Identity: ndspy unpack + tools/ndsrom.save() with no edits gives the dump byte for byte."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import ndspy.rom  # noqa: E402

import build  # noqa: E402
import ndsrom  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


def test_ndsrom_identity():
    orig = build.ROM.read_bytes()
    assert ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig) == orig
