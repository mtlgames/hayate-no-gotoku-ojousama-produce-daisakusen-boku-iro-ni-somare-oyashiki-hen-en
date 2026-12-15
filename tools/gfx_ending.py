"""The ending curtain (Bg/end_bg2) for the ending group:
    python -X utf8 tools/gfx.py render ending && python -X utf8 tools/gfx_ending.py
(`render` only clears gfx/out/ending/ because gfx/ending.tsv has no live rows; this script then writes the PNGs.)

The retail curtain panels carry おしまい split over two maps: end_bg2_l has おし and end_bg2_r has まい, each in two
copies (rows 0-255 and 256-511). The English is "The" / "End".
The yellow lives in map tiles that use palette 12 (the stripes around them use palette 11, which has no yellow), so
the letters stay inside that block of tiles. The game shows this layer stretched and resampled, so 1 px features
break up: the letters are bold, widely spaced, with a 2 px rim and no tiny counters. Only the 8x8 tiles that held old
letters or hold new ones are redrawn (the stripes there come from the old art, column by column); every other tile
keeps its retail pixels so shared tiles stay shared and as few new tiles as possible are needed.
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
OLD = tuple(range(193, 195)) + tuple(range(197, 207))      # the old letters and their rim
INK, TOP, RIM = 204, (206,), 197       # yellow, its highlight row, the dark rim
RIMW = 2
TRACK = 4                              # extra px between letters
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


def layout(text, size):
    """([(x offset, letter L image at SS)], width, height) of the word at this size, letters TRACK px apart."""
    font = ImageFont.truetype(str(FONT), size * SS)
    x = 0.0
    items = []
    top = bottom = None
    for ch in text:
        box = font.getbbox(ch)
        items.append((x - box[0] / SS, ch, box))
        x += (box[2] - box[0]) / SS + TRACK
        top = box[1] if top is None else min(top, box[1])
        bottom = box[3] if bottom is None else max(bottom, box[3])
    return font, items, x - TRACK, (bottom - top) / SS, top


def fit_size(words, w, h):
    for size in range(80, 8, -1):
        ok = True
        for t in words:
            _, _, ww, hh, _ = layout(t, size)
            ok &= ww <= w and hh <= h
        if ok:
            return size
    raise SystemExit("no size fits")


def mask(text, size, w, h, cx, cy):
    font, items, ww, hh, top = layout(text, size)
    big = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(big)
    for x, ch, box in items:
        d.text((int((cx - ww / 2) * SS + x * SS), int((cy - hh / 2) * SS - top)), ch, font=font, fill=255)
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
    pad = MARGIN + RIMW
    size = fit_size(WORDS.values(), min(b[2] - b[0] for p in pages.values() for b in p) - 2 * pad,
                    min(b[3] - b[1] for p in pages.values() for b in p) - 2 * pad)
    for side, word in WORDS.items():
        name = f"Bg__end_bg2.m=Bg__end_bg2_{side}.png"
        im = Image.open(SRC / name)
        a = np.array(im)
        h, w = a.shape
        for k, lo in enumerate((0, 256)):
            x0, y0, x1, y1 = pages[side][k]
            old = a[lo:lo + 256].copy()
            page = a[lo:lo + 256]
            m = mask(word, size, w, 256, (x0 + x1) / 2, (y0 + y1) / 2)
            new = np.zeros((256, w), np.uint8)
            layers = gfx.lettering((w, 256), m, (0, 0), INK, TOP, (RIM,) * RIMW, None)
            for colour, lm in layers:
                new[np.array(lm) > 0] = colour
            outside = new > 0
            outside[y0:y1, x0:x1] = False
            if outside.any():
                raise SystemExit(f"{name} copy {k}: letters leave the palette-12 block")
            footprint = np.isin(old, OLD)
            footprint[:, :x0] = False
            footprint[:, x1:] = False
            footprint[:y0] = False
            footprint[y1:] = False
            touched = footprint | (new > 0)
            fill = np.array(stripes(old[y0:y1, x0:x1]))
            for ty in range(y0 // 8, y1 // 8):
                for tx in range(x0 // 8, x1 // 8):
                    sl = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
                    if touched[sl].any():
                        page[sl] = fill[tx * 8 - x0:tx * 8 - x0 + 8][None, :]
                        nz = new[sl] > 0
                        page[sl][nz] = new[sl][nz]
            print(f"{name} copy {k}: block {x0},{y0}-{x1},{y1}; {word!r} size {size}")
        out = Image.fromarray(a, "P")
        out.putpalette(im.getpalette())
        out.save(OUT / name)


if __name__ == "__main__":
    main()
