"""Phase 7 insertion, fit, romdiff, boxes.py, jp_left.py and negative mutation tests on a fresh complete build."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import ndspy.rom
from ndspy import _common
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import build as rom_build  # noqa: E402
import check_insert  # noqa: E402
import insert_text  # noqa: E402
import marker_build  # noqa: E402
import textfit  # noqa: E402
from recon import records, rom_path  # noqa: E402
from skill import SCRIPTS  # noqa: E402

pytestmark = pytest.mark.skipif(not rom_path().is_file(), reason="no dump in rom/")
JP = re.compile(r"[぀-ヿ一-鿿]")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("insert_full")
    orig_bytes = rom_path().read_bytes()
    # Build a fresh COMPLETE English ROM (text + tile art + 3D textures) via build.build(),
    # plus export text.tsv / arm9_writes.txt into out_dir from a separate clean plan.
    new_bytes = rom_build.build(orig_bytes)
    expected = check_insert.expected_outputs(orig_bytes)
    orig_r, plan, _, _ = expected
    insert_text._export_rows(plan["rows"], plan["boxes"], out_dir / "text.tsv")
    write_lines = [f"{off:X} {orig_b.hex()} {new_b.hex()} {label}"
                   for off, orig_b, new_b, label in plan["planned_writes"]]
    (out_dir / "arm9_writes.txt").write_text("\n".join(write_lines) + "\n", encoding="utf-8", newline="\n")
    return {
        "dir": out_dir,
        "orig_bytes": orig_bytes,
        "new_bytes": new_bytes,
        "expected": expected,
        "orig_rom": orig_r,
        "new_rom": ndspy.rom.NintendoDSRom(new_bytes),
        "plan": plan,
    }


def test_full_rom_verification_and_counts(built):
    plan = built["plan"]
    assert len(plan["expected_scra"]) == 176
    assert plan["ika_fields"] == 30491
    assert len(plan["patches"]) + len(plan["arm9_kept"]) + len(plan["arm9_unchanged"]) == 1854
    assert len(plan["arm9_kept"]) == 10

    ok, errs, stats = check_insert.verify_full_rom(
        built["orig_bytes"],
        built["new_bytes"],
        expected=built["expected"],
        writes_file=built["dir"] / "arm9_writes.txt",
    )
    assert ok, "\n".join(errs)
    assert stats["scra"] == 176
    # 421 + phase 8 round 3: the shop "How many?" prompt sheet (Bg/shop_bg_s1) and the day-screen logo (Bg/today_bg)
    # + D15: the latin9 stat labels add one tile to Bg/SLG_sel_bg_s, so its .NSCR changes too
    # - the unbroken-word move titles: vtr_079's new layout needs no tile repoint, so its .NCER stays retail
    assert stats["gfx"] == 423
    assert stats["tex"] == 14
    assert stats["arm9_verified"] > 0


def test_negative_header_game_code_mutation(built):
    # Mutate game code at 0x0C from YHBJ to XHBJ (both raw and with recomputed header CRC16)
    raw_mut = bytearray(built["new_bytes"])
    assert raw_mut[0x0C:0x10] == b"YHBJ"
    raw_mut[0x0C] = ord("X")
    ok, errs, _ = check_insert.verify_full_rom(built["orig_bytes"], bytes(raw_mut), expected=built["expected"])
    assert not ok
    assert any("header" in e for e in errs)

    crc_mut = bytearray(raw_mut)
    struct.pack_into("<H", crc_mut, 0x15E, _common.crc16(crc_mut[:0x15E]))
    ok2, errs2, _ = check_insert.verify_full_rom(built["orig_bytes"], bytes(crc_mut), expected=built["expected"])
    assert not ok2
    assert any("header" in e for e in errs2)


def test_negative_corrupt_graphics_and_unchanged_file(built):
    new_bytes = built["new_bytes"]
    new_r = built["new_rom"]
    fat_off, _ = struct.unpack_from("<2I", new_bytes, 0x48)

    # Mutate Bg/adv_bg_m.NCGR magic RGCN -> SGCN in the built cartridge image
    fid = new_r.filenames.idOf("Bg/adv_bg_m.NCGR")
    start, end = struct.unpack_from("<2I", new_bytes, fat_off + fid * 8)
    assert new_bytes[start:start + 4] == b"RGCN"
    mut = bytearray(new_bytes)
    mut[start] = ord("S")
    ok, errs, _ = check_insert.verify_full_rom(built["orig_bytes"], bytes(mut), expected=built["expected"])
    assert not ok
    assert any("Bg/adv_bg_m.NCGR" in e for e in errs)

    # Mutate an unchanged NitroFS file
    unchanged_fid = next(
        i for i in range(len(new_r.files))
        if new_r.files[i] == built["orig_rom"].files[i] and len(new_r.files[i]) > 0
    )
    u_start, _ = struct.unpack_from("<2I", new_bytes, fat_off + unchanged_fid * 8)
    mut2 = bytearray(new_bytes)
    mut2[u_start] ^= 0xFF
    ok2, errs2, _ = check_insert.verify_full_rom(built["orig_bytes"], bytes(mut2), expected=built["expected"])
    assert not ok2
    assert any("unexpected modified file" in e for e in errs2)

    # Mutate an ARM9 byte outside planned writes
    arm9_off = struct.unpack_from("<I", new_bytes, 0x20)[0]
    mut3 = bytearray(new_bytes)
    mut3[arm9_off + 0x100] ^= 0xFF
    ok3, errs3, _ = check_insert.verify_full_rom(built["orig_bytes"], bytes(mut3), expected=built["expected"])
    assert not ok3
    assert any("ARM9 romdiff" in e for e in errs3)


def test_boxes_and_reopened_jp_left(built):
    py = [sys.executable, "-X", "utf8"]
    r_box = subprocess.run(
        [*py, str(Path(SCRIPTS) / "boxes.py"), str(built["dir"] / "text.tsv"), str(ROOT / "docs/boxes.tsv")],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    assert r_box.returncode == 0, r_box.stdout + r_box.stderr

    ok, errs = check_insert.verify_jp_left_from_rom(
        built["orig_bytes"], built["new_bytes"], built["dir"] / "scan_clean", plan=built["plan"], check_payloads=True
    )
    assert ok, "\n".join(errs)


def test_negative_jp_injected_into_arm9_and_ika(built):
    new_bytes = built["new_bytes"]
    plan = built["plan"]
    sjis_jp = "あいう".encode("cp932")
    assert len(sjis_jp) == 6

    # 1. Inject CP932 あいう into the first 6 bytes of arm9#101f64 inside the built ROM bytes
    arm9_off = struct.unpack_from("<I", new_bytes, 0x20)[0]
    arm = built["new_rom"].arm9
    table = struct.unpack_from("<I", arm, 0xB9C)[0] - 0x02000000
    dest, block_len, _ = struct.unpack_from("<III", arm, table + 24)
    block_file = table - block_len
    slot0 = plan["arm9_pointer_slots"]["arm9#101f64"][0]
    ptr = struct.unpack_from("<I", arm, slot0)[0]
    arm_str_off = block_file + (ptr - dest)
    rom_arm_str_off = arm9_off + arm_str_off
    assert new_bytes[rom_arm_str_off:rom_arm_str_off + 6] == b"Dragon"

    mut_arm = bytearray(new_bytes)
    mut_arm[rom_arm_str_off:rom_arm_str_off + 6] = sjis_jp
    # Fails jp_left.py ITSELF even without payload equality checking
    ok_jp, errs_jp = check_insert.verify_jp_left_from_rom(
        built["orig_bytes"], bytes(mut_arm), built["dir"] / "scan_mut_arm9", plan=plan, check_payloads=False
    )
    assert not ok_jp
    assert any("jp_left ARM9 failed" in e for e in errs_jp)
    # Also fails with payload check enabled
    ok_full, errs_full = check_insert.verify_jp_left_from_rom(
        built["orig_bytes"], bytes(mut_arm), built["dir"] / "scan_mut_arm9_full", plan=plan, check_payloads=True
    )
    assert not ok_full
    assert any("ARM9 payload mismatch arm9#101f64" in e for e in errs_full)

    # 2. Inject CP932 あいう into the first 6 bytes of adv_00_09#0004 (1-based ID -> index 3) inside the built ROM bytes
    fat_off, _ = struct.unpack_from("<2I", new_bytes, 0x48)
    fid = built["new_rom"].filenames.idOf("scra/adv_00_09.bin")
    file_start, _ = struct.unpack_from("<2I", new_bytes, fat_off + fid * 8)
    raw_bin = built["new_rom"].files[fid]
    recs = list(records("adv_00_09", raw_bin, Counter()))
    _, rec_off, rec_bytes = recs[3]
    assert len(rec_bytes) >= 6
    rom_ika_str_off = file_start + rec_off + 2  # skip 2-byte IKA header (0x5C, len+4)
    assert new_bytes[rom_ika_str_off:rom_ika_str_off + len(rec_bytes)] == rec_bytes

    mut_ika = bytearray(new_bytes)
    mut_ika[rom_ika_str_off:rom_ika_str_off + 6] = sjis_jp
    ok_jp2, errs_jp2 = check_insert.verify_jp_left_from_rom(
        built["orig_bytes"], bytes(mut_ika), built["dir"] / "scan_mut_ika", plan=plan, check_payloads=False
    )
    assert not ok_jp2
    assert any("jp_left IKA failed" in e for e in errs_jp2)
    ok_full2, errs_full2 = check_insert.verify_jp_left_from_rom(
        built["orig_bytes"], bytes(mut_ika), built["dir"] / "scan_mut_ika_full", plan=plan, check_payloads=True
    )
    assert not ok_full2
    assert any("IKA payload mismatch adv_00_09#0003" in e or "IKA payload mismatch adv_00_09#0004" in e for e in errs_full2)


def test_ika_codes_preserved(built):
    new_r = built["new_rom"]
    for path in sorted((ROOT / "script/ika").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        raw_bin = new_r.getFileByName(f"scra/{path.stem}.bin")
        fields = [b for _, _, b in records(path.stem, raw_bin, Counter())]
        assert len(fields) == len(doc["entries"]), path.stem
        for e, payload in zip(doc["entries"], fields, strict=True):
            text = payload.decode("cp932")
            assert not JP.search(text), f"{e['id']}: {text!r}"
            jp_codes = Counter(m[0] for m in textfit.TOKEN.finditer(e["jp"]) if m[0] not in ("@n", "@N", "{br}"))
            en_codes = Counter(m[0] for m in textfit.TOKEN.finditer(text) if m[0] not in ("@n", "@N", "{br}"))
            assert jp_codes == en_codes, f"{e['id']}: {jp_codes} != {en_codes}"


def test_training_one_row_and_appeal_word_wrap_and_wrapped_stub():
    boxes = insert_text.load_boxes()
    assert boxes["training"] == ("none", 22, 1)

    # Training enforces a single 22-cell row in insertion and lint
    with pytest.raises(ValueError):
        insert_text.format_arm9('Ojousama\'s "Expression" and more', "training", boxes)
    with pytest.raises(ValueError):
        insert_text.format_arm9('Ojousama\'s "Imagination" and more', "training", boxes)
    entries = batches.index()
    terms = batches.glossary()
    assert batches.width_problems(entries["arm9#101888"], 'Ojousama\'s "Expression" and more')
    assert batches.width_problems(entries["arm9#101860"], 'Ojousama\'s "Imagination" and more')

    # Appeal rejects word splits and stored line breaks in insertion and lint, and keeps single-line title intact
    stored, shown = insert_text.format_arm9("Dragon Wind: Sky Fist", "appeal", boxes)
    assert stored == "Dragon Wind: Sky Fist"
    assert shown == ["Dragon Wind:", "Sky Fist"]
    with pytest.raises(ValueError):
        insert_text.format_arm9("Supercalifragilisticexpial", "appeal", boxes)
    with pytest.raises(ValueError):
        insert_text.format_arm9("Dragon Wind:{br}Sky Fist", "appeal", boxes)
    assert batches.width_problems(entries["arm9#101f64"], "Supercalifragilisticexpial")
    assert batches.width_problems(entries["arm9#101f64"], "Dragon Wind:{br}Sky Fist")

    # Wrapped stub rule catches short final lines introduced by word wrapping (Minor 1)
    assert batches.stub("In this hall, how will @1 play it?", entries["cont_mesage#0113"]["jp"], entries["cont_mesage#0113"])
    assert not batches.stub("In this hall, how will @1 handle it?", entries["cont_mesage#0113"]["jp"], entries["cont_mesage#0113"])
    assert not batches.problems(entries["cont_mesage#0113"], entries["cont_mesage#0113"]["en"], terms)


def test_appeal_arm9_patch_matches_textfit():
    """Verify the patched ARM9 routine at 0x0208DD64 matches textfit.appeal_list_lines on every appeal."""
    arm9_boxes = insert_text.load_arm9_boxes()
    arm9_doc = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))
    appeals = [e for e in arm9_doc["entries"] if arm9_boxes.get(e["id"]) == "appeal"]
    assert len(appeals) == 93

    # Exact behavioral model of the 50 ARM instructions in insert_text.APPEAL_WRAP_PATCH
    def sim_arm9_wrap(raw: bytes) -> str:
        buf = bytearray(128)
        n = min(len(raw), 120)
        buf[:n] = raw[:n]
        if n <= 20:
            return buf[:n].decode("cp932")
        best, best_score, fallback = -1, 21, -1
        for i in range(1, min(20, n - 2) + 1):
            if buf[i] == 0x20:
                fallback = i
                l2 = n - i - 1
                score = max(i, l2)
                if score <= best_score:
                    best_score = score
                    best = i
        split = best if best >= 0 else fallback
        if split >= 0:
            buf[split] = 0x0A
            return buf[:n].decode("cp932")
        for j in range(n, 19, -1):
            buf[j + 1] = buf[j]
        buf[20] = 0x0A
        return buf[:n + 1].decode("cp932")

    for e in appeals:
        en = e["en"]
        expected = "\n".join(textfit.appeal_list_lines(en, 20))
        got = sim_arm9_wrap(en.encode("cp932"))
        assert got == expected, f"{e['id']}: {got!r} != {expected!r}"
        lines = got.split("\n")
        assert len(lines) <= 2 and all(textfit.cells(ln) <= 20 for ln in lines), e["id"]
        if len(lines) == 2:
            assert lines[0] + " " + lines[1] == en, f"{e['id']} split inside a word: {lines!r}"
