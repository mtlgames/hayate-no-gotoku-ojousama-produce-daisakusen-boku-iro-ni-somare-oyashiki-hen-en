"""Phase 7: insert translated script text (IKA, ARM9, DS banner) into the ROM.

Wraps paragraphs through tools/textfit.py against docs/boxes.tsv, enforces per-box and buffer limits,
relocates ARM9 strings to ARENA via marker_build.relocate, repacks IKA scripts via marker_build.repack,
updates all six UTF-16LE banner slots with CRC16, and exports work/insert/text.tsv for boxes.py.
"""
from collections import defaultdict
import json
import re
import struct
import sys
from pathlib import Path

from ndspy import _common

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import marker_build  # noqa: E402
import textfit  # noqa: E402

OUT = ROOT / "work/insert"

# Box table from docs/boxes.tsv: group -> (wrap_mode, line_max, max_lines)
def load_boxes():
    boxes = {}
    for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            group, wrap_mode, width, _shot, lines, *_ = line.split("\t")
            boxes[group] = (wrap_mode, int(width), int(lines))
    return boxes


def load_arm9_boxes():
    return dict(
        line.split("\t")
        for line in (ROOT / "tbl/arm9_boxes.tsv").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    )


def _expand_for_boxes(text):
    """Expand placeholders to their widest ASCII representation and strip zero-width codes for boxes.py."""
    out = []
    for m in textfit.PIECE.finditer(text):
        s = m[0]
        if len(s) > 1 or s == "}":
            n = textfit.placeholder(s)
            if n:
                out.append("W" * n)
        else:
            out.append(s)
    return "".join(out)


def format_ika(en, box, boxes):
    """Format one IKA English entry to its in-ROM string (before CP932 encoding) and display lines."""
    wrap_mode, width, max_lines = boxes[box]
    lines = textfit.layout(en, width, wrap_mode != "none")
    rows = textfit.rendered_lines(lines, width) if wrap_mode != "none" else len(lines)
    if rows > max_lines:
        raise ValueError(f"{box}: {rows} lines > {max_lines}: {en!r}")
    if box == "choice":
        if len(lines) == 2:
            pad = width - textfit.cells(lines[0])
            if pad < 0:
                raise ValueError(f"choice line 1 over {width} cells: {lines[0]!r}")
            stored = lines[0] + (" " * pad) + lines[1]
        elif len(lines) == 1:
            stored = lines[0]
        else:
            raise ValueError(f"choice has {len(lines)} lines: {en!r}")
    else:
        stored = "@n".join(lines)
    return stored, lines


def format_arm9(en, box, boxes):
    """Format one ARM9 English entry to its in-ROM string (before CP932 encoding) and display lines."""
    if box == "contest":
        # ARM9 contest strings are single-line runtime substitution fragments (venues, contestants, types).
        stored = en.replace("{br}", "\n")
        return stored, stored.split("\n")
    wrap_mode, width, max_lines = boxes[box]
    if box == "appeal":
        # Appeals appear both on the 20x2 right list (self-wrapping) and the 1-line left title bar (appeal-title).
        stored = en.replace("{br}", "\n")
        lines = textfit.layout(en, width, True)
        if len(lines) > max_lines:
            raise ValueError(f"appeal: {len(lines)} lines > {max_lines}: {en!r}")
        return stored, lines
    lines = textfit.layout(en, width, wrap_mode != "none")
    if len(lines) > max_lines:
        raise ValueError(f"{box}: {len(lines)} lines > {max_lines}: {en!r}")
    stored = "\n".join(lines)
    if box == "appeal-detail":
        # ARM9 020603BC copies each line into a 40-byte (0x28) buffer.
        for line in lines:
            if len(line.encode("cp932")) > 39:
                raise ValueError(f"appeal-detail line exceeds 39-byte buffer: {line!r}")
    return stored, lines


