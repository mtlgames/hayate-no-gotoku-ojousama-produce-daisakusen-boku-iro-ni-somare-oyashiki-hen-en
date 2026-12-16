"""Phase 7 gate: build full English ROM (text + graphics + 3D textures), verify checks, romdiff, boxes, jp_left, smoke.

Exits 0 only when all of these pass:
  1. `python -X utf8 build.py` succeeds and writes build/hayate_en.nds (same 64 MiB size, tail 0xFF);
  2. `python -X utf8 tools/check.py` exits 0 (pytest incl. test_insert.py on a fresh complete build + batches.py lint);
  3. `boxes.py work/insert/text.tsv docs/boxes.tsv` exits 0;
  4. Strict full-ROM verification: header restricted to the 7 repack-updated fields with valid CRC16,
     untouched secure area/FNT/ARM7/overlay tables, non-overlapping FAT/cartridge layout with pure
     alignment gaps and 0xFF tail, ARM9 verified byte-for-byte against pre-recorded intended writes +
     expected relocated tail, banner verified byte-for-byte, and EVERY NitroFS file (all 176 scra,
     420 tile-art, 14 3D textures, and all unchanged files) verified byte-for-byte against expected bytes;
  5. `jp_left.py` run directly on the reopened final NDS (live ARM9 pointers resolved through its
     autoload table + actual `scra/*.bin` fields walked from the built ROM + UTF-16LE banner slots),
     with every extracted payload verified byte-for-byte against intended strings;
  6. Cold-boot smoke test (`emu.py build/hayate_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`) exits 0.
"""
from collections import Counter
import re
import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom
from ndspy import _common

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_textures  # noqa: E402
import insert_text  # noqa: E402
import marker_build  # noqa: E402
import romdiff  # noqa: E402
from recon import records, rom_path  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
BUILT = ROOT / "build/hayate_en.nds"
JP_RE = re.compile(r"[぀-ヿ一-鿿]")

# Only the 7 NDS header fields that ndspy/ndsrom updates when ARM9 and NitroFS files grow:
#   0x02C..0x02F ARM9 size, 0x030..0x033 ARM7 offset, 0x040..0x043 FNT offset,
#   0x048..0x04B FAT offset, 0x068..0x06B Banner offset, 0x080..0x083 Used ROM size,
#   0x15E..0x15F Header CRC16.
ALLOWED_HEADER_RANGES = [
    range(0x02C, 0x030),
    range(0x030, 0x034),
    range(0x040, 0x044),
    range(0x048, 0x04C),
    range(0x068, 0x06C),
    range(0x080, 0x084),
    range(0x15E, 0x160),
]


