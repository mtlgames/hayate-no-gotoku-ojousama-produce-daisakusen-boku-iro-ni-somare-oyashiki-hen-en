"""Verify the phase 1 retail map, survey coverage and cold-boot observations."""
import fnmatch
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from check_rom import ROOT
from recon import inventory, retail, rom_path, word
from skill import SCRIPTS
from tbl import Table


def survey(rom):
    names = {rom.filenames.filenameOf(i) for i in range(len(rom.files))}
    assert len(names) == 2687
    notes = ROOT/"docs/re"
    for name in ("layout", "text", "font", "graphics", "research"):
        assert (notes/(name+".md")).stat().st_size > 500
    rows = (notes/"graphics.md").read_text(encoding="utf8").splitlines()
    patterns = [pat for row in rows if row.startswith("| `")
                for pat in re.findall(r"`([^`]+)`", row.split("|")[1])]
    sheets = {n[:-5] for n in names if n.endswith(".NCGR")}
    twins = {n[:-5] for n in names if n.endswith(".NCBR")}
    models = {n[:-6] for n in names if n.endswith(".nsbmd")}
    assert len(sheets) == 584 and len(twins) == 18 and twins <= sheets
    assert len(models) == 251
    expected = sheets | {f"1Body/b_039_{i:02d}" for i in range(11)}
    expected.update(f"Model/eff_obj_{i:03d}" for i in (15, 20, 22, 34, 39))
    covered = set()
    for pat in patterns:
        matches = {n for n in sheets | models if fnmatch.fnmatchcase(n, pat)}
        assert matches, "stale survey pattern " + pat
        covered.update(matches)
    assert not expected-covered, sorted(expected-covered)
    print("Survey covers 584 tiled banks, 18 linear twins and identified 3D lettering.")


def verify():
    raw, rom = retail()
    assert raw[:18] == b"HAYATE2YASIKYHBJA4"
    assert word(raw, 0x80) == 0x3c35500 == max(word(raw, i) for i in range(0x165804, 0x16abf8, 8))
    assert raw[0x3c35500:] == b"\xff"*0x3cab00
    assert not rom.arm9OverlayTable and not rom.arm7OverlayTable
    assert word(rom.arm9, 0xb9c+20) == 0
    assert word(rom.arm9, 0x101b2c) == 0x02101bc8
    assert rom.arm9[0x101bc8:0x101be3].decode("cp932") == "ゲームを最初から\n始めます。"
    font = rom.getFileByName("Font/LC_V.NFTR")
    assert font[:4] == b"RTFN" and font[52:56] == b"\x09\x09\x0b\x00"
    assert int.from_bytes(font[0x18c2a:0x18c2c], "little") == 0x1d3
    counts, refs, controls, chars = inventory(rom)
    assert counts == Counter(files=197, dialogue=15070, speaker=14805, choice=322,
                             contest=294, arm=1841), counts
    assert refs == {10: 5280, 12: 5360, 13: 7783, 20: 441, 22: 13, 152: 357}, refs
    assert controls["@n"] == 14840 and set(controls) == {"@"+c for c in "npjltN123456"}
    table = Table.load(ROOT/"tbl/jp.tbl")
    for char in chars:
        code = char.encode("cp932")
        display = "{br}" if char == "\n" else char
        assert table.decode(code, length=len(code)) == (display, len(code)), repr(char)
        assert table.encode(display) == code, repr(char)
    print("Retail layout, script labels, pointers, text fields and table verified.", counts)
    survey(rom)


def trace():
    out = ROOT/"work/qa/check-recon"
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS)/"emu.py"), str(rom_path()),
                    "--route", "tools/routes/intro.txt", "--out", str(out),
                    "--frames", "3174", "--shots", "900,1506,2016,2314,3174",
                    "--script", "tools/lua/recon.lua"], cwd=ROOT, check=True)
    log = (out/"log.txt").read_text(encoding="utf8")
    for event in ("menu pc=02035B40", "glyph pc=02034C44", "font_reset_ptr pc=0204D8A8",
                  "greeting pc=0204E2E8"):
        assert event in log, event
    print("Retail cold trace reached the intro via the menu, glyph and pointer readers.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable Python assertions for the recon check.")
    verify()
    trace()
