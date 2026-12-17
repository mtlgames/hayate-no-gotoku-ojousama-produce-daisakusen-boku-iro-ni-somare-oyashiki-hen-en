"""Phase 7: insert translated script text (IKA, ARM9, DS banner) into the ROM.

Wraps paragraphs through tools/textfit.py against docs/boxes.tsv, enforces per-box and buffer limits,
relocates ARM9 strings to ARENA via marker_build.relocate, patches the ARM9 appeal-list renderer
(0x0208DD64) to wrap at word boundaries while preserving the single-line left title, repacks IKA
scripts via marker_build.repack, updates all six UTF-16LE banner slots with CRC16, records intended
writes before applying them, and exports work/insert/text.tsv for boxes.py.
"""
from collections import defaultdict
import itertools
import json
import math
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
import vwf  # noqa: E402

OUT = ROOT / "work/insert"
_WIDE_TOKENS = {k for k, v in textfit.EXPAND.items() if v > 22}

# ARM9 0x0208DD2C draws right-hand 20x2 appeal list rows (called from 0x0208C000, 0x0208C080, 0x0208D90C).
# Retail code at 0x0208DD64..0x0208DE64 copies [r6] into stack buffer [sp+#0x10] (128 B, zeroed) and
# inserts '\n' blindly at byte 20. Replace it in place with balanced 2-line word wrapping (matching
# textfit.appeal_list_lines), leaving the single-line appeal string intact for titles and contest &v/&w.
APPEAL_WRAP_OFF = 0x08DD64
APPEAL_WRAP_LEN = 0x100


def build_appeal_wrap_patch() -> bytes:
    """Assemble the 256-byte ARMv5TE word-wrap routine for ARM9 0x0208DD64..0x0208DE64."""
    def b_imm(pc, target, cond=0xE):
        off = ((target - (pc + 8)) >> 2) & 0xFFFFFF
        return (cond << 28) | (0xA << 24) | off

    base = 0x02000000 + APPEAL_WRAP_OFF
    done = base + APPEAL_WRAP_LEN
    words = [
        0xE5960000,                          # 00: ldr   r0, [r6]          ; src = record->name
        0xE28D4010,                          # 01: add   r4, sp, #0x10     ; dst = sp + 0x10
        0xE3A01000,                          # 02: mov   r1, #0            ; len = 0
        # copy_loop (03):
        0xE7D02001,                          # 03: ldrb  r2, [r0, r1]
        0xE7C42001,                          # 04: strb  r2, [r4, r1]
        0xE3520000,                          # 05: cmp   r2, #0
        b_imm(base + 6 * 4, base + 10 * 4, 0x0),   # 06: beq copy_done
        0xE2811001,                          # 07: add   r1, r1, #1
        0xE3510078,                          # 08: cmp   r1, #120
        b_imm(base + 9 * 4, base + 3 * 4, 0xB),    # 09: blt copy_loop
        # copy_done (10):
        0xE3510014,                          # 10: cmp   r1, #20
        b_imm(base + 11 * 4, done, 0xD),           # 11: ble done
        0xE3E03000,                          # 12: mvn   r3, #0            ; best = -1
        0xE3A05015,                          # 13: mov   r5, #21           ; best_score = 21
        0xE3E07000,                          # 14: mvn   r7, #0            ; fallback = -1
        0xE2419001,                          # 15: sub   r9, r1, #1        ; limit = len - 1
        0xE3A02001,                          # 16: mov   r2, #1            ; i = 1
        # search_loop (17):
        0xE7D40002,                          # 17: ldrb  r0, [r4, r2]
        0xE3500020,                          # 18: cmp   r0, #0x20         ; ' '
        b_imm(base + 19 * 4, base + 28 * 4, 0x1),  # 19: bne next_i
        0xE1A07002,                          # 20: mov   r7, r2            ; fallback = i
        0xE0418002,                          # 21: sub   r8, r1, r2        ; len - i
        0xE2488001,                          # 22: sub   r8, r8, #1        ; L2 = len - 1 - i
        0xE1580002,                          # 23: cmp   r8, r2
        0xB1A08002,                          # 24: movlt r8, r2            ; score = max(i, L2)
        0xE1580005,                          # 25: cmp   r8, r5
        0xD1A05008,                          # 26: movle r5, r8            ; best_score = score
        0xD1A03002,                          # 27: movle r3, r2            ; best = i (ties pick longer L1)
        # next_i (28):
        0xE2822001,                          # 28: add   r2, r2, #1
        0xE3520014,                          # 29: cmp   r2, #20
        b_imm(base + 30 * 4, base + 33 * 4, 0xC),  # 30: bgt search_done
        0xE1520009,                          # 31: cmp   r2, r9
        b_imm(base + 32 * 4, base + 17 * 4, 0xB),  # 32: blt search_loop
        # search_done (33):
        0xE3530000,                          # 33: cmp   r3, #0
        0xB1A03007,                          # 34: movlt r3, r7
        0xE3530000,                          # 35: cmp   r3, #0
        b_imm(base + 36 * 4, base + 40 * 4, 0xB),  # 36: blt hard_break
        0xE3A0000A,                          # 37: mov   r0, #0x0a         ; '\n'
        0xE7C40003,                          # 38: strb  r0, [r4, r3]      ; dst[best] = '\n'
        b_imm(base + 39 * 4, done, 0xE),           # 39: b done
        # hard_break (40): fallback when no space exists in 1..20 (shift dst[20..len] right by 1)
        0xE1A02001,                          # 40: mov   r2, r1
        # shift_loop (41):
        0xE7D40002,                          # 41: ldrb  r0, [r4, r2]
        0xE2823001,                          # 42: add   r3, r2, #1
        0xE7C40003,                          # 43: strb  r0, [r4, r3]
        0xE2422001,                          # 44: sub   r2, r2, #1
        0xE3520014,                          # 45: cmp   r2, #20
        b_imm(base + 46 * 4, base + 41 * 4, 0xA),  # 46: bge shift_loop
        0xE3A0000A,                          # 47: mov   r0, #0x0a
        0xE5C40014,                          # 48: strb  r0, [r4, #20]
        b_imm(base + 49 * 4, done, 0xE),           # 49: b done
    ]
    while len(words) * 4 < APPEAL_WRAP_LEN:
        words.append(0xE1A00000)  # nop
    blob = b"".join(struct.pack("<I", w) for w in words)
    assert len(blob) == APPEAL_WRAP_LEN
    return blob


