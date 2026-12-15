"""gfx.py render for the maps group, which needs two things gfx/maps.tsv can't say on its own:

  python -X utf8 tools/gfx_maps.py render maps    # replaces `tools/gfx.py render maps`

1. An extra TSV column `mode` for button plates whose lettering shares tiles with the plate art (no separate button
   OBJ for `paper under:N`): `row` repaints each cleared pixel from the nearest pixel outside the clear rect on its row
   (left half from the left, right half from the right, skipping transparent pixels and the plate's rim colour
   `rim`, a colour number in the `keep` column is not used for this), so the plate's gradient survives.
2. The painted scene backgrounds (map2 gate plate, map1 Tachibana storefront, the MAP heading's kana gloss) which are
   8bpp antialiased art: they are painted over the rendered PNGs after the TSV rows (see paint_* below).
Run `tools/gfx.py extract` for Bg/map1_bg_s1 Bg/map1_bg_s01_4 Bg/map2_bg_s01 first (it fills work/gfx/src).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
from gfx_locations import Canvas, text_layer  # noqa: E402

SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/maps"
_orig_draw_row = gfx.draw_row


def _row_fill(img, rects, allowed):
    """allowed: set of colour numbers a source pixel may have (None: any but transparent and rim colour 2)."""
    W, H = img.size
    px = img.load()

    def ok(v):
        return v and ((v & 15) in allowed if allowed else (v & 15) != 2)

    for x0, y0, w, h in rects:
        for y in range(y0, y0 + h):
            left = right = None
            for x in range(x0 - 1, -1, -1):
                v = px[x, y]
                if ok(v):
                    left = v
                    break
            for x in range(x0 + w, W):
                v = px[x, y]
                if ok(v):
                    right = v
                    break
            for x in range(x0, x0 + w):
                src = left if (x - x0 < w / 2 and left is not None) or right is None else right
                if src is not None and 0 <= x < W:
                    px[x, y] = src


def draw_row(img, row, view=None):
    mode = (row.get("mode") or "").strip()
    if mode.split("=")[0] == "row":
        origin = view.origin if view is not None else (0, 0)
        allowed = {int(c, 16) for c in mode.partition("=")[2]}
        _row_fill(img, gfx.rects(row["clear"], origin), allowed)
        row = dict(row, clear="")
    return _orig_draw_row(img, row, view)


gfx.draw_row = draw_row


# ---------------------------------------------------------------- painted scenes
def fix_palettes(cv, orig):
    """4bpp BG maps give each 8x8 tile one palette: put every painted pixel into its tile's palette (the most common
    palette of the tile's retail pixels) at the nearest colour 1..15."""
    changed = cv.idx != orig
    for by in range(0, cv.H, 8):
        for bx in range(0, cv.W, 8):
            if not changed[by:by + 8, bx:bx + 8].any():
                continue
            blk = orig[by:by + 8, bx:bx + 8]
            pals = (blk[(blk & 15) != 0] >> 4)
            pal = int(np.bincount(pals).argmax()) if pals.size else 0
            cand = np.array([pal * 16 + k for k in range(1, 16)])
            crgb = cv.pal[cand]
            for y in range(by, by + 8):
                for x in range(bx, bx + 8):
                    if changed[y, x]:
                        d = ((crgb - cv.pal[cv.idx[y, x]]) ** 2).sum(1)
                        cv.idx[y, x] = cand[d.argmin()]


def paint_map1_bg_s1(path):
    """MAP heading: remove the katakana gloss (マップ) under the P and leave the Latin logo."""
    cv = Canvas(path)
    orig = cv.idx.copy()
    rgb = cv.rgb().astype(int)
    bright = (rgb[..., 0] >= 250) & (rgb[..., 1] >= 235)
    mask = np.zeros(bright.shape, bool)
    mask[25:42, 147:190] = True
    cv.inpaint(mask & ~bright, ok=bright & mask)
    # the page is white above a diagonal (165,45)-(192,28.7) and cream below it: no speckle on either side
    white, cream = cv.nearest((255, 255, 255)), cv.nearest((255, 247, 165))
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    above = yy < 45 - (xx - 165) * 0.6
    cv.idx[mask & above & ~bright] = white
    inside = mask & (cv.rgb()[..., 0] >= 250) & (cv.rgb()[..., 1] >= 235)
    cv.idx[inside & above] = white
    cv.idx[inside & ~above] = cream
    fix_palettes(cv, orig)
    cv.save(path.name, path.parent)


def paint_map1_bg_s01_4(path):
    """Tachibana storefront seen from the town map (60% scale of Bg/bg_031): the two signs."""
    cv = Canvas(path)
    cv.erase((92, 55, 34, 7), lambda p: (p[..., 1] < 170) & (p[..., 0] < 170), grow=1)
    cv.erase((100, 63, 44, 10), lambda p: p[..., 1] < 150)
    cv.erase((80, 66, 9, 8), lambda p: (p[..., 1] < 150) & (p[..., 0] < 150))
    cv.erase((93, 65, 8, 8), lambda p: (p[..., 1] < 150) & (p[..., 0] < 150))
    cv.erase((103, 110, 44, 10), lambda p: p[..., 1] < 150)
    size = (cv.W, cv.H)
    sub, _ = text_layer(size, "VIDEO RENTAL", "LiberationSans-Bold.ttf", 5, (93, 55, 36, 6), xscale=0.8)
    cv.paint(sub, (60, 54, 44), gain=1.3)
    t1, _ = text_layer(size, "Tachibana", "LilitaOne-Regular.ttf", 9, (102, 63, 42, 9), xscale=0.8)
    cv.paint(t1, (176, 22, 32), gain=1.5)
    t2, _ = text_layer(size, "Tachibana", "LilitaOne-Regular.ttf", 8, (104, 110, 42, 9), xscale=0.8)
    cv.paint(t2, (165, 36, 46), gain=1.4)
    cv.save(path.name, path.parent)


GLYPH3 = {
    "A": ("010", "101", "111", "101", "101"), "H": ("101", "101", "111", "101", "101"),
    "K": ("101", "110", "100", "110", "101"), "O": ("010", "101", "101", "101", "010"),
    "U": ("101", "101", "101", "101", "111"),
}


def paint_map2_bg_s01(path):
    """Academy gate plate (8 px wide here): HAKUO in 3x5 capitals turned 90 degrees clockwise."""
    cv = Canvas(path)
    cv.erase((32, 91, 6, 25), lambda p: p.sum(-1) > 215, grow=0)
    ink = cv.nearest((240, 224, 214))
    y = 91 + (25 - 19) // 2
    for ch in "HAKUO":
        for r, row in enumerate(GLYPH3[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    cv.idx[y + c, 36 - r] = ink
        y += 4
    cv.save(path.name, path.parent)


def main(argv):
    if len(argv) < 2 or argv[0] != "render":
        print(__doc__)
        return 1
    files = gfx.retail_files()
    for group in argv[1:]:
        gfx.render(files, group)
        print(f"rendered {group}")
        if group == "maps":
            paint_map1_bg_s1(OUT / "Bg__map1_bg_s1.m.png")
            paint_map1_bg_s01_4(OUT / "Bg__map1_bg_s01_4.m.png")
            paint_map2_bg_s01(OUT / "Bg__map2_bg_s01.m.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
