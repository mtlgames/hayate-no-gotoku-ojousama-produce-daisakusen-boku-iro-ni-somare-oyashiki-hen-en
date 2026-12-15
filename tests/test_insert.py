"""Phase 7 insertion, fit, romdiff, boxes.py and jp_left.py regression tests on a fresh temp build."""
from collections import Counter
from pathlib import Path
import re
import struct
import subprocess
import sys

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import insert_text  # noqa: E402
import marker_build  # noqa: E402
import ndsrom  # noqa: E402
import romdiff  # noqa: E402
import textfit  # noqa: E402
from recon import records, rom_path  # noqa: E402
from skill import SCRIPTS  # noqa: E402

pytestmark = pytest.mark.skipif(not rom_path().is_file(), reason="no dump in rom/")
JP = re.compile(r"[぀-ヿ一-鿿]")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("insert")
    orig_bytes = rom_path().read_bytes()
    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    rom = ndspy.rom.NintendoDSRom(orig_bytes)
    info = insert_text.apply(rom, export_dir=out_dir)
    new_bytes = ndsrom.save(rom, orig_bytes)
    new_rom = ndspy.rom.NintendoDSRom(new_bytes)
    return {
        "dir": out_dir,
        "info": info,
        "orig_bytes": orig_bytes,
        "new_bytes": new_bytes,
        "orig_rom": orig_rom,
        "new_rom": new_rom,
    }


def test_counts_and_nitrofs_leaves(built):
    info = built["info"]
    assert info["ika_files"] == 176
    assert info["ika_fields"] == 30491
    assert info["arm9_patched"] + len(info["arm9_kept"]) + len(info["arm9_unchanged"]) == 1854
    assert len(info["arm9_kept"]) == 10
    assert info["banner_slots"] == 6
    assert len(built["new_bytes"]) == len(built["orig_bytes"])

    orig_r, new_r = built["orig_rom"], built["new_rom"]
    assert orig_r.arm7 == new_r.arm7
    assert orig_r.arm9OverlayTable == new_r.arm9OverlayTable
    assert orig_r.arm7OverlayTable == new_r.arm7OverlayTable
    changed = [
        new_r.filenames.filenameOf(fid)
        for fid, data in enumerate(new_r.files)
        if orig_r.files[fid] != data
    ]
    assert len(changed) == 176
    assert all(name and name.startswith("scra/") and name.endswith(".bin") for name in changed)


def test_arm9_and_banner_romdiff(built):
    orig_r, new_r = built["orig_rom"], built["new_rom"]
    writes = romdiff.load_writes(built["dir"] / "arm9_writes.txt")
    # Allowed range in ARM9: only the appended startup copy + shifted 24-byte autoload table + new 12-byte entry
    appended = [range(len(orig_r.arm9) - 24, len(new_r.arm9))]
    errs, ok = romdiff.check(orig_r.arm9, new_r.arm9, appended, writes)
    assert errs == [], "\n".join(errs[:20])
    assert ok > 0

    # Banner: only CRC16 (0x02..0x03) and the six UTF-16LE title slots (0x240..0x83F) may change
    b_errs, _ = romdiff.check(orig_r.iconBanner, new_r.iconBanner, [range(0x02, 0x04), range(0x240, 0x840)], [])
    assert b_errs == [], "\n".join(b_errs[:20])
    title0 = new_r.iconBanner[0x240:0x340].decode("utf-16le").rstrip("\0")
    assert title0 and not JP.search(title0)
    for slot in range(6):
        assert new_r.iconBanner[0x240 + slot * 256:0x340 + slot * 256] == new_r.iconBanner[0x240:0x340]