def _export_rows(rows, boxes, out_path):
    """Write work/insert/text.tsv for boxes.py (including VARIANTS views)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as out:
        print("#id\tgroup\tjp\ten", file=out)
        for key, group, jp, shown_lines, raw_en in rows:
            for idx, label in enumerate((group, *marker_build.VARIANTS.get(group, ())), 1):
                if label == "appeal-title":
                    shown = _expand_for_boxes(raw_en)
                elif label == "contest" and key.startswith("arm9#"):
                    # Runtime substitution fragment (venue/contestant/type), not a full 22x3 box
                    shown = ""
                else:
                    lim = boxes[label][1]
                    exp_lines = []
                    for ln in shown_lines:
                        s = _expand_for_boxes(ln)
                        if boxes[label][0] == "self" and len(s) > lim:
                            # Runtime multi-line placeholder (e.g. &v / %a) wraps across lines in game
                            for i in range(0, len(s), lim):
                                exp_lines.append(s[i:i + lim])
                        else:
                            exp_lines.append(s)
                    shown = "\n".join(exp_lines)
                jp_clean = jp.replace("@n", "\n").replace("{br}", "\n")
                if group == "date":
                    jp_clean = re.sub(r"%0?2d", "99", jp_clean)
                print(
                    key if idx == 1 else f"{key}#{idx}",
                    label,
                    jp_clean.replace("\n", r"\n"),
                    shown.replace("\n", r"\n"),
                    sep="\t",
                    file=out,
                )


def apply(rom, *, export_dir=OUT):
    """Insert all translated script text into `rom` in place. Returns summary counts and slot metadata."""
    boxes = load_boxes()
    arm9_boxes = load_arm9_boxes()

    ptrs = defaultdict(list)
    for p, (v,) in enumerate(struct.iter_unpack("<I", rom.arm9)):
        ptrs[v - 0x02000000].append(4 * p)

    arm9_doc = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))
    patches = {}
    arm9_kept = []
    arm9_unchanged = []
    arm9_slots = {}
    rows = []

    for e in arm9_doc["entries"]:
        eid = e["id"]
        off = e["off"]
        box = arm9_boxes[eid]
        en = e.get("en", "")
        if box == "keep":
            assert not en, f"{eid}: functional keep entry must have empty en"
            arm9_kept.append(eid)
            continue
        if not en:
            arm9_unchanged.append(eid)
            rows.append((eid, box, e["jp"], [e["jp"]], e["jp"]))
            continue
        stored, lines = format_arm9(en, box, boxes)
        raw = stored.encode("cp932")
        assert b"\0" not in raw, f"{eid}: NUL byte in encoded ARM9 string"
        assert ptrs[off], f"{eid}: no ARM9 pointer slot for 0x{off:06X}"
        patches[off] = raw
        arm9_slots[eid] = {"off": off, "slots": list(ptrs[off]), "bytes": len(raw)}
        rows.append((eid, box, e["jp"], lines, en))

    orig_arm9 = bytes(rom.arm9)
    rom.arm9 = marker_build.relocate(rom.arm9, ptrs, patches)

    # Record exact ARM9 write log (for romdiff.py --writes) and live display pointer slots (for jp_left.py --slots)
    arm9_writes = []
    arm9_slot_lines = []
    for eid, meta in arm9_slots.items():
        off = meta["off"]
        for s in meta["slots"]:
            orig_w = orig_arm9[s:s + 4]
            new_w = rom.arm9[s:s + 4]
            arm9_writes.append(f"{s:X} {orig_w.hex()} {new_w.hex()} {eid}")
            target = struct.unpack_from("<I", new_w, 0)[0] - 0x02000000
            arm9_slot_lines.append(f"{s:X} {target:X}")
    for eid in arm9_unchanged:
        # Unchanged retail display strings (already-English music titles and contest digits)
        off = int(eid.split("#")[1], 16)
        for s in ptrs[off]:
            target = struct.unpack_from("<I", rom.arm9, s)[0] - 0x02000000
            arm9_slot_lines.append(f"{s:X} {target:X}")
    # Header/arena pointer updates written by marker_build.relocate
    arm9_writes.append(f"B9C {orig_arm9[0xB9C:0xBA4].hex()} {rom.arm9[0xB9C:0xBA4].hex()} autoload_table_ptrs")
    arm9_writes.append(f"9D20 {orig_arm9[0x9D20:0x9D24].hex()} {rom.arm9[0x9D20:0x9D24].hex()} arena_start")

    ika_files = 0
    ika_fields = 0
    ika_blob = bytearray()
    ika_slots = []
    for path in sorted((ROOT / "script/ika").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        payloads = []
        for e in doc["entries"]:
            eid = e["id"]
            en = e.get("en", "")
            assert en, f"{eid}: empty English in IKA script"
            box = "narration" if eid == "sys_map_02b#0001" else e["role"]
            stored, lines = format_ika(en, box, boxes)
            raw = stored.encode("cp932")
            assert len(raw) <= 250 and b"\0" not in raw, f"{eid}: bad IKA payload ({len(raw)} bytes)"
            lo = len(ika_blob)
            ika_blob.extend(raw)
            ika_slots.append(f"0 {lo:X}")
            ika_blob.append(0)
            payloads.append(raw)
            rows.append((eid, box, e["jp"], lines, en))
        name = f"scra/{path.stem}.bin"
        rom.setFileByName(name, marker_build.repack(path.stem, rom.getFileByName(name), payloads))
        ika_files += 1
        ika_fields += len(payloads)

    banner_entry = json.loads((ROOT / "script/banner.json").read_text(encoding="utf-8"))["entries"][0]
    banner_lines = textfit.layout(banner_entry["en"], boxes["banner"][1], True)
    assert len(banner_lines) <= boxes["banner"][2], f"banner exceeds {boxes['banner'][2]} lines"
    banner_text = "\n".join(banner_lines)
    banner_raw = banner_text.encode("utf-16le")
    assert len(banner_raw) <= 256, f"banner UTF-16LE exceeds 256 bytes ({len(banner_raw)})"
    banner = bytearray(rom.iconBanner)
    banner[0x240:] = banner_raw.ljust(256, b"\0") * 6
    struct.pack_into("<H", banner, 2, _common.crc16(banner[32:0x840]))
    rom.iconBanner = bytes(banner)
    rows.append((banner_entry["id"], "banner", banner_entry["jp"], banner_lines, banner_entry["en"]))

    assert len(rows) + len(arm9_kept) == 32346, f"row count mismatch: {len(rows)} + {len(arm9_kept)}"
    if export_dir is not None:
        export_dir = Path(export_dir)
        _export_rows(rows, boxes, export_dir / "text.tsv")
        export_dir.mkdir(parents=True, exist_ok=True)
        (export_dir / "arm9_writes.txt").write_text("\n".join(arm9_writes) + "\n", encoding="utf-8", newline="\n")
        (export_dir / "arm9_slots.txt").write_text("\n".join(arm9_slot_lines) + "\n", encoding="utf-8", newline="\n")
        (export_dir / "arm9.bin").write_bytes(rom.arm9)
        (export_dir / "ika_blob.bin").write_bytes(bytes(ika_blob))
        (export_dir / "ika_slots.txt").write_text("\n".join(ika_slots) + "\n", encoding="utf-8", newline="\n")
        (export_dir / "slots.json").write_text(
            json.dumps({
                "arm9_patched": len(patches),
                "arm9_kept": arm9_kept,
                "arm9_unchanged": arm9_unchanged,
                "ika_files": ika_files,
                "ika_fields": ika_fields,
                "arm9_slots": arm9_slots,
                "orig_arm9_len": len(orig_arm9),
                "new_arm9_len": len(rom.arm9),
            }, indent=1) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return {
        "arm9_patched": len(patches),
        "arm9_kept": arm9_kept,
        "arm9_unchanged": arm9_unchanged,
        "ika_files": ika_files,
        "ika_fields": ika_fields,
        "banner_slots": 6,
    }
