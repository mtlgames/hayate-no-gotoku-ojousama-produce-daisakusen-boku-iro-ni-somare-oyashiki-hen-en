"""Regression tests for the marker ROM's two relocation paths."""
from collections import Counter
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

from marker_build import ARENA, relocate, repack  # noqa: E402
from recon import records, retail, rom_path, word  # noqa: E402

pytestmark = pytest.mark.skipif(not rom_path().is_file(), reason="no dump in rom/")


def test_move_script_labels():
    _, rom = retail()
    for name in ("adv_00_22", "cont_mesage", "sys_uranai"):
        old = rom.getFileByName("scra/"+name+".bin")
        before, after = [], []
        fields = list(records(name, old, Counter(), before))
        payloads = [b"[TEST] This field is longer than its original." for _ in fields]
        new = repack(name, old, payloads)
        assert [raw for _, _, raw in records(name, new, Counter(), after)] == payloads
        assert before
        # The contest directory precedes the strings, so only its targets move.
        assert (before == after) == (name == "cont_mesage")

        def label(script, pos):
            start = word(script, pos)
            return script[start:start+2+script[start+1]]

        assert [label(old, p) for p in before] == [label(new, p) for p in after]
        with pytest.raises(AssertionError):
            repack(name, old, [b"x"*252, *payloads[1:]])


def test_startup_copy():
    _, rom = retail()
    old = rom.arm9
    off = word(old, 0x101b2c) - 0x02000000
    new = relocate(old, {off: [0x101b2c]}, {off: b"[TEST] Start"})
    table = word(new, 0xb9c) - 0x02000000
    assert new[table:table+24] == old[-24:]
    assert struct.unpack_from("<III", new, table+24) == (ARENA, 32, 0)
    assert word(new, 0xba0) == 0x02000000 + len(new)
    assert new[table-32:table].rstrip(b"\0") == b"[TEST] Start"
    assert word(new, 0x101b2c) == ARENA
    assert word(new, 0x9d20) == ARENA+32
    assert new[0xba4:0xbb4] == old[0xba4:0xbb4]