def test_arm9_slots_readback_and_relocated(built):
    orig_r, new_r = built["orig_rom"], built["new_rom"]
    arm = new_r.arm9
    table = struct.unpack_from("<I", arm, 0xB9C)[0] - 0x02000000
    dest, block_len, bss = struct.unpack_from("<III", arm, table + 24)
    assert dest == marker_build.ARENA and bss == 0 and block_len > 0

    import json
    meta = json.loads((built["dir"] / "slots.json").read_text(encoding="utf-8"))
    for eid, rec in meta["arm9_slots"].items():
        for slot in rec["slots"]:
            orig_ptr = struct.unpack_from("<I", orig_r.arm9, slot)[0]
            new_ptr = struct.unpack_from("<I", arm, slot)[0]
            assert orig_ptr == 0x02000000 + rec["off"], eid
            assert marker_build.ARENA <= new_ptr < marker_build.ARENA + block_len, eid
            file_off = (new_ptr - marker_build.ARENA) + (table - block_len)
            end = arm.index(b"\0", file_off)
            raw = arm[file_off:end]
            assert len(raw) == rec["bytes"], eid
            assert not JP.search(raw.decode("cp932")), eid


def test_ika_readback_codes_and_no_jp(built):
    import json
    new_r = built["new_rom"]
    for path in sorted((ROOT / "script/ika").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        raw_bin = new_r.getFileByName(f"scra/{path.stem}.bin")
        fields = [b for _, _, b in records(path.stem, raw_bin, Counter())]
        assert len(fields) == len(doc["entries"]), path.stem
        for e, payload in zip(doc["entries"], fields, strict=True):
            text = payload.decode("cp932")
            assert not JP.search(text), f"{e['id']}: {text!r}"
            # Non-layout control codes (@p, @1..@6, &a..&w, %1/%2/%a/%m/%n, {3...}) preserved
            jp_codes = Counter(m[0] for m in textfit.TOKEN.finditer(e["jp"]) if m[0] not in ("@n", "@N", "{br}"))
            en_codes = Counter(m[0] for m in textfit.TOKEN.finditer(text) if m[0] not in ("@n", "@N", "{br}"))
            assert jp_codes == en_codes, f"{e['id']}: {jp_codes} != {en_codes}"


def test_boxes_and_jp_left(built):
    py = [sys.executable, "-X", "utf8"]
    r_box = subprocess.run(
        [*py, str(Path(SCRIPTS) / "boxes.py"), str(built["dir"] / "text.tsv"), str(ROOT / "docs/boxes.tsv")],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    assert r_box.returncode == 0, r_box.stdout + r_box.stderr

    # jp_left on built ARM9 live display pointer slots (with --kanji-runs --min 1 --dbcs)
    # Note: arm9_slots.txt holds target file offsets in the appended block for patched slots; map RAM target -> file off
    arm = built["new_rom"].arm9
    table = struct.unpack_from("<I", arm, 0xB9C)[0] - 0x02000000
    dest, block_len, _ = struct.unpack_from("<III", arm, table + 24)
    block_file = table - block_len
    file_slots = []
    for line in (built["dir"] / "arm9_slots.txt").read_text(encoding="utf-8").splitlines():
        slot_h, target_h = line.split()
        target = int(target_h, 16)
        if marker_build.ARENA - 0x02000000 <= target < marker_build.ARENA - 0x02000000 + block_len:
            target = block_file + (target - (marker_build.ARENA - 0x02000000))
        file_slots.append(f"{slot_h} {target:X}")
    slots_file = built["dir"] / "arm9_file_slots.txt"
    slots_file.write_text("\n".join(file_slots) + "\n", encoding="utf-8", newline="\n")

    r_arm = subprocess.run(
        [*py, str(Path(SCRIPTS) / "jp_left.py"), str(built["dir"] / "arm9.bin"),
         "--slots", str(slots_file), "--sjis", "--kanji-runs", "--min", "1", "--dbcs"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    assert r_arm.returncode == 0, r_arm.stdout + r_arm.stderr

    r_ika = subprocess.run(
        [*py, str(Path(SCRIPTS) / "jp_left.py"), str(built["dir"] / "ika_blob.bin"),
         "--slots", str(built["dir"] / "ika_slots.txt"), "--sjis", "--kanji-runs", "--min", "1", "--dbcs"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    assert r_ika.returncode == 0, r_ika.stdout + r_ika.stderr
