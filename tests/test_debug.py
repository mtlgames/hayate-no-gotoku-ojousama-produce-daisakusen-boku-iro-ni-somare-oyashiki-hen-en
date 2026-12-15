"""Fast scene catalogue checks. Run tools/check_debug.py for the emulator proofs."""
from pathlib import Path
import re
import struct
import sys

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT/"tools/debug/scenes.tsv"
sys.path.append(str(ROOT/"tools"))

from recon import rom_path


def rows():
    for line in SCENES.read_text(encoding="utf8").splitlines():
        data, _, route = line.partition("#")
        if data.strip():
            name, proof, duration = data.strip().split("\t")
            yield name, proof, int(duration), route.strip()


def test_routes():
    names = set()
    for name, proof, duration, route in rows():
        assert name not in names and name.isidentifier()
        names.add(name)
        assert re.fullmatch(r"02[0-9A-F]{6}=[0-9A-F]{2}", proof), name
        taps = set()
        for arg in route.split()[1:]:
            if arg.startswith(("stage=", "move=")):
                continue
            tick, x, y = map(int, re.fullmatch(r"(\d+):t(\d+),(\d+)", arg).groups())
            assert tick not in taps and tick+10 < duration, name
            assert x < 256 and y < 192, name
            taps.add(tick)
    assert {"credits", "ending", "adv_op_00", "sys_tut_06"} <= names


def test_retail_script_ids():
    dump = rom_path()
    if not dump.is_file():
        pytest.skip("no dump in rom/")
    rom = ndspy.rom.NintendoDSRom.fromFile(str(dump))
    arm = rom.arm9
    expected = {}
    for i in range(283):
        offset = struct.unpack_from("<I", arm, 0x11b5dc+4*i)[0]-0x02000000
        name = arm[offset:arm.index(0, offset)].decode("ascii").lower()
        if rom.filenames.idOf(f"scra/{name}.bin") is not None:
            expected[name] = f"02213D80={i & 255:02X}"
    assert len(expected) == 174
    assert {name: proof for name, proof, _, route in rows() if not route} == expected
