"""Show IKA fields or ARM9 text in the game's own dialogue box, in order."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess
import sys

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parents[1]))
from check_rom import ROOT
from recon import arm_candidates, records
from skill import SCRIPTS


def fields(rom):
    for i, data in enumerate(rom.files):
        if data.startswith(b"IKA SEQ SYSTEM "):
            name = Path(rom.filenames.filenameOf(i)).stem
            for kind, offset, payload in records(name, data, Counter()):
                yield f"{name}:{offset:x}", (kind, payload)
    for offset, payload in arm_candidates(rom.arm9):
        yield f"arm9:{offset:x}", ("arm9", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+", help="file:hex tag offset, arm9:hex offset or file for a block")
    parser.add_argument("--rom", type=Path, default=ROOT/"build/hayate_en.nds")
    parser.add_argument("--out", type=Path, default=ROOT/"work/qa/view")
    parser.add_argument("--list", action="store_true", help="print IDs without booting")
    parser.add_argument("--hold", type=int, default=300, help="frames to hold each page")
    args = parser.parse_args()
    table = dict(fields(ndspy.rom.NintendoDSRom.fromFile(str(args.rom))))
    pages = []
    for key in args.ids:
        name, sep, offset = key.lower().partition(":")
        ids = ([f"{name}:{int(offset,16):x}"] if sep else
               [s for s in table if s.startswith(name+":")])
        if not ids or ids[0] not in table:
            parser.error(f"unknown field or file {key}")
        pages.extend(ids)
    if args.list:
        for key in pages:
            kind, raw = table[key]
            print(key, kind, raw.decode("cp932", "replace").replace("\n", "{br}"))
        return
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    # Synthetic addresses for textcover. A single VM buffer holds many different files.
    codes = {key: f"{i:X}" for i, key in enumerate(table, 1)}
    with (out/"strings.tsv").open("w", encoding="ascii") as f:
        for key, code in codes.items():
            print(key, code, sep="\t", file=f)
    queue = out/"pages.tsv"
    with queue.open("w", encoding="ascii") as f:
        for key in pages:
            raw = table[key][1]
            if len(raw) > 251:
                parser.error(f"{key} exceeds the IKA field size")
            print(key, codes[key], raw.hex(), sep="\t", file=f)
    budget = 1100 + (args.hold+60)*len(pages)
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS)/"emu.py"), str(args.rom),
                    "--out", str(out), "--script", "tools/debug/warp.lua", "--var", "SCENE='viewer'",
                    "--var", f"VIEW=[[{queue.as_posix()}]]", "--var", f"HOLD={args.hold}",
                    "--frames", str(budget), "--timeout", str(90+budget//20), "--smoke"], check=True)
    shown = []
    for line in (out/"log.txt").read_text(encoding="utf8").splitlines():
        if line.startswith("VIEW "):
            _, key, _, frame, *_ = line.split()
            assert (out/f"f{int(frame):06d}.png").is_file()
            shown.append(key)
    if shown != pages:
        sys.exit(f"viewer stopped after {len(shown)}/{len(pages)} fields")
    print(f"Verified {len(pages)} pages in {out}")


if __name__ == "__main__":
    main()
