"""The ending curtain (Bg/end_bg2) for the ending group:
    python -X utf8 tools/gfx.py render ending && python -X utf8 tools/gfx_ending.py
(`render` only clears gfx/out/ending/ because gfx/ending.tsv has no live rows; this script then writes the PNGs.)

How the picture is really laid out (found from a VRAM dump at the ending): end_bg2_l/_r.NSCR hold 1536 entries that the
game copies raw into a 512x256 text BG, so the screen shows them as 32-entry rows: 32x24 tiles = one 256x192 screen
(top screen l, bottom screen r), the second 768 entries are blank. gfx.py decodes the same entries as 64 per row, so
its "upright" PNG shows the screen split into two interleaved copies (even and odd tile rows) and, at 2x, squeezed.
This script therefore draws on the real screen (native 256x192, the text runs top to bottom, glyph tops to the
right), then cuts it back into gfx.py's view layout: native tile (tx,ty) is entry k = ty*32+tx, which gfx.py shows at
map row k//64, column k%64; the PNG is that map rotated 90 deg.

The yellow lives in tiles that use palette 12 (the stripes around them use palette 11, which has no yellow), so the
letters stay inside that block. The word is "The" on l and "End" on r. Only the 8x8 tiles that held old letters or
hold new ones are redrawn (stripes there from the old art, row by row; the stripes are horizontal on the screen).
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
RIMW = 1
TRACK = 2                              # extra px between letters
MARGIN = 1


def to_native(png):
    """Upright view (192x512) -> screen (384x256 index image; rows 192.. are the blank second half)."""
    m = np.rot90(png, -1)                                  # map space: 192 rows x 512 cols, 64x24 tiles
    n = np.zeros((384, 256), np.uint8)
    for ty in range(48):
        for tx in range(32):
            k = ty * 32 + tx
            r, c = k // 64, k % 64
            n[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = m[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
    return n


def to_view(n):
    m = np.zeros((192, 512), np.uint8)
    for ty in range(48):
        for tx in range(32):
            k = ty * 32 + tx
            r, c = k // 64, k % 64
            m[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = n[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
    return np.rot90(m)


def block(n):
    """x0,y0,x1,y1 (exclusive, px) of the palette-12 tiles of the screen."""
    tiles = []
    for ty in range(24):
        for tx in range(32):
            t = n[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            nz = t[t > 0]
            if len(nz) and (nz >> 4).max() == 12:
                tiles.append((tx, ty))
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    return min(xs) * 8, min(ys) * 8, (max(xs) + 1) * 8, (max(ys) + 1) * 8


def layout(text, size):
    font = ImageFont.truetype(str(FONT), size * SS)
    x = 0.0
    items = []
    top = bottom = None
    for ch in text:
        box = font.getbbox(ch)
        items.append((x - box[0] / SS, ch))
        x += (box[2] - box[0]) / SS + TRACK
        top = box[1] if top is None else min(top, box[1])
        bottom = box[3] if bottom is None else max(bottom, box[3])
    return font, items, x - TRACK, (bottom - top) / SS, top


def fit_size(words, w, h):
    for size in range(120, 8, -1):
        if all(layout(t, size)[2] <= w and layout(t, size)[3] <= h for t in words):
            return size
    raise SystemExit("no size fits")


def upright_mask(text, size, w, h):
    """L mask (w x h) of the word centred, upright (reads left to right)."""
    font, items, ww, hh, top = layout(text, size)
    big = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(big)
    for x, ch in items:
        d.text((int(((w - ww) / 2 + x) * SS), int(((h - hh) / 2) * SS - top)), ch, font=font, fill=255)
    return big.resize((w, h), Image.Resampling.BOX).point(lambda v: 255 if v > 127 else 0)


def stripes(rows):
    """Per screen row the most common curtain shade of the old art (the stripes are horizontal here)."""
    out = []
    for y in range(rows.shape[0]):
        v = rows[y]
        v = v[np.isin(v, STRIPES)]
        out.append(int(np.bincount(v).argmax()) if len(v) else None)
    for y in range(len(out)):
        if out[y] is None:
            out[y] = next((c for c in out[y:] if c is not None), None) or next(c for c in reversed(out[:y]) if c)
    return np.array(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    natives = {}
    for side in WORDS:
        png = np.array(Image.open(SRC / f"Bg__end_bg2.m=Bg__end_bg2_{side}.png"))
        natives[side] = to_native(png)
    blocks = {s: block(n) for s, n in natives.items()}
    pad = MARGIN + RIMW
    # the text runs along screen y: length = block height, thickness = block width
    length = min(b[3] - b[1] for b in blocks.values()) - 2 * pad
    thick = min(b[2] - b[0] for b in blocks.values()) - 2 * pad
    size = fit_size(WORDS.values(), length, thick)
    for side, word in WORDS.items():
        name = f"Bg__end_bg2.m=Bg__end_bg2_{side}.png"
        im = Image.open(SRC / name)
        n = natives[side]
        x0, y0, x1, y1 = blocks[side]
        w, h = x1 - x0, y1 - y0                                  # screen block; the word runs along h
        m_up = upright_mask(word, size, h, w)                    # upright: width h, height w
        m_nat = np.array(m_up.rotate(-90, expand=True))          # glyph tops point right on the screen
        assert m_nat.shape == (h, w)
        full = np.zeros((384, 256), np.uint8)
        mask_full = Image.new("L", (256, 384), 0)
        mask_full.paste(Image.fromarray(m_nat), (x0, y0))
        new = np.zeros((384, 256), np.uint8)
        for colour, lm in gfx.lettering((256, 384), mask_full, (0, 0), INK, TOP_ROT, (RIM,) * RIMW, None):
            new[np.array(lm) > 0] = colour
        outside = new > 0
        outside[y0:y1, x0:x1] = False
        if outside.any():
            raise SystemExit(f"{name}: letters leave the palette-12 block")
        old = n.copy()
        footprint = np.isin(old, OLD)
        footprint[:, :x0] = False
        footprint[:, x1:] = False
        footprint[:y0] = False
        footprint[y1:] = False
        touched = footprint | (new > 0)
        fill = stripes(old[y0:y1, x0:x1])
        for ty in range(y0 // 8, y1 // 8):
            for tx in range(x0 // 8, x1 // 8):
                sl = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
                if touched[sl].any():
                    n[sl] = fill[ty * 8 - y0:ty * 8 - y0 + 8][:, None]
                    nz = new[sl] > 0
                    n[sl][nz] = new[sl][nz]
        out = Image.fromarray(np.ascontiguousarray(to_view(n)), "P")
        out.putpalette(im.getpalette())
        out.save(OUT / name)
        Image.fromarray(n[:192]).convert("P").save(ROOT / "work" / "gfx" / f"native_{side}.png") if False else None
        print(f"{name}: screen block {x0},{y0}-{x1},{y1}; {word!r} size {size}")


TOP_ROT = ()                           # no highlight row: it would have to follow the rotated stroke tops

if __name__ == "__main__":
    main()
