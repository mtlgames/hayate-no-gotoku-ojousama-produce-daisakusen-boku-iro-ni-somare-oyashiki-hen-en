"""Build hayate_en.nds from the checked dump, or verify a separate no-edit rebuild."""
import argparse
import filecmp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import ndspy.rom  # noqa: E402

import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan).nds"
OUT = ROOT / "build" / "hayate_en.nds"
IDENTITY_OUT = OUT.with_name("identity.nds")


def build(orig: bytes, *, identity: bool = False, marker: bool = False) -> bytes:
    rom = ndspy.rom.NintendoDSRom(orig)
    if marker and not identity:
        import marker_build
        marker_build.apply(rom)
    if not marker and not identity:
        import insert_text  # translated IKA, ARM9 and banner text
        info = insert_text.apply(rom)
        print(f"inserted text: {info['ika_fields']} IKA ({info['ika_files']} files), "
              f"{info['arm9_patched']} ARM9 ({len(info['arm9_kept'])} kept, {len(info['arm9_unchanged'])} retail), "
              f"{info['banner_slots']} banner slots")
        import gfx  # redrawn graphics text from gfx/out/*/ (English build only), after the other edits
        gfx.apply(rom)
        import gfx_textures  # redrawn 3D textures from gfx/out/textures/tex/
        gfx_textures.apply(rom)
    return ndsrom.save(rom, orig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true",
                        help="rebuild without edits and compare build/identity.nds byte for byte with the dump")
    parser.add_argument("--marker", action="store_true", help="build the width-test ROM in build/marker.nds")
    args = parser.parse_args()
    if args.identity and args.marker:
        parser.error("choose either --identity or --marker")
    check_rom.check()
    path = IDENTITY_OUT if args.identity else OUT
    if args.marker:
        path = OUT.with_name("marker.nds")
    out = build(ROM.read_bytes(), identity=args.identity, marker=args.marker)
    if len(out) != ROM.stat().st_size:
        sys.exit("image exceeds cartridge capacity")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(out)
    print(f"wrote {path.relative_to(ROOT)} ({len(out)} bytes)")
    if args.identity:
        if not filecmp.cmp(ROM, path, shallow=False):
            sys.exit("identity rebuild differs from the checked dump")
        print("identity rebuild matches the checked dump byte for byte")


if __name__ == "__main__":
    main()