APPEAL_WRAP_PATCH = build_appeal_wrap_patch()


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


def _align_codes(lines, width):
    """Contest commentary: join lines with @n so every two-byte code starts at an even byte offset, or None.

    The announcer box (cont_mesage) steps through its string two bytes at a time, as if every character were
    full-width: an @n or &N/@N/%x code that starts at an odd offset is drawn as text ("in!@nThe"). A space goes
    before such a code (at a line end it is invisible); a line the pad pushes past the box returns None.
    """
    parts, nbytes = [], 0
    for i, ln in enumerate(lines):
        seg = ""
        for m in textfit.PIECE.finditer(ln):
            s = m[0]
            if textfit.TOKEN.fullmatch(s) and (nbytes + len(seg.encode("cp932"))) % 2:
                seg += " "
            seg += s
        if i < len(lines) - 1 and (nbytes + len(seg.encode("cp932"))) % 2:
            seg += " "
        if textfit.cells(seg, "contest") > width and not any(tok in seg for tok in _WIDE_TOKENS):
            return None
        parts.append(seg)
        nbytes += len(seg.encode("cp932")) + 2
    return "@n".join(parts)


def _visible_pads(stored):
    """Lines of an aligned contest string where an alignment space shows: an indent or a double space."""
    return sum(ln.startswith(" ") + ln.rstrip().count("  ") for ln in stored.split("@n"))


