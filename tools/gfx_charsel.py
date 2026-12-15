"""Second pass for the charsel group (and helpers the save / today_room passes share).

`tools/gfx.py render charsel` draws the button, plate and type-badge rows from gfx/charsel.tsv; this script then does the
BG/heading art that needs inpainting (headings that sit across a bar's edge, the katakana reading under a logo):
    python -X utf8 tools/gfx.py render charsel && python -X utf8 tools/gfx_charsel.py
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

COLS = "id en src clear paper box font xscale ink top rings shadow shoff seal sealshadow keep jp align dy track".split()


def row(**k):
    r = {c: "" for c in COLS}
    r.update(k)
    return r


def load(group, name):
    path = ROOT / "gfx" / "out" / group / name
    return path, Image.open(path)


def clear_flat(img, rect, value):
    px = img.load()
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            px[x, y] = value


def vfill(img, rect, edge=None, line=None, empty=(0,), safe=False):
    """Remove a label that sits across the top edge of a bar: inside rect, rows above the bar's edge copy the row above
    the rect, rows from the edge down copy the row below it. The edge is interpolated between the bar's top at the
    columns just left and right of the rect (first non-transparent row there), or given as (y_left, y_right)."""
    px = img.load()
    x0, y0, w, h = rect
    y1 = y0 + h

    def top(x):
        for y in range(y0, y1):
            if px[x, y] not in empty:
                return y
        return None
    if edge is None:
        a, b = top(x0 - 1), top(x0 + w)
        edge = (a if a is not None else y1, b if b is not None else y1)
    src = [(px[x, y0 - 1], px[x, y1]) for x in range(x0, x0 + w)]
    pal = img.getpalette()
    blocks = {(x, y): px[x, y] >> 4 for y in range(y0, y1) for x in range(x0, x0 + w)}

    def put(x, y, v):
        # a tile has one palette block: carry the colour over by value (nearest colour of the tile's own block)
        if safe and v and v >> 4 != blocks[(x, y)]:
            v = nearest(pal, tuple(pal[v * 3:v * 3 + 3]), blocks[(x, y)])
        px[x, y] = v
    for i, x in enumerate(range(x0, x0 + w)):
        e = edge[0] + (edge[1] - edge[0]) * (i + 0.5) / w
        for y in range(y0, y1):
            put(x, y, src[i][0] if y < e else src[i][1])
            if line is not None and e - 2 <= y < e:
                put(x, y, line)      # the bar's own outline, redrawn across the cleared span


def nearest(pal, rgb, p):
    """Index in palette block p (16 colours) nearest to rgb; p=None searches all 256 (8bpp art)."""
    if p is None:
        return min(range(1, 256), key=lambda c: sum((pal[c * 3 + i] - rgb[i]) ** 2 for i in range(3)))
    best = min(range(16), key=lambda c: sum((pal[(p * 16 + c) * 3 + i] - rgb[i]) ** 2 for i in range(3)))
    return p * 16 + best


def rgb_text(img, en, box, font, ink, rings=(), shadow=None, shoff=(0, 2), xscale=1.0, align="c", eight=False):
    """Draw outlined text on a 4bpp BG whose tiles each have their own palette block: colours are given as RGB and
    each pixel takes the nearest colour of the block of the tile it lands on."""
    pal = img.getpalette()
    px = img.load()
    bx, by, bw, bh = box
    mask, cap_top, base = gfx.text_mask(en, font, xscale)
    if mask.width + 2 * len(rings) > bw:
        raise gfx.GfxError("%r is %d px wide plus rings, box %d" % (en, mask.width, bw))
    x0 = bx + {"l": len(rings), "r": bw - mask.width - len(rings)}.get(align, (bw - mask.width) // 2)
    y0 = by + (bh - (base - cap_top)) // 2 - cap_top
    layers = gfx.lettering(img.size, mask, (x0, y0), 1, (), [10 + i for i in range(len(rings))],
                           3 if shadow else None, shoff)
    rgbs = {1: ink, 3: shadow}
    for i, r in enumerate(rings):
        rgbs[10 + i] = r
    blocks = {}
    for colour, m in layers:
        mp = m.load()
        for y in range(img.height):
            for x in range(img.width):
                if mp[x, y]:
                    if (x, y) not in blocks:
                        blocks[(x, y)] = None if eight else px[x, y] >> 4
                    px[x, y] = nearest(pal, rgbs[colour], blocks[(x, y)])


def fill_rgb(img, rect, rgb, eight=False):
    """Flood a rect with one RGB colour, each pixel in the palette block of its own tile (any colour for 8bpp)."""
    pal = img.getpalette()
    px = img.load()
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            px[x, y] = nearest(pal, rgb, None if eight else px[x, y] >> 4)


def text(img, **k):
    gfx.draw_row(img, row(id=k.get("id", "t"), **{a: b for a, b in k.items() if a != "id"}))


def whiten(img, rect, mapping, keep_edge=False, glow=()):
    """Inside rect, map every colour in `mapping` (dict old->new) ; used to erase kana that merged into a logo ring."""
    px = img.load()
    orig = img.copy().load()
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            v = orig[x, y]
            if v in glow or v == 0:
                continue
            px[x, y] = mapping(v)


def main():
    # ---- profile plate (top screen): heading and the three field labels
    path, img = load("charsel", "Bg__charasel_obj_m.c11.png")
    vfill(img, (8, 2, 80, 18), line=102)
    text(img, en="Profile", box="12,3,72,15", font="LilitaOne-Regular.ttf@17", ink="111", rings="102", shadow="99",
         shoff="0,2")
    for rect in ((0, 24, 24, 14), (43, 24, 19, 14), (62, 24, 20, 14), (129, 24, 24, 14)):
        clear_flat(img, rect, 111)
    for en, box, ink in (("Age", "1,25,22,12", "102"), ("yrs", "44,25,17,12", "99"), ("Ht.", "63,25,18,12", "102"),
                         ("Wt.", "131,25,20,12", "102")):
        text(img, en=en, box=box, font="LiberationSans-Bold.ttf@10", ink=ink, align="l")
    img.save(path)
    # ---- CHARACTER SELECT logo: the katakana reading is erased into the logo's white ring; "Name" label
    for name in ("Bg__charasel_bg2_s.m.png", "Bg__charasel_bg3_s.m.png"):
        path, img = load("charsel", name)
        for rect in ((72, 21, 62, 10), (96, 29, 38, 11)):
            whiten(img, rect, lambda v: 15, glow=(1, 2, 3))
        vfill(img, (12, 136, 36, 20))
        text(img, en="Name", box="14,138,34,12", font="LilitaOne-Regular.ttf@12", ink="15", rings="7", shadow="2",
             shoff="0,2")
        img.save(path)


if __name__ == "__main__":
    main()
