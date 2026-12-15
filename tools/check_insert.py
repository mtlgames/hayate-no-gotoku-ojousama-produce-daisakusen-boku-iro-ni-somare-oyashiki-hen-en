"""Phase 7 gate: build full English ROM (text + graphics + 3D textures), verify checks, romdiff, boxes, jp_left, smoke.

Exits 0 only when all of these pass:
  1. `python -X utf8 build.py` succeeds and writes build/hayate_en.nds (same 64 MiB size, tail 0xFF);
  2. `python -X utf8 tools/check.py` exits 0 (pytest incl. test_insert.py + batches.py lint);
  3. `boxes.py work/insert/text.tsv docs/boxes.tsv` exits 0;
  4. NitroFS leaf diff + romdiff.py verify only the 176 scra/*.bin, 420 tile-art files, 14 3D textures,
     ARM9 pointer slots + appended text block, banner slots + CRC16, and NDS header/FAT/relocated image changed;
  5. `jp_left.py` reports 0 leftover Japanese in built ARM9 display slots and built IKA payloads;
  6. Cold-boot smoke test (`emu.py build/hayate_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`) exits 0.
"""
import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_textures  # noqa: E402
import marker_build  # noqa: E402
import romdiff  # noqa: E402
from recon import rom_path  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
BUILT = ROOT / "build/hayate_en.nds"


def run(label, cmd):
    print(f"== {label}: {' '.join(map(str, cmd))}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        print(f"FAIL {label} (exit {r.returncode})")
    return r.returncode == 0


def check_full_romdiff():
    print("== full ROM NitroFS leaf diff + romdiff.py", flush=True)
    orig_bytes = rom_path().read_bytes()
    new_bytes = BUILT.read_bytes()
    if len(new_bytes) != len(orig_bytes):
        print(f"FAIL size: {len(new_bytes)} != {len(orig_bytes)}")
        return False

    orig_r = ndspy.rom.NintendoDSRom(orig_bytes)
    new_r = ndspy.rom.NintendoDSRom(new_bytes)
    if orig_r.arm7 != new_r.arm7 or orig_r.arm9OverlayTable != new_r.arm9OverlayTable or orig_r.arm7OverlayTable != new_r.arm7OverlayTable:
        print("FAIL ARM7 or overlay table changed")
        return False

    # Expected NitroFS leaves: 176 scra/*.bin + gfx files + 3D texture files
    expected_scra = {f"scra/{p.stem}.bin" for p in (ROOT / "script/ika").glob("*.json")}
    retail = gfx.retail_files()
    expected_gfx = set(gfx.import_all(retail, log=None))
    expected_tex = set(gfx_textures.import_all(retail, log=None))
    expected_leaves = expected_scra | expected_gfx | expected_tex

    changed_leaves = {
        new_r.filenames.filenameOf(fid)
        for fid, data in enumerate(new_r.files)
        if orig_r.files[fid] != data
    }
    extra = sorted(changed_leaves - expected_leaves)
    missing = sorted(expected_leaves - changed_leaves)
    if extra or missing:
        print(f"FAIL NitroFS leaves: extra={extra[:10]} missing={missing[:10]}")
        return False

    # ARM9 romdiff with exact --writes log
    writes = romdiff.load_writes(ROOT / "work/insert/arm9_writes.txt")
    errs, ok = romdiff.check(orig_r.arm9, new_r.arm9, [range(len(orig_r.arm9) - 24, len(new_r.arm9))], writes)
    if errs:
        print("FAIL ARM9 romdiff:", "\n".join(errs[:20]))
        return False

    # Banner romdiff
    b_errs, _ = romdiff.check(orig_r.iconBanner, new_r.iconBanner, [range(0x02, 0x04), range(0x240, 0x840)], [])
    if b_errs:
        print("FAIL banner romdiff:", "\n".join(b_errs[:20]))
        return False

    # Full cartridge romdiff: header (0..0x1FF) and used cartridge body (0x4000..used_sz-1) only; tail must stay 0xFF
    used_sz = struct.unpack_from("<I", new_bytes, 0x80)[0]
    r_errs, _ = romdiff.check(orig_bytes, new_bytes, [range(0x0000, 0x0200), range(0x4000, used_sz)], [])
    if r_errs:
        print("FAIL cartridge romdiff:", "\n".join(r_errs[:20]))
        return False

    print(f"romdiff ok: {len(changed_leaves)} NitroFS leaves ({len(expected_scra)} scra, {len(expected_gfx)} gfx, "
          f"{len(expected_tex)} tex), {ok} ARM9 bytes verified, used=0x{used_sz:X}")
    return True


def check_jp_left():
    print("== jp_left.py on built ARM9 slots and IKA payloads", flush=True)
    arm = ndspy.rom.NintendoDSRom(BUILT.read_bytes()).arm9
    table = struct.unpack_from("<I", arm, 0xB9C)[0] - 0x02000000
    _, block_len, _ = struct.unpack_from("<III", arm, table + 24)
    block_file = table - block_len
    file_slots = []
    for line in (ROOT / "work/insert/arm9_slots.txt").read_text(encoding="utf-8").splitlines():
        slot_h, target_h = line.split()
        target = int(target_h, 16)
        if marker_build.ARENA - 0x02000000 <= target < marker_build.ARENA - 0x02000000 + block_len:
            target = block_file + (target - (marker_build.ARENA - 0x02000000))
        file_slots.append(f"{slot_h} {target:X}")
    slots_file = ROOT / "work/insert/arm9_file_slots.txt"
    slots_file.write_text("\n".join(file_slots) + "\n", encoding="utf-8", newline="\n")

    ok = run("jp_left ARM9", [*PY, str(Path(SCRIPTS) / "jp_left.py"), "work/insert/arm9.bin",
                              "--slots", str(slots_file), "--sjis", "--kanji-runs", "--min", "1", "--dbcs"])
    ok &= run("jp_left IKA", [*PY, str(Path(SCRIPTS) / "jp_left.py"), "work/insert/ika_blob.bin",
                              "--slots", "work/insert/ika_slots.txt", "--sjis", "--kanji-runs", "--min", "1", "--dbcs"])
    return ok


def main():
    ok = run("build English ROM", [*PY, "build.py"])
    if not ok:
        return 1
    ok &= run("one-command check", [*PY, "tools/check.py"])
    ok &= run("boxes.py gate", [*PY, str(Path(SCRIPTS) / "boxes.py"), "work/insert/text.tsv", "docs/boxes.tsv"])
    ok &= check_full_romdiff()
    ok &= check_jp_left()
    ok &= run("cold-boot smoke", [*PY, str(Path(SCRIPTS) / "emu.py"), str(BUILT),
                                  "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"])
    print("phase 7 check:", "ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