def _contest_layout(en, width, max_lines):
    """The greedy layout if it aligns without a visible pad; else the break choice (hard breaks kept) with the
    fewest visible pads, then the fewest and most even lines."""
    greedy = textfit.layout(en, width, True, "contest")
    stored = _align_codes(greedy, width)
    if stored is not None and textfit.rendered_lines(greedy, width, "contest") <= max_lines and not _visible_pads(stored):
        return stored
    paragraphs = [p.split(" ") for p in textfit.hard_lines(en)]
    gaps = [(i, j) for i, words in enumerate(paragraphs) for j in range(1, len(words))]
    free = max_lines - len(paragraphs)
    best = None
    for k in range(free + 1):
        for cut in itertools.combinations(gaps, k):
            lines = []
            for i, words in enumerate(paragraphs):
                edges = [0] + [j for p, j in cut if p == i] + [len(words)]
                lines += [" ".join(words[a:b]) for a, b in zip(edges, edges[1:])]
            stored = _align_codes(lines, width)
            if stored is None or textfit.rendered_lines(lines, width, "contest") > max_lines:
                continue
            score = (_visible_pads(stored), len(lines),
                     sum((width - textfit.cells(ln, "contest")) ** 2 for ln in lines))
            if best is None or score < best[0]:
                best = (score, stored)
    return best and best[1]


def format_ika(en, box, boxes):
    """Format one IKA English entry to its in-ROM string (before CP932 encoding) and display lines."""
    wrap_mode, width, max_lines = boxes[box]
    if box == "contest":
        stored = _contest_layout(en, width, max_lines)
        if stored is None:
            raise ValueError(f"contest: no line breaks put every two-byte code at an even offset: {en!r}")
        return stored, stored.split("@n")
    lines = textfit.layout(en, width, wrap_mode != "none", box)
    for ln in lines:
        if textfit.cells(ln, box) > width + textfit.EPS and not (wrap_mode == "self" and any(tok in ln for tok in _WIDE_TOKENS)):
            raise ValueError(f"{box}: line exceeds {width} cells: {ln!r}")
    rows = textfit.rendered_lines(lines, width, box) if wrap_mode != "none" else len(lines)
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
        # Stored as a single line for the 30x1 left title bar (appeal-title) and contest &v/&w;
        # the patched ARM9 renderer at 0x0208DD64 wraps it onto the 20x2 right list at word boundaries.
        if "{br}" in en or "\n" in en:
            raise ValueError(f"appeal cannot contain line breaks: {en!r}")
        title_width = boxes["appeal-title"][1]
        if textfit.cells(en, "appeal-title") > title_width:
            raise ValueError(f"appeal exceeds {title_width}-cell appeal-title limit: {en!r}")
        lines = textfit.appeal_list_lines(en, width)
        if len(lines) > max_lines:
            raise ValueError(f"appeal: {len(lines)} lines > {max_lines}: {en!r}")
        for ln in lines:
            if textfit.cells(ln, "appeal") > width:
                raise ValueError(f"appeal list line exceeds {width} cells (word split): {ln!r}")
        if textfit.cells(en) > width and not (len(lines) == 2 and lines[0] + " " + lines[1] == en):
            raise ValueError(f"appeal list splits inside a word: {en!r}")
        return en, lines
    lines = textfit.layout(en, width, wrap_mode != "none", box)
    if len(lines) > max_lines:
        raise ValueError(f"{box}: {len(lines)} lines > {max_lines}: {en!r}")
    for ln in lines:
        if textfit.cells(ln, box) > width:
            raise ValueError(f"{box}: line exceeds {width} cells: {ln!r}")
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
                        if textfit.mode(label) == "px":  # proportional: boxes.py counts cells, so give it px / 5 of them
                            s = "W" * math.ceil(textfit.cells(ln, label) - textfit.EPS)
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