def run(label, cmd):
    print(f"== {label}: {' '.join(map(str, cmd))}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        print(f"FAIL {label} (exit {r.returncode})")
    return r.returncode == 0


def expected_outputs(orig_bytes):
    """Compute exact expected text, graphics, and 3D-texture outputs directly from `orig_bytes`."""
    orig_r = ndspy.rom.NintendoDSRom(orig_bytes)
    plan = insert_text.plan_text(orig_r)
    retail = gfx.retail_files()
    expected_gfx = {k: bytes(v) for k, v in gfx.import_all(retail, log=None).items()}
    expected_tex = {k: bytes(v) for k, v in gfx_textures.import_all(retail, log=None).items()}
    return orig_r, plan, expected_gfx, expected_tex


def verify_full_rom(orig_bytes, new_bytes, *, expected=None, writes_file=None):
    """Strictly verify every byte of `new_bytes` against `orig_bytes` and expected build outputs.

    Returns `(ok, errors, stats)`.
    """
    errs = []
    if len(new_bytes) != len(orig_bytes):
        return False, [f"ROM size differs: {len(new_bytes)} != {len(orig_bytes)}"], {}

    if expected is None:
        orig_r, plan, expected_gfx, expected_tex = expected_outputs(orig_bytes)
    else:
        orig_r, plan, expected_gfx, expected_tex = expected

    # 1. Header restriction + CRC16 + untouched 0x200..0x4000
    hdr_errs, _ = romdiff.check(orig_bytes[:0x200], new_bytes[:0x200], ALLOWED_HEADER_RANGES, [])
    if hdr_errs:
        errs.extend([f"header: {e}" for e in hdr_errs[:10]])
    if new_bytes[0x200:0x4000] != orig_bytes[0x200:0x4000]:
        errs.append("cartridge 0x200..0x4000 (secure area / pre-ARM9) differs from original")
    got_hdr_crc = struct.unpack_from("<H", new_bytes, 0x15E)[0]
    want_hdr_crc = _common.crc16(new_bytes[:0x15E])
    if got_hdr_crc != want_hdr_crc:
        errs.append(f"header CRC16 mismatch: got 0x{got_hdr_crc:04X}, want 0x{want_hdr_crc:04X}")

    new_r = ndspy.rom.NintendoDSRom(new_bytes)

    # 2. Header offset/size consistency, FNT identity, FAT bounds, and non-overlapping cartridge layout
    orig_arm9_off, _, _, _ = struct.unpack_from("<4I", orig_bytes, 0x20)
    orig_fnt_off, orig_fnt_sz, _, orig_fat_sz = struct.unpack_from("<4I", orig_bytes, 0x40)

    arm9_off, _, _, arm9_sz = struct.unpack_from("<4I", new_bytes, 0x20)
    arm7_off, _, _, arm7_sz = struct.unpack_from("<4I", new_bytes, 0x30)
    fnt_off, fnt_sz, fat_off, fat_sz = struct.unpack_from("<4I", new_bytes, 0x40)
    icon_off = struct.unpack_from("<I", new_bytes, 0x68)[0]
    used_sz = struct.unpack_from("<I", new_bytes, 0x80)[0]

    if arm9_off != orig_arm9_off or arm9_sz != len(new_r.arm9):
        errs.append(f"ARM9 header mismatch: off=0x{arm9_off:X} sz=0x{arm9_sz:X} len=0x{len(new_r.arm9):X}")
    if arm7_sz != len(orig_r.arm7) or new_bytes[arm7_off:arm7_off + arm7_sz] != orig_r.arm7:
        errs.append("ARM7 image differs from original")
    if new_r.arm9OverlayTable != orig_r.arm9OverlayTable or new_r.arm7OverlayTable != orig_r.arm7OverlayTable:
        errs.append("ARM9 or ARM7 overlay table changed")
    if fnt_sz != orig_fnt_sz or new_bytes[fnt_off:fnt_off + fnt_sz] != orig_bytes[orig_fnt_off:orig_fnt_off + orig_fnt_sz]:
        errs.append("FNT table differs from original")
    if fat_sz != orig_fat_sz or fat_sz % 8 != 0:
        errs.append(f"FAT size differs: 0x{fat_sz:X} != 0x{orig_fat_sz:X}")

    footer = bytes(orig_r.arm9PostData)
    if new_bytes[arm9_off + arm9_sz:arm9_off + arm9_sz + len(footer)] != footer:
        errs.append("ARM9 Nitro footer (arm9PostData) differs from original")
    if new_bytes[icon_off:icon_off + len(new_r.iconBanner)] != new_r.iconBanner:
        errs.append("banner region does not match parsed iconBanner")

    regions = [
        (0, 0x4000, "header"),
        (arm9_off, arm9_off + arm9_sz, "arm9"),
        (arm9_off + arm9_sz, arm9_off + arm9_sz + len(footer), "arm9_footer"),
        (arm7_off, arm7_off + arm7_sz, "arm7"),
        (fnt_off, fnt_off + fnt_sz, "fnt"),
        (fat_off, fat_off + fat_sz, "fat"),
        (icon_off, icon_off + len(new_r.iconBanner), "banner"),
    ]
    nfiles = fat_sz // 8
    if nfiles != len(new_r.files) or nfiles != len(orig_r.files):
        errs.append(f"FAT entry count mismatch: fat={nfiles} new={len(new_r.files)} orig={len(orig_r.files)}")
    else:
        max_fat_end = 0
        for fid in range(nfiles):
            s, e = struct.unpack_from("<2I", new_bytes, fat_off + fid * 8)
            if s > e or e > used_sz or e > len(new_bytes):
                errs.append(f"FAT file#{fid} out of range: 0x{s:X}..0x{e:X} (used=0x{used_sz:X})")
                break
            if new_bytes[s:e] != new_r.files[fid]:
                errs.append(f"FAT file#{fid} slice differs from parsed file bytes")
                break
            if e > max_fat_end:
                max_fat_end = e
            regions.append((s, e, f"file#{fid}"))
        if max_fat_end != used_sz:
            errs.append(f"header used_sz=0x{used_sz:X} != max FAT end 0x{max_fat_end:X}")

    regions.sort()
    prev_e, prev_name = 0, ""
    for s, e, name in regions:
        if s < prev_e:
            errs.append(f"cartridge region overlap: {prev_name} ends 0x{prev_e:X}, {name} starts 0x{s:X}")
            break
        if s > prev_e:
            gap = new_bytes[prev_e:s]
            if not set(gap) <= {0x00, 0xFF}:
                errs.append(f"non-padding bytes in gap 0x{prev_e:X}..0x{s:X} ({prev_name} -> {name})")
                break
        prev_e, prev_name = max(prev_e, e), name
    if prev_e != used_sz:
        errs.append(f"cartridge last region end 0x{prev_e:X} != used_sz 0x{used_sz:X}")
    if new_bytes[used_sz:] != b"\xff" * (len(new_bytes) - used_sz):
        errs.append(f"cartridge tail past used_sz 0x{used_sz:X} contains non-0xFF bytes")

    # 3. ARM9 exact check against pre-recorded intended writes + exact expected relocated tail
    planned_writes = plan["planned_writes"]
    if writes_file is not None:
        logged_writes = romdiff.load_writes(writes_file)
        if logged_writes != planned_writes:
            errs.append(f"arm9_writes.txt ({len(logged_writes)} entries) diverges from pre-recorded plan ({len(planned_writes)})")
    a_errs, ok_arm9 = romdiff.check(
        orig_r.arm9, new_r.arm9, [range(len(orig_r.arm9) - 24, len(new_r.arm9))], planned_writes
    )
    if a_errs:
        errs.extend([f"ARM9 romdiff: {e}" for e in a_errs[:15]])
    if new_r.arm9[len(orig_r.arm9) - 24:] != plan["arm9_tail"]:
        errs.append("ARM9 appended relocation block / autoload table differs from expected bytes")

    # 4. Banner exact check
    b_errs, _ = romdiff.check(orig_r.iconBanner, new_r.iconBanner, [range(0x02, 0x04), range(0x240, 0x840)], [])
    if b_errs:
        errs.extend([f"banner romdiff: {e}" for e in b_errs[:10]])
    if new_r.iconBanner != plan["expected_banner"]:
        errs.append("banner bytes differ from expected UTF-16LE slots + CRC16")

    # 5. EVERY NitroFS file (changed and unchanged) verified byte-for-byte against expected bytes
    expected_scra = plan["expected_scra"]
    scra_keys, gfx_keys, tex_keys = set(expected_scra), set(expected_gfx), set(expected_tex)
    if (scra_keys & gfx_keys) or (scra_keys & tex_keys) or (gfx_keys & tex_keys):
        errs.append("overlap between expected scra, gfx and tex NitroFS leaf sets")
    expected_fonts = {orig_r.filenames.filenameOf(i): data for i, data in plan["expected_fonts"].items()}
    expected_modified = {**expected_scra, **expected_gfx, **expected_tex, **expected_fonts}

    seen_modified = set()
    unchanged_checked = 0
    for fid, data in enumerate(new_r.files):
        name = new_r.filenames.filenameOf(fid)
        if name in expected_modified:
            seen_modified.add(name)
            if data != expected_modified[name]:
                errs.append(f"NitroFS modified file content mismatch: {name} (got {len(data)} B, want {len(expected_modified[name])} B)")
            elif data == orig_r.files[fid]:
                errs.append(f"NitroFS expected-modified file unchanged from retail: {name}")
        else:
            if data != orig_r.files[fid]:
                errs.append(f"NitroFS unexpected modified file: {name or f'fid#{fid}'}")
            else:
                unchanged_checked += 1
        if len(errs) >= 25:
            break

    missing_names = sorted(set(expected_modified) - seen_modified)
    if missing_names:
        errs.append(f"NitroFS missing expected files: {missing_names[:10]}")

    stats = {
        "scra": len(expected_scra),
        "font": len(expected_fonts),
        "gfx": len(expected_gfx),
        "tex": len(expected_tex),
        "unchanged": unchanged_checked,
        "arm9_verified": ok_arm9,
        "used_sz": used_sz,
    }
    return len(errs) == 0, errs, stats


def verify_jp_left_from_rom(orig_bytes, new_bytes, work_dir, *, plan=None, check_payloads=True):
    """Reopen `new_bytes`, resolve live ARM9 pointers via its autoload table, walk its actual
    `scra/*.bin` files, verify payloads against intended strings, and run `jp_left.py` on both.

    Returns `(ok, errors)`.
    """
    errs = []
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    orig_r = ndspy.rom.NintendoDSRom(orig_bytes)
    if plan is None:
        plan = insert_text.plan_text(orig_r)
    new_r = ndspy.rom.NintendoDSRom(new_bytes)

    # 1. ARM9: extract from reopened NDS, resolve every live pointer slot via ARM9's autoload table
    arm = bytes(new_r.arm9)
    arm_path = work_dir / "reopened_arm9.bin"
    arm_path.write_bytes(arm)

    table = struct.unpack_from("<I", arm, 0xB9C)[0] - 0x02000000
    if not (0 <= table <= len(arm) - 36):
        return False, [f"invalid ARM9 autoload table offset 0x{table:X}"]
    dest, block_len, bss = struct.unpack_from("<III", arm, table + 24)
    if dest != marker_build.ARENA or bss != 0 or block_len == 0 or block_len > table:
        return False, [f"invalid ARM9 autoload entry: dest=0x{dest:X} len=0x{block_len:X} bss=0x{bss:X}"]
    block_file = table - block_len

    arm_slot_lines = []
    for eid, slots in plan["arm9_pointer_slots"].items():
        want = plan["arm9_payloads"][eid]
        for s in slots:
            ptr = struct.unpack_from("<I", arm, s)[0]
            if dest <= ptr < dest + block_len:
                file_off = block_file + (ptr - dest)
            elif 0x02000000 <= ptr < 0x02000000 + len(orig_r.arm9):
                file_off = ptr - 0x02000000
            else:
                errs.append(f"ARM9 {eid} slot 0x{s:X} points out of bounds: 0x{ptr:08X}")
                continue
            try:
                end = arm.index(b"\0", file_off)
            except ValueError:
                errs.append(f"ARM9 {eid} at 0x{file_off:X} is not NUL-terminated")
                continue
            got = arm[file_off:end]
            if check_payloads and got != want:
                errs.append(f"ARM9 payload mismatch {eid} at 0x{file_off:X}: got {got[:24]!r}, want {want[:24]!r}")
            arm_slot_lines.append(f"{s:X} {file_off:X}")

    arm_slots_path = work_dir / "reopened_arm9_slots.txt"
    arm_slots_path.write_text("\n".join(arm_slot_lines) + "\n", encoding="utf-8", newline="\n")

    # 2. IKA: walk every scra/*.bin directly from the reopened NDS
    ika_blob = bytearray()
    ika_slot_lines = []
    for stem, want_payloads in sorted(plan["ika_payloads"].items()):
        raw_bin = new_r.getFileByName(f"scra/{stem}.bin")
        fields = [b for _, _, b in records(stem, raw_bin, Counter())]
        if len(fields) != len(want_payloads):
            errs.append(f"IKA {stem}: field count {len(fields)} != {len(want_payloads)}")
            continue
        for idx, (got, want) in enumerate(zip(fields, want_payloads, strict=True), 1):
            if check_payloads and got != want:
                errs.append(f"IKA payload mismatch {stem}#{idx:04d}: got {got[:24]!r}, want {want[:24]!r}")
            lo = len(ika_blob)
            ika_blob.extend(got)
            ika_slot_lines.append(f"0 {lo:X}")
            ika_blob.append(0)

    ika_blob_path = work_dir / "reopened_ika_blob.bin"
    ika_blob_path.write_bytes(bytes(ika_blob))
    ika_slots_path = work_dir / "reopened_ika_slots.txt"
    ika_slots_path.write_text("\n".join(ika_slot_lines) + "\n", encoding="utf-8", newline="\n")

    # 3. Banner: read all 6 UTF-16LE slots directly from reopened NDS
    for slot in range(6):
        slot_text = new_r.iconBanner[0x240 + slot * 256:0x340 + slot * 256].decode("utf-16le").rstrip("\0")
        if JP_RE.search(slot_text):
            errs.append(f"banner slot {slot} contains Japanese: {slot_text!r}")
        if check_payloads and slot_text != plan["expected_banner_text"]:
            errs.append(f"banner slot {slot} text mismatch: {slot_text!r}")

    # 4. Run jp_left.py on the reopened ARM9 and reopened IKA blob
    jp_script = str(Path(SCRIPTS) / "jp_left.py")
    r_arm = subprocess.run(
        [*PY, jp_script, str(arm_path), "--slots", str(arm_slots_path), "--sjis", "--kanji-runs", "--min", "1", "--dbcs"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    if r_arm.returncode != 0:
        errs.append(f"jp_left ARM9 failed (exit {r_arm.returncode}): {(r_arm.stdout + r_arm.stderr).strip()[:400]}")

    r_ika = subprocess.run(
        [*PY, jp_script, str(ika_blob_path), "--slots", str(ika_slots_path), "--sjis", "--kanji-runs", "--min", "1", "--dbcs"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    if r_ika.returncode != 0:
        errs.append(f"jp_left IKA failed (exit {r_ika.returncode}): {(r_ika.stdout + r_ika.stderr).strip()[:400]}")

    return len(errs) == 0, errs


def check_full_romdiff(orig_bytes, new_bytes, expected):
    print("== strict full ROM diff (header, layout, ARM9 writes, banner, all NitroFS files)", flush=True)
    ok, errs, stats = verify_full_rom(
        orig_bytes, new_bytes, expected=expected, writes_file=ROOT / "work/insert/arm9_writes.txt"
    )
    if not ok:
        print("FAIL full ROM diff:\n  " + "\n  ".join(errs[:20]))
        return False
    print(f"romdiff ok: {stats['scra']} scra + {stats['font']} font + {stats['gfx']} gfx + {stats['tex']} tex + "
          f"{stats['unchanged']} unchanged NitroFS files verified byte-for-byte, "
          f"{stats['arm9_verified']} ARM9 bytes verified, used=0x{stats['used_sz']:X}")
    return True


def check_jp_left(orig_bytes, new_bytes, plan):
    print("== jp_left.py on reopened NDS (live ARM9 pointers + walked scra/*.bin + banner)", flush=True)
    ok, errs = verify_jp_left_from_rom(orig_bytes, new_bytes, ROOT / "work/insert/scan", plan=plan, check_payloads=True)
    if not ok:
        print("FAIL jp_left:\n  " + "\n  ".join(errs[:20]))
        return False
    print("jp_left ok: 0 leftover Japanese in reopened ARM9, walked scra/*.bin, and 6 banner slots; all payloads match")
    return True


def main():
    ok = run("build English ROM", [*PY, "build.py"])
    if not ok:
        return 1
    ok &= run("one-command check", [*PY, "tools/check.py"])
    ok &= run("boxes.py gate", [*PY, str(Path(SCRIPTS) / "boxes.py"), "work/insert/text.tsv", "docs/boxes.tsv"])
    orig_bytes = rom_path().read_bytes()
    new_bytes = BUILT.read_bytes()
    expected = expected_outputs(orig_bytes)
    ok &= check_full_romdiff(orig_bytes, new_bytes, expected)
    ok &= check_jp_left(orig_bytes, new_bytes, expected[1])
    ok &= run("cold-boot smoke", [*PY, str(Path(SCRIPTS) / "emu.py"), str(BUILT),
                                  "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"])
    print("phase 7 check:", "ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
