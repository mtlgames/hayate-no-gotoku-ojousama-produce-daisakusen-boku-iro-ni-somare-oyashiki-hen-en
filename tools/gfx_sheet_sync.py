"""Copy edited map tiles into a BG's bare tile sheet view, keeping the sheet's own edits elsewhere.

    python -X utf8 tools/gfx_sheet_sync.py GROUP ASSET [MAPVIEW]   e.g. status Bg/status_bg_m
    python -X utf8 tools/gfx_sheet_sync.py shops Bg/shop_bg_s1 m=Bg/shop_bg_s3   (a borrowed map; run per map)

Some BGs are imported both as their map (`ASSET:m`) and as their bare tile sheet (`ASSET:t`, listed in
gfx.SHEET_TOO because the game patches unmapped tiles such as the TYPE badges into the map at run time).
Both views share tiles, so after re-rendering the map (`gfx.py render` / `gfx_produce.py render`) restore the
sheet from git and run this: every map cell whose pixels differ from the retail map is written into the
sheet at its tile (flips undone); tiles some other cell still shows unchanged are left as retail. Then
`gfx.py import --group GROUP` must pass its re-decode check. Same logic as gfx_today_room.mirror_map_tiles.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
from check_rom import ROOT  # noqa: E402


def main():
    group, key = sys.argv[1], sys.argv[2]
    mview = sys.argv[3] if len(sys.argv) > 3 else "m"
    stem = key.replace("/", "__")
    mname = gfx.png_name(f"{key}:{mview}")
    out = ROOT / "gfx/out" / group
    files = gfx.retail_files()
    vt, vm = gfx.View(files, key, "t"), gfx.View(files, key, mview)
    rot = Image.Transpose
    sheet = Image.open(out / f"{stem}.t.png")
    mapimg = Image.open(out / mname)
    # The retail map, upright like the rendered PNGs.
    scratch = ROOT / "work/gfx/sync" / stem
    scratch.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/gfx.py"), "extract", key,
                    "--out", str(scratch)], check=True, capture_output=True)
    retail = Image.open(scratch / mname)
    # The bare sheet is drawn with palette 0: keep only the colour nibble of map pixels (palette*16+colour).
    nibble = sheet.getextrema()[1] < 16
    pos = {c.t: (x, y) for c, x, y, _, _ in vt.layout}
    ms, ss, rs = (im.transpose(rot.ROTATE_270) for im in (mapimg, sheet, retail))
    kept = {c.t for c, x, y, _, _ in vm.layout
            if ms.crop((x, y, x + 8, y + 8)).tobytes() == rs.crop((x, y, x + 8, y + 8)).tobytes()}
    done = set()
    for c, x, y, hf, vf in vm.layout:
        blk = ms.crop((x, y, x + 8, y + 8))
        if blk.tobytes() == rs.crop((x, y, x + 8, y + 8)).tobytes() or c.t in done or c.t in kept:
            continue
        done.add(c.t)
        if hf:
            blk = blk.transpose(rot.FLIP_LEFT_RIGHT)
        if vf:
            blk = blk.transpose(rot.FLIP_TOP_BOTTOM)
        if nibble:
            blk = blk.point(lambda v: v & 15)
        ss.paste(blk, pos[c.t])
    sheet.paste(ss.transpose(rot.ROTATE_90))
    sheet.save(out / f"{stem}.t.png")
    print(f"{key}: {len(done)} edited map tiles written into the sheet")


if __name__ == "__main__":
    main()