def plan_text(orig_rom):
    """Plan every ARM9, IKA and banner edit against `orig_rom` BEFORE mutating anything.

    Returns exact intended ARM9 write records, expected ARM9 tail/bytes, expected scra/*.bin bytes,
    expected per-entry CP932 payloads, expected banner bytes, and box-export rows.
    """
    boxes = load_boxes()
    arm9_boxes = load_arm9_boxes()
    orig_arm9 = bytes(orig_rom.arm9)

    ptrs = defaultdict(list)
    for p, (v,) in enumerate(struct.iter_unpack("<I", orig_arm9)):
        ptrs[v - 0x02000000].append(4 * p)

    arm9_doc = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))
    patches = {}
    arm9_kept = []
    arm9_unchanged = []
    arm9_slots = {}
    arm9_payloads = {}
    arm9_pointer_slots = {}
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
        assert ptrs[off], f"{eid}: no ARM9 pointer slot for 0x{off:06X}"
        arm9_pointer_slots[eid] = list(ptrs[off])
        if not en:
            arm9_unchanged.append(eid)
            end = orig_arm9.index(b"\0", off)
            arm9_payloads[eid] = orig_arm9[off:end]
            rows.append((eid, box, e["jp"], [e["jp"]], e["jp"]))
            continue
        stored, lines = format_arm9(en, box, boxes)
        raw = stored.encode("cp932")
        assert b"\0" not in raw, f"{eid}: NUL byte in encoded ARM9 string"
        patches[off] = raw
        arm9_payloads[eid] = raw
        arm9_slots[eid] = {"off": off, "slots": list(ptrs[off]), "bytes": len(raw)}
        rows.append((eid, box, e["jp"], lines, en))

    # Plan ARM9 relocation writes and code patch strictly from orig_arm9 BEFORE mutating anything.
    start, end = struct.unpack_from("<II", orig_arm9, 0xB9C)
    assert (start, end) == (0x0212FAA0, 0x0212FAB8)
    assert struct.unpack_from("<I", orig_arm9, 0x9D20)[0] == marker_build.ARENA

    off_to_eid = {meta["off"]: eid for eid, meta in arm9_slots.items()}
    block = bytearray()
    planned_writes = []
    for off, raw in patches.items():
        dest = marker_build.ARENA + len(block)
        label = off_to_eid[off].replace("#", "_")
        orig_w = struct.pack("<I", 0x02000000 + off)
        new_w = struct.pack("<I", dest)
        for s in ptrs[off]:
            assert orig_arm9[s:s + 4] == orig_w, f"{label}: unexpected word at 0x{s:X}"
            planned_writes.append((s, orig_w, new_w, label))
        block.extend(raw + b"\0")
        block.extend(bytes(-len(block) % 4))
    vwf_base = marker_build.ARENA + len(block)
    block.extend(vwf.region(vwf_base))  # VWF hook code and pen word, 0x100 bytes
    block.extend(bytes(-len(block) % 32))
    for site, want, new, label in vwf.head_patches(vwf_base):
        assert orig_arm9[site:site + len(want)] == want, f"{label}: unexpected bytes at 0x{site:X}"
        planned_writes.append((site, want, new, label))

    planned_writes.append((
        APPEAL_WRAP_OFF,
        orig_arm9[APPEAL_WRAP_OFF:APPEAL_WRAP_OFF + APPEAL_WRAP_LEN],
        APPEAL_WRAP_PATCH,
        "appeal_list_wordwrap",
    ))
    planned_writes.append((
        0xB9C,
        orig_arm9[0xB9C:0xBA4],
        struct.pack("<II", start + len(block), end + len(block) + 12),
        "autoload_table_ptrs",
    ))
    planned_writes.append((
        0x9D20,
        orig_arm9[0x9D20:0x9D24],
        struct.pack("<I", marker_build.ARENA + len(block)),
        "arena_start",
    ))

    arm9_tail = bytes(block) + orig_arm9[-24:] + struct.pack("<III", marker_build.ARENA, len(block), 0)
    expected_code = bytearray(orig_arm9[:-24])
    for off, orig_b, new_b, _ in planned_writes:
        assert expected_code[off:off + len(orig_b)] == orig_b
        expected_code[off:off + len(new_b)] = new_b
    expected_arm9 = bytes(expected_code) + arm9_tail

    expected_fonts = {}
    for i in vwf.FONTS:
        font = bytearray(orig_rom.files[i])
        for off, data, _label in vwf.font_writes(bytes(font)):
            font[off:off + len(data)] = data
        expected_fonts[i] = bytes(font)

    expected_scra = {}
    ika_payloads = {}
    ika_fields = 0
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
            payloads.append(raw)
            rows.append((eid, box, e["jp"], lines, en))
        name = f"scra/{path.stem}.bin"
        expected_scra[name] = bytes(marker_build.repack(path.stem, orig_rom.getFileByName(name), payloads))
        ika_payloads[path.stem] = payloads
        ika_fields += len(payloads)

    banner_entry = json.loads((ROOT / "script/banner.json").read_text(encoding="utf-8"))["entries"][0]
    banner_lines = textfit.layout(banner_entry["en"], boxes["banner"][1], True)
    assert len(banner_lines) <= boxes["banner"][2], f"banner exceeds {boxes['banner'][2]} lines"
    for ln in banner_lines:
        assert textfit.cells(ln) <= boxes["banner"][1], f"banner line exceeds {boxes['banner'][1]} cells: {ln!r}"
    banner_text = "\n".join(banner_lines)
    banner_raw = banner_text.encode("utf-16le")
    assert len(banner_raw) <= 256, f"banner UTF-16LE exceeds 256 bytes ({len(banner_raw)})"
    banner = bytearray(orig_rom.iconBanner)
    banner[0x240:] = banner_raw.ljust(256, b"\0") * 6
    struct.pack_into("<H", banner, 2, _common.crc16(banner[32:0x840]))
    expected_banner = bytes(banner)
    rows.append((banner_entry["id"], "banner", banner_entry["jp"], banner_lines, banner_entry["en"]))

    assert len(rows) + len(arm9_kept) == 32346, f"row count mismatch: {len(rows)} + {len(arm9_kept)}"
    return {
        "boxes": boxes,
        "ptrs": ptrs,
        "patches": patches,
        "arm9_kept": arm9_kept,
        "arm9_unchanged": arm9_unchanged,
        "arm9_slots": arm9_slots,
        "arm9_pointer_slots": arm9_pointer_slots,
        "arm9_payloads": arm9_payloads,
        "planned_writes": planned_writes,
        "vwf_base": vwf_base,
        "expected_fonts": expected_fonts,
        "arm9_tail": arm9_tail,
        "expected_arm9": expected_arm9,
        "orig_arm9_len": len(orig_arm9),
        "expected_scra": expected_scra,
        "ika_payloads": ika_payloads,
        "ika_fields": ika_fields,
        "expected_banner": expected_banner,
        "expected_banner_text": banner_text,
        "rows": rows,
    }


