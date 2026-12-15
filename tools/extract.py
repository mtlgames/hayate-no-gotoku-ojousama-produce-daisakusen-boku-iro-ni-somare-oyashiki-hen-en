"""Extract the retail ROM's text into script/ JSON and prove lossless coverage.

Sources:
  * IKA script fields in scra/*.bin (dialogue, speaker, choice and contest table) via tbl/jp.tbl.
  * ARM9 pointer-referenced display strings in the five discovery windows.
  * The six UTF-16LE DS menu banner title slots.

    python -X utf8 tools/extract.py dump [--force]   write missing script/ JSON (--force refreshes jp, keeping en)
    python -X utf8 tools/extract.py verify           round-trip every string, check coverage and script/ files
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from recon import records, retail  # noqa: E402
from tbl import Table  # noqa: E402

TBL = ROOT / "tbl/jp.tbl"
SCRIPT = ROOT / "script"
IKA_DIR = SCRIPT / "ika"
ARM9_JSON = SCRIPT / "arm9.json"
BANNER_JSON = SCRIPT / "banner.json"
IKA_SIGNATURE = b"IKA SEQ SYSTEM  v3.1 HuneX 2007 "
BANNER_OFFSET = 0x16AE40
BANNER_SLOTS = 6
BANNER_SLOT_SIZE = 256

# ARM9 text discovery windows (start inclusive, end exclusive) from docs/re/text.md.
WINDOWS = (
    (0x0F0D04, 0x0F113C),  # ten name-entry key maps: functional data, not display text
    (0x0FF288, 0x104C00),  # greetings, travel, setup, help, title, appeal and item text
    (0x10C034, 0x114500),  # names, pronouns, costume labels among resource paths/IDs
    (0x1198D8, 0x122A00),  # clothing descriptions, saving, video/music/voice galleries
    (0x12AB1C, 0x12BCD6),  # network, data, errors and unlock notices
)
KEYMAP_WINDOW = WINDOWS[0]

# Expected retail inventory. These are coverage gates, not guesses.
IKA_FIELD_COUNTS = {"speaker": 14805, "dialogue": 15070, "choice": 322, "contest": 294}
IKA_FIELD_TOTAL = sum(IKA_FIELD_COUNTS.values())
IKA_FILES_WITH_TEXT = 176
ARM9_TARGETS_IN_WINDOWS = 4454
ARM9_VALID_STRINGS = 4188
ARM9_TEXT_STRINGS = 1854
ARM9_DATA_STRINGS = 2334
ARM9_DATA_BREAKDOWN = {"keymap": 10, "inside": 5, "ascii": 2319}

# Fullwidth/Japanese characters; halfwidth katakana (U+FF61-U+FF9F) is single-byte CP932 and binary noise here.
JP_DOUBLE = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff60\uffe0-\uffe6]")
JP_PAIR = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff60\uffe0-\uffe6]{2,}")
ASCII_FORMAT = re.compile(r"(?:%[sd])+")
ASCII_DISPLAY = {"ScrambleDays!?", "BOY...READY LADY!!!"}
ESCAPE = re.compile(r"\[[0-9A-Fa-f]{2}\]")


def load_table() -> Table:
    return Table.load(TBL)


# ---------------------------------------------------------------------------
# Extraction


def ika_docs(rom, table: Table) -> dict[str, dict]:
    """One document per scra file that has text fields, keyed by file stem."""
    docs: dict[str, dict] = {}
    for i, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(i)
        if not path.startswith("scra/"):
            continue
        data = bytes(data)
        if not data.startswith(IKA_SIGNATURE):
            raise AssertionError(f"{path}: not an IKA script")
        stem = Path(path).stem
        entries = []
        for kind, offset, payload in records(stem, data, Counter()):
            text, used = table.decode(payload, length=len(payload))
            if used != len(payload) or table.encode(text) != payload:
                raise AssertionError(f"{stem}@{offset:x}: field roundtrip failed")
            if ESCAPE.search(text):
                raise AssertionError(f"{stem}@{offset:x}: unknown bytes in table: {text!r}")
            entries.append({
                "id": f"{stem}#{len(entries) + 1:04d}",
                "role": kind,
                "off": offset,
                "bytes": len(payload),
                "jp": text,
                "en": "",
            })
        if entries:
            docs[stem] = {"source": f"scra/{stem}.bin", "kind": "ika", "entries": entries}
    return docs


def _is_lead(b: int) -> bool:
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF


def _is_trail(b: int) -> bool:
    return 0x40 <= b <= 0x7E or 0x80 <= b <= 0xFC


def decode_cp932_string(arm: bytes, offset: int, maxlen: int = 8192):
    """Decode one null-terminated CP932 string; return (total_length, raw, text) or None."""
    pos = offset
    limit = min(len(arm), offset + maxlen)
    while pos < limit:
        b = arm[pos]
        if b == 0:
            if pos == offset:
                return None
            raw = arm[offset:pos]
            try:
                text = raw.decode("cp932")
            except UnicodeDecodeError:
                return None
            if any(ord(ch) < 0x20 and ch not in "\n\t" for ch in text):
                return None
            return pos - offset + 1, raw, text
        if _is_lead(b):
            if pos + 1 >= len(arm) or not _is_trail(arm[pos + 1]):
                return None
            pos += 2
        elif b in (9, 10) or 0x20 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
            pos += 1
        else:
            return None
    return None


def arm9_targets(arm: bytes) -> dict[int, list[int]]:
    """Aligned u32 words that look like absolute ARM9 pointers, grouped by target offset."""
    targets: dict[int, list[int]] = {}
    end = 0x02000000 + len(arm)
    for pos in range(0, len(arm) - 3, 4):
        value = struct.unpack_from("<I", arm, pos)[0]
        if 0x02000000 <= value < end:
            targets.setdefault(value - 0x02000000, []).append(pos)
    return targets


def in_windows(offset: int) -> bool:
    return any(start <= offset < end for start, end in WINDOWS)


def has_double_byte(text: str) -> bool:
    return any(len(ch.encode("cp932")) == 2 for ch in text)


def classify_arm9(arm: bytes, table: Table):
    """Return (entries, data, stats). data is [(offset, reason, text)] for non-display strings."""
    targets = arm9_targets(arm)
    window_targets = {a: refs for a, refs in targets.items() if in_windows(a)}
    valid = {}
    for a in sorted(window_targets):
        decoded = decode_cp932_string(arm, a)
        if decoded:
            valid[a] = decoded

    inside = set()
    for a in valid:
        for b, (length, _, _) in valid.items():
            if b < a < b + length - 1:
                inside.add(a)
                break

    entries, data = [], []
    for a, (length, raw, text) in sorted(valid.items()):
        if a in inside:
            data.append((a, "inside", text))
        elif KEYMAP_WINDOW[0] <= a < KEYMAP_WINDOW[1]:
            data.append((a, "keymap", text))
        elif has_double_byte(text):
            jp, used = table.decode(raw, length=len(raw))
            if used != len(raw) or table.encode(jp) != raw:
                raise AssertionError(f"arm9@{a:06x}: string roundtrip failed: {text!r}")
            if ESCAPE.search(jp):
                raise AssertionError(f"arm9@{a:06x}: unknown bytes in table: {jp!r}")
            entries.append({
                "id": f"arm9#{a:06x}",
                "role": "arm9",
                "off": a,
                "bytes": len(raw),
                "jp": jp,
                "en": "",
            })
        elif ASCII_FORMAT.fullmatch(text) or text in ASCII_DISPLAY:
            jp, used = table.decode(raw, length=len(raw))
            if used != len(raw) or table.encode(jp) != raw:
                raise AssertionError(f"arm9@{a:06x}: string roundtrip failed: {text!r}")
            entries.append({
                "id": f"arm9#{a:06x}",
                "role": "arm9",
                "off": a,
                "bytes": len(raw),
                "jp": jp,
                "en": "",
            })
        else:
            data.append((a, "ascii", text))

    stats = {
        "targets": len(window_targets),
        "valid": len(valid),
        "text": len(entries),
        "data": len(data),
        "reasons": Counter(reason for _, reason, _ in data),
    }
    return entries, data, stats


def banner_entry(raw: bytes, table: Table) -> dict:
    slots = []
    for i in range(BANNER_SLOTS):
        start = BANNER_OFFSET + i * BANNER_SLOT_SIZE
        slots.append(raw[start:start + BANNER_SLOT_SIZE])
    texts = []
    for slot in slots:
        decoded = slot.decode("utf-16le")
        body, sep, rest = decoded.partition("\0")
        if not sep or rest.strip("\0"):
            raise AssertionError("banner slot is not a single NUL-padded UTF-16LE string")
        if body.encode("utf-16le") + b"\0" * (BANNER_SLOT_SIZE - len(body.encode("utf-16le"))) != slot:
            raise AssertionError("banner slot does not roundtrip")
        texts.append(body)
    if len(set(texts)) != 1:
        raise AssertionError("banner title copies differ")
    body = texts[0]
    cp932 = body.encode("cp932")
    jp, used = table.decode(cp932, length=len(cp932))
    if used != len(cp932) or table.encode(jp) != cp932:
        raise AssertionError("banner title does not roundtrip through tbl/jp.tbl")
    if ESCAPE.search(jp):
        raise AssertionError(f"banner title has unknown table bytes: {jp!r}")
    return {
        "source": "banner (0x16AE40, six 256-byte UTF-16LE slots)",
        "kind": "banner",
        "entries": [{
            "id": "banner#title",
            "role": "banner",
            "slots": list(range(BANNER_SLOTS)),
            "bytes": len(cp932),
            "jp": jp,
            "en": "",
        }],
    }


def build_documents(raw: bytes, rom, table: Table):
    ika = ika_docs(rom, table)
    arm_entries, arm_data, arm_stats = classify_arm9(bytes(rom.arm9), table)
    arm_doc = {"source": "arm9.bin", "kind": "arm9", "entries": arm_entries}
    banner_doc = banner_entry(raw, table)
    return ika, arm_doc, banner_doc, arm_data, arm_stats


# ---------------------------------------------------------------------------
# Writing


def write_json(path: Path, doc: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def existing_english(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    doc = json.loads(path.read_text(encoding="utf-8"))
    return {e["id"]: e for e in doc.get("entries", [])}


def dump(force: bool) -> int:
    raw, rom = retail()
    table = load_table()
    ika, arm_doc, banner_doc, _, _ = build_documents(raw, rom, table)
    written = kept = 0

    def put(path: Path, doc: dict):
        nonlocal written, kept
        if path.exists() and not force:
            kept += 1
            return
        if path.exists():
            old = existing_english(path)
            for entry in doc["entries"]:
                prev = old.get(entry["id"])
                if prev:
                    for key in ("en", "status"):
                        if prev.get(key):
                            entry[key] = prev[key]
        write_json(path, doc)
        written += 1

    for stem in sorted(ika):
        put(IKA_DIR / f"{stem}.json", ika[stem])
    put(ARM9_JSON, arm_doc)
    put(BANNER_JSON, banner_doc)
    print(f"{written} script files written, {kept} existing kept")
    return 0


# ---------------------------------------------------------------------------
# Verification and coverage


def ika_uncovered(rom) -> list[tuple[str, int, str]]:
    """Japanese byte runs in scra files outside every extracted field (allow the two operand false hits)."""
    hits = []
    for i, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(i)
        if not path.startswith("scra/"):
            continue
        data = bytes(data)
        stem = Path(path).stem
        covered = bytearray(len(data))
        for _, offset, payload in records(stem, data, Counter()):
            end = offset + 2 + len(payload) + 2
            if data[offset] != 0x5C or data[offset + 1] != end - offset:
                raise AssertionError(f"{stem}@{offset:x}: malformed field boundary")
            covered[offset:end] = b"\x01" * (end - offset)
        pos = 0
        while pos < len(data):
            if covered[pos] or not _is_lead(data[pos]) or pos + 1 >= len(data) or covered[pos + 1]:
                pos += 1
                continue
            if not _is_trail(data[pos + 1]):
                pos += 1
                continue
            try:
                ch = data[pos:pos + 2].decode("cp932")
            except UnicodeDecodeError:
                pos += 1
                continue
            if not JP_DOUBLE.match(ch):
                pos += 1
                continue
            start = pos
            text = ""
            while pos + 1 < len(data) and not covered[pos] and data[pos] != 0:
                if (_is_lead(data[pos]) and not covered[pos + 1] and _is_trail(data[pos + 1])):
                    try:
                        ch2 = data[pos:pos + 2].decode("cp932")
                    except UnicodeDecodeError:
                        break
                    if JP_DOUBLE.match(ch2):
                        text += ch2
                        pos += 2
                        continue
                break
            if len(JP_PAIR.findall(text)) or any(len(m) >= 2 for m in re.findall(r"[\u3040-\u30ff\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+", text)):
                hits.append((stem, start, text))
            if pos == start:
                pos += 2
    return hits


def arm9_uncovered(arm: bytes, table: Table) -> list[tuple[int, str]]:
    """Japanese strings in ARM9 windows not covered by a pointer-targeted valid string."""
    targets = arm9_targets(arm)
    ranges = []
    targets_in = [a for a in targets if in_windows(a)]
    for a in targets_in:
        decoded = decode_cp932_string(arm, a)
        if decoded:
            ranges.append((a, a + decoded[0] - 1))
    hits = []
    for start, end in WINDOWS:
        pos = start
        while pos < end:
            decoded = decode_cp932_string(arm, pos)
            if decoded and JP_PAIR.search(decoded[2]):
                reach = pos + decoded[0] - 1
                covered = any(a <= pos < b for a, b in ranges)
                if not covered:
                    hits.append((pos, decoded[2]))
                pos = reach + 1
            else:
                pos += 1
    return hits


def source_fields(doc: dict) -> list[dict]:
    keep = ("id", "role", "off", "bytes", "slots", "jp")
    return [{k: e[k] for k in keep if k in e} for e in doc["entries"]]


def verify() -> int:
    submitted = load_table()
    raw, rom = retail()
    ika, arm_doc, banner_doc, arm_data, arm_stats = build_documents(raw, rom, submitted)

    # IKA roundtrip and counts
    fields = Counter()
    for stem, doc in ika.items():
        for e in doc["entries"]:
            fields[e["role"]] += 1
    if dict(fields) != IKA_FIELD_COUNTS:
        raise AssertionError(f"IKA field counts differ: {dict(fields)}")
    if len(ika) != IKA_FILES_WITH_TEXT:
        raise AssertionError(f"IKA files with text: {len(ika)}")
    uncovered_ika = ika_uncovered(rom)
    if uncovered_ika:
        raise AssertionError(f"IKA uncovered Japanese runs: {uncovered_ika[:8]}")

    # ARM9 classification, roundtrip and coverage
    if arm_stats["targets"] != ARM9_TARGETS_IN_WINDOWS:
        raise AssertionError(f"ARM9 targets in windows: {arm_stats['targets']}")
    if arm_stats["valid"] != ARM9_VALID_STRINGS:
        raise AssertionError(f"ARM9 valid strings: {arm_stats['valid']}")
    if arm_stats["text"] != ARM9_TEXT_STRINGS or arm_stats["data"] != ARM9_DATA_STRINGS:
        raise AssertionError(f"ARM9 text/data: {arm_stats['text']}/{arm_stats['data']}")
    if dict(arm_stats["reasons"]) != ARM9_DATA_BREAKDOWN:
        raise AssertionError(f"ARM9 data classification: {dict(arm_stats['reasons'])}")
    uncovered_arm = arm9_uncovered(bytes(rom.arm9), submitted)
    if uncovered_arm:
        raise AssertionError(f"ARM9 uncovered Japanese strings: {uncovered_arm[:8]}")
    # Every ARM9 text string roundtrips directly from its ROM bytes (already checked in classify_arm9,
    # repeat through the table here to make the test explicit).
    checked_arm = 0
    for e in arm_doc["entries"]:
        raw_bytes = submitted.encode(e["jp"])
        target = bytes(rom.arm9)[e["off"]:e["off"] + e["bytes"]]
        if raw_bytes != target:
            raise AssertionError(f"{e['id']}: encode(decode()) differs from ROM")
        text, used = submitted.decode(raw_bytes, length=len(raw_bytes))
        if used != len(raw_bytes) or text != e["jp"]:
            raise AssertionError(f"{e['id']}: decode roundtrip differs")
        checked_arm += 1
    if checked_arm != ARM9_TEXT_STRINGS:
        raise AssertionError("ARM9 text roundtrip count")

    # Banner six slots
    if len(banner_doc["entries"]) != 1 or banner_doc["entries"][0]["slots"] != list(range(BANNER_SLOTS)):
        raise AssertionError("banner entry shape")
    slot_bytes = banner_doc["entries"][0]["jp"]
    banner_text = submitted.encode(slot_bytes).decode("cp932")
    for i in range(BANNER_SLOTS):
        start = BANNER_OFFSET + i * BANNER_SLOT_SIZE
        slot = raw[start:start + BANNER_SLOT_SIZE]
        if slot != banner_text.encode("utf-16le") + b"\0" * (BANNER_SLOT_SIZE - len(banner_text.encode("utf-16le"))):
            raise AssertionError(f"banner slot {i} differs")

    # script/ is in step with the extraction (English/status fields are allowed to differ).
    disk_ika = {}
    if IKA_DIR.exists():
        for path in sorted(IKA_DIR.glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            disk_ika[path.stem] = doc
    if set(disk_ika) != set(ika):
        raise AssertionError(f"script/ika files differ: missing {sorted(set(ika)-set(disk_ika))[:4]} "
                             f"extra {sorted(set(disk_ika)-set(ika))[:4]}")
    for stem in ika:
        if source_fields(disk_ika[stem]) != source_fields(ika[stem]):
            raise AssertionError(f"script/ika/{stem}.json is stale; run extract.py dump --force")
    for path, doc in ((ARM9_JSON, arm_doc), (BANNER_JSON, banner_doc)):
        if not path.exists():
            raise AssertionError(f"missing {path.relative_to(ROOT)}; run extract.py dump")
        disk = json.loads(path.read_text(encoding="utf-8"))
        if source_fields(disk) != source_fields(doc):
            raise AssertionError(f"{path.relative_to(ROOT)} is stale; run extract.py dump --force")

    # Unique IDs across all script files (batches.py needs one key per entry).
    seen = set()
    for path in sorted(SCRIPT.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for e in doc.get("entries", []):
            if e["id"] in seen:
                raise AssertionError(f"duplicate id {e['id']}")
            seen.add(e["id"])

    print(f"IKA: {IKA_FIELD_TOTAL} fields in {len(ika)} files roundtrip; coverage clean.")
    print(f"ARM9: {arm_stats['targets']} targets, {arm_stats['valid']} strings: {arm_stats['text']} text "
          f"roundtrip, {arm_stats['data']} classified data {dict(arm_stats['reasons'])}; coverage clean.")
    print(f"Banner: {BANNER_SLOTS} UTF-16LE slots roundtrip; script/ matches ({len(seen)} entries).")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("dump", "verify"))
    parser.add_argument("--force", action="store_true", help="dump: overwrite existing script files (keeps en)")
    args = parser.parse_args(argv)
    if args.command == "dump":
        return dump(args.force)
    return verify()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except AssertionError as exc:
        sys.exit(f"extract verify failed: {exc}")
