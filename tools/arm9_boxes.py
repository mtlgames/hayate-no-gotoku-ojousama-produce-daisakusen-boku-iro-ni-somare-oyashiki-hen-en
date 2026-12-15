"""Write tbl/arm9_boxes.tsv: the window group (docs/boxes.tsv) of every script/arm9.json entry.

    python -X utf8 tools/arm9_boxes.py          rewrite the table from the checked dump
    python -X utf8 tools/arm9_boxes.py --check  exit 1 if the table is stale

The groups come from marker_build.arm_group, the mapping the phase 5 marker tour measured. Functional entries the
marker build kept (key-map space, Sebastian name matches, printf-only helpers) get the group "keep": the English build
must leave their retail bytes alone. batches.py reads this table, so a clone without the ROM can still check widths.
"""
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ndspy.rom  # noqa: E402

from marker_build import arm_group  # noqa: E402

ROM = ROOT / "rom" / "Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan).nds"
OUT = ROOT / "tbl" / "arm9_boxes.tsv"
KEEP = (53, 435, 436, 437, 438)  # the same indices marker_build.apply skips


def rows():
    arm9 = ndspy.rom.NintendoDSRom(ROM.read_bytes()).arm9
    ptrs = defaultdict(list)
    for p, (v,) in enumerate(struct.iter_unpack("<I", arm9[:len(arm9) // 4 * 4])):
        ptrs[v - 0x2000000].append(4 * p)
    entries = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))["entries"]
    out = ["#id\tbox"]
    for i, e in enumerate(entries):
        if i in KEEP or re.fullmatch("(%[ds])+", e["jp"]):
            out.append(f"{e['id']}\tkeep")
        else:
            out.append(f"{e['id']}\t{arm_group(i, ptrs[e['off']][0])}")
    return "\n".join(out) + "\n"


def main():
    text = rows()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            sys.exit(f"{OUT.relative_to(ROOT)} is stale: run tools/arm9_boxes.py")
        print("arm9 boxes current")
        return
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")


if __name__ == "__main__":
    main()
