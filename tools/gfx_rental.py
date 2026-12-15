"""Second pass for the rental group: the five video cover logos (Bg/rentalshop_obj_m0{a,b,c,e,f}:c01).

`tools/gfx.py render rental` draws everything in gfx/rental.tsv; this script then repaints the cover art that needs
inpainting (the old lettering is filled from its neighbours, the English title is drawn on top) and writes the five PNGs:
    python -X utf8 tools/gfx.py render rental && python -X utf8 tools/gfx_rental.py
The covers are 80x104 8-bpp cells, so every index below is a plain palette number.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

SRC = ROOT / "work" / "gfx" / "src"
OUT = ROOT / "gfx" / "out" / "rental"
LIL = "LilitaOne-Regular.ttf"
TITAN = "TitanOne-Regular.ttf"
COLS = "id en src clear paper box font xscale ink top rings shadow shoff seal sealshadow keep jp align dy track".split()


def row(**k):
    r = {c: "" for c in COLS}
    r.update(k)
    return r


def hfill(img, rect, margin=0):
    """Fill rect row by row from its left and right neighbours (nearest of the two): keeps horizontal banding."""
    px = img.load()
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        left, right = px[x0 - 1 - margin, y], px[x0 + w + margin, y]
        for x in range(x0, x0 + w):
            px[x, y] = left if x - x0 < w / 2 else right


def vfill(img, rect):
    """Fill rect column by column from the pixels above and below (nearest of the two)."""
    px = img.load()
    x0, y0, w, h = rect
    for x in range(x0, x0 + w):
        top, bottom = px[x, y0 - 1], px[x, y0 + h]
        for y in range(y0, y0 + h):
            px[x, y] = top if y - y0 < h / 2 else bottom


def fit(text, font, limit, sizes, scales=(1.0, 0.9, 0.8, 0.75), cap=99):
    for size in sizes:
        for xs in scales:
            mask, ct, base = gfx.text_mask(text, f"{font}@{size}", xs)
            if mask.width <= limit and base - ct + 1 <= cap:
                return f"{font}@{size}", xs
    raise SystemExit(f"cannot fit {text!r} in {limit}")


def line(img, text, box, font, xs, ink, rings="", top="", shadow="", shoff="0,2", clear="", paper="", dy=0):
    gfx.draw_row(img, row(id="cover", en=text, clear=clear, paper=paper, box=box, font=font, xscale=str(xs), ink=ink,
                          top=top, rings=rings, shadow=shadow, shoff=shoff, dy=str(dy)))


def stack(img, letters, x, y, pitch, ink, rings, font):
    """Vertical lettering: one letter per slot, top to bottom ('' is a gap)."""
    for i, ch in enumerate(letters):
        if ch:
            line(img, ch, f"{x},{y + i * pitch},11,{pitch}", font, 1, ink, rings=rings)


def cover(stem):
    img = Image.open(SRC / f"rentalshop_obj_m0{stem}" / f"Bg__rentalshop_obj_m0{stem}.c01.png")
    return img.copy()


def save(img, stem):
    img.save(OUT / f"Bg__rentalshop_obj_m0{stem}.c01.png")


def merge_sheet():
    """Bg/rentalshop_bg_m: the bare tile sheet (the twelve POW bars the game copies into the map) is imported next to the
    map, and every tile is a sheet consumer, so each tile the map edits must read the same on the sheet."""
    files = gfx.retail_files()
    vm = gfx.View(files, "Bg/rentalshop_bg_m", "m")
    vt = gfx.View(files, "Bg/rentalshop_bg_m", "t")
    pm, pt = OUT / "Bg__rentalshop_bg_m.m.png", OUT / "Bg__rentalshop_bg_m.t.png"
    cm = Image.open(pm).transpose(Image.Transpose.ROTATE_270)
    ct = Image.open(pt).transpose(Image.Transpose.ROTATE_270)
    am, at = cm.load(), ct.load()
    om = vm.image().transpose(Image.Transpose.ROTATE_270).load()
    cols = vt.size[0] // 8
    users = {}
    for c, cx, cy, hf, vf in vm.layout:
        users.setdefault(c.t, []).append((c, cx, cy, hf, vf))
    n = 0
    for t, uses in users.items():
        for c, cx, cy, hf, vf in uses:
            for y in range(8):
                for x in range(8):
                    X, Y = vm._canvas_xy(c, cx, cy, hf, vf, x, y)
                    if am[X, Y] != om[X, Y] and len(uses) == 1:
                        at[t % cols * 8 + x, t // cols * 8 + y] = am[X, Y] & 15
                        n += 1
    ct.transpose(Image.Transpose.ROTATE_90).save(pt)
    print(f"rentalshop_bg_m sheet: {n} map-edited pixels copied")


def pressed_rent(files):
    """RENT: the three states share the upper strip of the lettering (tiles 132-133 and 142-145), which the pressed
    cell (c27) draws 2 px lower than c26 while its lower lettering stays put (the retail button is squashed the same
    way). The pressed lettering is therefore the normal lettering with its rows above -8 moved down 2 px and the two
    rows that end up covered dropped."""
    rows = gfx.read_tsv("rental")
    vn = gfx.View(files, "Bg/rentalshop_obj_s", "c26")
    vp = gfx.View(files, "Bg/rentalshop_obj_s", "c27")
    base_n, base_p = vn.image(), vp.image()
    for r in rows:
        if r["src"] == "Bg/rentalshop_obj_s:c26":
            gfx.draw_row(base_n, dict(r, en=""), vn)
        if r["src"] == "Bg/rentalshop_obj_s:c27":
            gfx.draw_row(base_p, dict(r, en=""), vp)
    path_n, path_p = OUT / "Bg__rentalshop_obj_s.c26.png", OUT / "Bg__rentalshop_obj_s.c27.png"
    normal = Image.open(path_n)
    nx, ny = vn.origin
    px, py = vp.origin
    a, b, c = normal.load(), base_n.load(), base_p.load()
    for y in range(normal.size[1]):
        for x in range(normal.size[0]):
            if a[x, y] == b[x, y]:
                continue
            rx, ry = x - nx, y - ny
            if ry in (-7, -6):
                continue
            ty = ry + 2 if ry <= -8 else ry
            c[px + rx, py + ty] = a[x, y]
    base_p.save(path_p)


def reconcile(files, cells, stem="rentalshop_obj_s"):
    """Pixels two cells demand differently of one shared tile are put back to the plain button in both cells."""
    rows = gfx.read_tsv("rental")
    st, base, views, retail = {}, {}, {}, {}
    for cell in cells:
        v = gfx.View(files, f"Bg/{stem}", f"c{cell:02d}")
        img = v.image()
        retail[cell] = img.transpose(Image.Transpose.ROTATE_270)
        for r in rows:
            if r["src"] == f"Bg/{stem}:c{cell:02d}":
                gfx.draw_row(img, dict(r, en=""), v)
        views[cell] = v
        base[cell] = img.transpose(Image.Transpose.ROTATE_270)
        st[cell] = Image.open(OUT / f"Bg__{stem}.c{cell:02d}.png").transpose(Image.Transpose.ROTATE_270)
    for _ in range(4):
        seen, fixes = {}, []
        for cell in cells:
            v = views[cell]
            px = st[cell].load()
            W, H = st[cell].size
            v.demands([[px[x, y] for x in range(W)] for y in range(H)])
            for c, cx, cy, hf, vf in v.layout:
                for t2, c2, d2, cell2 in seen.get(c.t, []):
                    for i, (a, b) in enumerate(zip(c.demand, d2)):
                        if a is not None and b is not None and a != b:
                            fixes.append((cell, v._canvas_xy(c, cx, cy, hf, vf, i % c.w, i // c.w)))
                            fixes.append((cell2, v._canvas_xy(c2[0], c2[1], c2[2], c2[3], c2[4], i % c.w, i // c.w)))
                seen.setdefault(c.t, []).append((c.t, (c, cx, cy, hf, vf), list(c.demand), cell))
        if not fixes:
            break
        for cell, xy in fixes:
            if _ == 3:  # still clashing: leave the retail pixel in every cell
                st[cell].putpixel(xy, retail[cell].getpixel(xy))
            else:
                st[cell].putpixel(xy, base[cell].getpixel(xy))
    for cell in cells:
        st[cell].transpose(Image.Transpose.ROTATE_90).save(OUT / f"Bg__{stem}.c{cell:02d}.png")


def clean_buttons():
    """Bg/rentalshop_obj_s c23-c34 are the shop buttons: the pill (last four OBJs) is shared by every label and state,
    so an English pixel that would land in it is returned to the original (see tools/gfx_shops.py)."""
    import gfx_shops
    files = gfx.retail_files()
    pressed_rent(files)
    total = 0
    for cell in range(23, 35):
        path = OUT / f"Bg__rentalshop_obj_s.c{cell:02d}.png"
        view = gfx.View(files, "Bg/rentalshop_obj_s", f"c{cell:02d}")
        img, n = gfx_shops.clean(view, Image.open(path))
        img.save(path)
        total += n
    reconcile(files, (26, 27, 28))
    print(f"rentalshop_obj_s buttons: {total} pixels returned to the shared pill")


def main():
    merge_sheet()
    clean_buttons()
    OUT.mkdir(parents=True, exist_ok=True)
    # a: Tsunbuster -- the metal band keeps its burst, the red lettering is replaced on a black plate
    im = cover("a")
    f, xs = fit("Tsunbuster", TITAN, 58, range(16, 9, -1), cap=13)
    line(im, "Tsunbuster", "8,43,64,17", f, xs, "19", rings="143,81", top="24,19", clear="8,42,64,19", paper="96", dy=0)
    f, xs = fit("SQUADRON", "LiberationSans-Bold.ttf", 38, [9, 8], scales=(1.0, 0.9, 0.8, 0.75), cap=7)
    line(im, "SQUADRON", "21,33,38,8", f, xs, "24", clear="21,33,38,8", paper="96")
    save(im, "a")
    # b: Ace Is an / Ojousama on the court
    im = cover("b")
    vfill(im, (9, 12, 66, 42))
    for text, y in (("Ace Is an", 13), ("Ojousama", 31)):
        f, xs = fit(text, TITAN, 56, range(17, 9, -1), cap=14)
        line(im, text, f"9,{y},64,18", f, xs, "143", rings="8,1", shadow="76", shoff="0,2")
    save(im, "b")
    # c: Afternoon / Ojousama as two stacked columns on the white strip
    im = cover("c")
    gfx_clear = row(id="c", clear="47,2,25,98", paper="143")
    gfx.draw_row(im, gfx_clear)
    stack(im, list("AFTERNOON"), 48, 5, 10, "4", "7", f"{LIL}@10")
    stack(im, list("OJOUSAMA"), 60, 10, 10, "4", "7", f"{LIL}@10")
    save(im, "c")
    # e: Ojousama? / Maid Squad over the heart (the romaji line under it is Latin and stays)
    im = cover("e")
    hfill(im, (9, 40, 64, 31), margin=0)
    f, xs = fit("Ojousama?", LIL, 54, range(11, 7, -1), cap=9)
    line(im, "Ojousama?", "12,41,56,12", f, xs, "30", rings="143", top="45,30")
    f, xs = fit("Maid Squad", TITAN, 60, range(16, 9, -1), cap=13)
    line(im, "Maid Squad", "9,54,64,17", f, xs, "30", rings="143", top="45,30", shadow="107", shoff="0,1")
    save(im, "e")
    # f: A Most / Mystic / Legend as three stacked columns in the gold frame
    im = cover("f")
    hfill(im, (24, 19, 34, 54), margin=1)
    stack(im, ["A", "", "M", "O", "S", "T"], 25, 21, 9, "121", "4", f"{LIL}@10")
    stack(im, list("MYSTIC"), 36, 21, 9, "35", "4", f"{LIL}@10")
    stack(im, list("LEGEND"), 47, 21, 9, "121", "4", f"{LIL}@10")
    save(im, "f")
    print("rental covers written to", OUT)


if __name__ == "__main__":
    main()
