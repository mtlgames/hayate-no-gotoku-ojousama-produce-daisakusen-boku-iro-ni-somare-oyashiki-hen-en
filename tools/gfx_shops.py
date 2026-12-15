"""Second pass for the shops group: keep Bg/shop_obj_s from growing.

`tools/gfx.py render shops` draws every row of gfx/shops.tsv; this script then looks at each button cell, where the pill
(the last four OBJs) is one set of tiles shared by every label and every state. Any English pixel that would have to be
written into those shared pill tiles (a pixel outside the original lettering's own OBJs whose colour differs from the
pill's) is put back to the original pixel, so the importer writes text only into tiles the label owns and adds no tiles:
    python -X utf8 tools/gfx.py render shops && python -X utf8 tools/gfx_shops.py
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

STEM = "shop_obj_s"
BUTTON_CELLS = range(23, 38)  # BACK BUY NO YES OK, three states each; OBJs 0-3 are the lettering, 4-7 the shared pill


def lettering_opaque(view, ntext):
    """Canvas (storage) positions where one of the first ntext OBJs has a pixel, and where a later OBJ has one."""
    mask = 15 if view.prime.bpp == 4 else 255
    text, low = set(), set()
    for k, (c, cx, cy, hf, vf) in enumerate(view.layout):
        for i, (p, _) in enumerate(view.prime.positions(c.t, c.w, c.h, True)):
            xy = view._canvas_xy(c, cx, cy, hf, vf, i % c.w, i // c.w)
            if view.prime.px[p] & mask:
                (text if k < ntext else low).add(xy)
    return text, low


def clean(view, new, ntext=4):
    """Return (image, number of pixels restored)."""
    orig = view.image()
    text, low = lettering_opaque(view, ntext)
    st_new = new.transpose(Image.Transpose.ROTATE_270)
    st_old = orig.transpose(Image.Transpose.ROTATE_270)
    pn, po = st_new.load(), st_old.load()
    m = 15 if view.prime.bpp == 4 else 255
    n = 0
    for (x, y) in low - text:
        a, b = pn[x, y], po[x, y]
        if a != b and (a & m) and (a & m) != (b & m):
            pn[x, y] = b
            n += 1
    return st_new.transpose(Image.Transpose.ROTATE_90), n


def main():
    files = gfx.retail_files()
    total = 0
    for cell in BUTTON_CELLS:
        name = f"Bg__{STEM}.c{cell:02d}.png"
        path = ROOT / "gfx" / "out" / "shops" / name
        if not path.exists():
            continue
        key, vid = gfx.split_id(f"Bg/{STEM}:c{cell:02d}")
        view = gfx.View(files, key, vid)
        img, n = clean(view, Image.open(path))
        img.save(path)
        total += n
        print(f"c{cell:02d}: {n} pixels returned to the shared pill")
    print("total", total)


if __name__ == "__main__":
    main()
