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


def main():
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
