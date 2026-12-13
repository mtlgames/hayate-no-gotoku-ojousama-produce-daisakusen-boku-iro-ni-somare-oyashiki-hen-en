"""build.py: build build/hayate_en.nds from the clean dump in rom/ (checked against rom.sha1 first).

Steps grow phase by phase: unpack NitroFS with ndspy, apply text/graphics/code edits, repack byte-exact with
tools/ndsrom.save(). With no edits the output equals the dump (the identity test in tests/).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import ndspy.rom  # noqa: E402

import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan).nds"
OUT = ROOT / "build" / "hayate_en.nds"


def build(orig: bytes) -> bytes:
    rom = ndspy.rom.NintendoDSRom(orig)
    # edits go here (later phases)
    return ndsrom.save(rom, orig)


def main():
    check_rom.check()
    orig = ROM.read_bytes()
    out = build(orig)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(out)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} bytes)")


if __name__ == "__main__":
    main()
