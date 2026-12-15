"""Show IKA fields or ARM9 text in the game's own dialogue box, in order.

Stable extraction IDs (adv_00_02#0001, arm9#0ff288) are the canonical keys. Legacy retail-offset
IDs (adv_00_02:12e, arm9:101bc8) remain accepted for the phase-2 proof tour.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parents[1]))
from check_rom import ROOT
from recon import arm_candidates, records
from skill import SCRIPTS
from tbl import Table


def fields(rom):
    for i, data in enumerate(rom.files):
        if data.startswith(b"IKA SEQ SYSTEM "):
            name = Path(rom.filenames.filenameOf(i)).stem
            for kind, offset, payload in records(name, data, Counter()):
                yield f"{name}:{offset:x}", (kind, payload)
    for offset, payload in arm_candidates(rom.arm9):
        yield f"arm9:{offset:x}", ("arm9", payload)


def stable_fields(script=None, lang="en"):
    """Stable extracted IDs from script/ JSON, carrying the CP932 payload the viewer draws.

    lang="en" gives the bytes insert_text.py stores in the English build (same wrapping and
    line codes); ARM9 line breaks become the dialogue box's @n. lang="jp" gives the original.
    """
    script = script or ROOT / "script"
    table = Table.load(ROOT / "tbl/jp.tbl")
    if lang == "en":
        import insert_text
        boxes, arm9_boxes = insert_text.load_boxes(), insert_text.load_arm9_boxes()
    paths = sorted((script / "ika").glob("*.json")) if (script / "ika").is_dir() else []
    if (script / "arm9.json").exists():
        paths.append(script / "arm9.json")
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8"))
        for entry in doc.get("entries", []):
            if entry.get("role") == "banner":
                continue
            eid = entry["id"]
            if lang != "en":
                yield eid, (entry["role"], table.encode(entry["jp"]))
            elif eid.startswith("arm9#"):
                box = arm9_boxes[eid]
                if box == "keep":
                    continue
                if not entry.get("en"):
                    yield eid, (box, table.encode(entry["jp"]))
                    continue
                stored, _ = insert_text.format_arm9(entry["en"], box, boxes)
                yield eid, (box, "@n".join(fit_dialogue(stored.split("\n"), " / ")).encode("cp932"))
            else:
                box = "narration" if eid == "sys_map_02b#0001" else entry["role"]
                stored, lines = insert_text.format_ika(entry["en"], box, boxes)
                if box == "choice":  # stored padded to the 24-cell panel; one sentence in the dialogue box
                    stored = "@n".join(fit_dialogue(lines, " "))
                yield eid, (entry["role"], stored.encode("cp932"))


def fit_dialogue(lines, sep):
    """The viewer draws every string in the 30x3 dialogue box, which has no page break. Keep a string's own
    lines when they fit; otherwise (a 32-cell ARM9 line, a 4-line prompt, a padded choice) join them with
    sep and word-wrap at 30, so the sheet shows the wording without the box's own wrap splitting words.
    Real layout of those boxes is checked by insert_text/textfit (phase 7) and the scene and choice tours."""
    import textfit
    if len(lines) <= 3 and all(textfit.cells(line) <= 30 for line in lines):
        return lines
    return textfit.wrap(sep.join(line for line in lines if line), 30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+", help="file:hex tag offset, arm9:hex offset or file for a block")
    parser.add_argument("--rom", type=Path, default=ROOT/"build/hayate_en.nds")
    parser.add_argument("--out", type=Path, default=ROOT/"work/qa/view")
    parser.add_argument("--list", action="store_true", help="print IDs without booting")
    parser.add_argument("--hold", type=int, default=300, help="frames to hold each page (the minimum with --rate)")
    parser.add_argument("--rate", type=int, default=0,
                        help="frames per payload byte: hold = max(--hold, 40 + rate*bytes); 0 = fixed --hold")
    parser.add_argument("--player-name", help="stress: the entered name @p expands to (at most 10 characters)")
    parser.add_argument("--lang", choices=("en", "jp"), default="en",
                        help="payloads for stable IDs: the English build's (default) or the original's")
    args = parser.parse_args()
    legacy = dict(fields(ndspy.rom.NintendoDSRom.fromFile(str(args.rom))))
    stable = dict(stable_fields(lang=args.lang))
    table = {**legacy, **stable}
    pages = []
    for key in args.ids:
        ids = []
        if key in table:
            ids = [key]
        elif "#" in key:
            name, _, seq = key.partition("#")
            if seq:
                candidate = f"{name}#{seq}"
                ids = [candidate] if candidate in stable else []
            else:
                ids = [s for s in stable if s.startswith(name + "#")]
        elif ":" in key:
            name, _, offset = key.lower().partition(":")
            try:
                candidate = f"{name}:{int(offset, 16):x}"
            except ValueError:
                candidate = ""
            ids = [candidate] if candidate in legacy else []
        else:
            name = key.lower()
            ids = [s for s in stable if s.startswith(name + "#")]
            if not ids:
                ids = [s for s in legacy if s.startswith(name + ":")]
        if not ids or any(i not in table for i in ids):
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
    holds = []
    with queue.open("w", encoding="ascii") as f:
        for key in pages:
            raw = table[key][1]
            if len(raw) > 251:
                parser.error(f"{key} exceeds the IKA field size")
            # The box types about one byte every 6 frames; hold until the page is whole.
            hold = args.hold if args.rate <= 0 else max(args.hold, 40 + args.rate*len(raw))
            holds.append(hold)
            print(key, codes[key], raw.hex(), hold, sep="\t", file=f)
    budget = 1100 + sum(h+120 for h in holds)
    extra = []
    if args.player_name:
        raw = args.player_name.encode("cp932")
        if len(args.player_name) > 10 or len(raw) > 20:
            parser.error("the name entry takes at most 10 characters")
        extra = ["--var", "PLAYER_NAME=string.char(" + ",".join(map(str, raw)) + ")"]
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS)/"emu.py"), str(args.rom), *extra,
                    "--out", str(out), "--script", "tools/debug/warp.lua", "--var", "SCENE='viewer'",
                    "--var", f"VIEW=[[{queue.as_posix()}]]", "--var", f"HOLD={args.hold}",
                    "--frames", str(budget), "--timeout", str(max(600, 90+budget//20)), "--smoke"], check=True)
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
