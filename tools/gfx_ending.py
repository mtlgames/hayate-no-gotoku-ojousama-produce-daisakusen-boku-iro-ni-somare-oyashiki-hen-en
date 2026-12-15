"""The ending curtain (Bg/end_bg2) for the ending group:
    python -X utf8 tools/gfx.py render ending && python -X utf8 tools/gfx_ending.py
(`render` only clears gfx/out/ending/ because gfx/ending.tsv has no live rows; this script then writes the PNGs.)

The retail curtain panels carry おしまい split over two maps: end_bg2_l has おし and end_bg2_r has まい, each in two
copies (rows 0-255 and 256-511, the second sits a few px to the right). The English is "The" / "End".
The yellow lives in map tiles that use palette 12 (the curtain stripes around them use palette 11, which has no
yellow), so the letters stay inside that block of tiles: it is cleared to the curtain stripes (their palette-12
shades, taken column by column from the old art), then the new letters are drawn in the same yellow with a thin
dark rim, centred in the block. Both words use one size.
Reads work/gfx/src/end_bg2/ (python tools/gfx.py extract Bg/end_bg2); writes gfx/out/ending/."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

SRC = ROOT / "work" / "gfx" / "src" / "end_bg2"
OUT = ROOT / "gfx" / "out" / "ending"
FONT = ROOT / "fonts" / "LilitaOne-Regular.ttf"
SS = 4
WORDS = {"l": "The", "r": "End"}
STRIPES = (195, 196, 207)              # the curtain's own shades inside the palette-12 tiles
INK, TOP, RIM = 204, (206,), 197       # yellow, its highlight row, the dark rim
MARGIN = 2


def block(page):
    """x0,y0,x1,y1 (exclusive) of the palette-12 tiles of a 256-row page."""
    tiles = []
    for ty in range(page.shape[0] // 8):
        for tx in range(page.shape[1] // 8):
            t = page[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            nz = t[t > 0]
            if len(nz) and (nz >> 4).max() == 12:
                tiles.append((tx, ty))
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    return min(xs) * 8, min(ys) * 8, (max(xs) + 1) * 8, (max(ys) + 1) * 8


def fit_size(words, w, h):
    size = 80
    while size > 8:
        font = ImageFont.truetype(str(FONT), size * SS)
        if all((b[2] - b[0]) / SS <= w and (b[3] - b[1]) / SS <= h for b in (font.getbbox(t) for t in words)):
            return size
        size -= 1
    raise SystemExit("no size fits")


def mask(text, size, w, h, cx, cy):
    font = ImageFont.truetype(str(FONT), size * SS)
    box = font.getbbox(text)
    big = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(big).text((int(cx * SS - (box[0] + box[2]) / 2), int(cy * SS - (box[1] + box[3]) / 2)), text,
                             font=font, fill=255)
    return big.resize((w, h), Image.Resampling.BOX).point(lambda v: 255 if v > 127 else 0)


def stripes(region):
    """Per column the most common curtain shade of the old art, gaps filled from the neighbour."""
    cols = []
    for x in range(region.shape[1]):
        v = region[:, x]
        v = v[np.isin(v, STRIPES)]
        cols.append(int(np.bincount(v).argmax()) if len(v) else None)
    for x in range(len(cols)):
        if cols[x] is None:
            cols[x] = next((c for c in cols[x:] if c is not None), None) or next(c for c in reversed(cols[:x]) if c)
    return cols


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pages = {}
    for side in WORDS:
        a = np.array(Image.open(SRC / f"Bg__end_bg2.m=Bg__end_bg2_{side}.png"))
        pages[side] = [block(a[lo:lo + 256]) for lo in (0, 256)]
    size = fit_size(WORDS.values(), min(b[2] - b[0] for p in pages.values() for b in p) - 2 * MARGIN,
                    min(b[3] - b[1] for p in pages.values() for b in p) - 2 * MARGIN)
    for side, word in WORDS.items():
        name = f"Bg__end_bg2.m=Bg__end_bg2_{side}.png"
        im = Image.open(SRC / name)
        a = np.array(im)
        h, w = a.shape
        for k, lo in enumerate((0, 256)):
            x0, y0, x1, y1 = pages[side][k]
            page = a[lo:lo + 256]
            page[y0:y1, x0:x1] = np.array(stripes(page[y0:y1, x0:x1]))[None, :]
            m = mask(word, size, w, 256, (x0 + x1) / 2, (y0 + y1) / 2)
            for colour, lm in gfx.lettering((w, 256), m, (0, 0), INK, TOP, (RIM,), None):
                sel = np.array(lm) > 0
                outside = sel.copy()
                outside[y0:y1, x0:x1] = False
                if outside.any():
                    raise SystemExit(f"{name} copy {k}: letters leave the palette-12 block")
                page[sel] = colour
            print(f"{name} copy {k}: block {x0},{y0}-{x1},{y1}; {word!r} size {size}")
        out = Image.fromarray(a, "P")
        out.putpalette(im.getpalette())
        out.save(OUT / name)


if __name__ == "__main__":
    main()