def apply(rom, *, export_dir=OUT):
    """Insert all translated script text into `rom` in place. Returns summary counts and slot metadata."""
    plan = plan_text(rom)

    # Apply ARM9 relocation + appeal-list word-wrap code patch and confirm byte equality with the pre-recorded plan.
    arm9 = bytearray(marker_build.relocate(rom.arm9, plan["ptrs"], plan["patches"], tail=vwf.region))
    arm9[APPEAL_WRAP_OFF:APPEAL_WRAP_OFF + APPEAL_WRAP_LEN] = APPEAL_WRAP_PATCH
    for site, _want, new, _label in vwf.head_patches(plan["vwf_base"]):
        arm9[site:site + len(new)] = new
    rom.arm9 = bytes(arm9)
    assert rom.arm9 == plan["expected_arm9"], "mutated ARM9 diverged from pre-recorded write plan"

    for name, data in plan["expected_scra"].items():
        rom.setFileByName(name, data)
    for i, data in plan["expected_fonts"].items():
        rom.files[i] = data
    rom.iconBanner = plan["expected_banner"]

    if export_dir is not None:
        export_dir = Path(export_dir)
        _export_rows(plan["rows"], plan["boxes"], export_dir / "text.tsv")
        export_dir.mkdir(parents=True, exist_ok=True)
        write_lines = [f"{off:X} {orig_b.hex()} {new_b.hex()} {label}"
                       for off, orig_b, new_b, label in plan["planned_writes"]]
        (export_dir / "arm9_writes.txt").write_text("\n".join(write_lines) + "\n", encoding="utf-8", newline="\n")
        (export_dir / "slots.json").write_text(
            json.dumps({
                "arm9_patched": len(plan["patches"]),
                "arm9_kept": plan["arm9_kept"],
                "arm9_unchanged": plan["arm9_unchanged"],
                "ika_files": len(plan["expected_scra"]),
                "ika_fields": plan["ika_fields"],
                "arm9_slots": plan["arm9_slots"],
                "orig_arm9_len": plan["orig_arm9_len"],
                "new_arm9_len": len(rom.arm9),
            }, indent=1) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return {
        "arm9_patched": len(plan["patches"]),
        "arm9_kept": plan["arm9_kept"],
        "arm9_unchanged": plan["arm9_unchanged"],
        "ika_files": len(plan["expected_scra"]),
        "ika_fields": plan["ika_fields"],
        "banner_slots": 6,
    }
