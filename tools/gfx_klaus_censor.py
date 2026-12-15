"""Redraw the censor placard (Bg/miserare_bg_m) and Klaus's handwritten note (Bg/kurausu).
gfx.py's TSV rows can't paint onto the jacket texture, so this script writes the two PNGs directly.
Run after `tools/gfx.py extract Bg/kurausu Bg/miserare_bg_m`:
    python -X utf8 tools/gfx_klaus_censor.py          # writes gfx/out/klaus_censor/*.png
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/klaus_censor"


def save(arr, ref, path):
    img = Image.fromarray(arr.astype(np.uint8), "P")
    img.putpalette(ref.getpalette())
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def placard():
    """'Can't Show / You!' on the sign. 4bpp: every pixel keeps its tile's palette nibble (6/7)."""
    ref = Image.open(SRC / "miserare_bg_m/Bg__miserare_bg_m.m.png")
    a = np.array(ref)
    x0, y0, w, h = 93, 117, 99, 70        # sign interior right of the monster's thumb; the art ends at x 191 (no right border)
    a[y0:y0 + h, x0:x0 + w] = (a[y0:y0 + h, x0:x0 + w] & 0xF0) | 15
    H, W = a.shape
    for text, spec, xscale, ink, box in (
            ("Can't Show", "LilitaOne-Regular.ttf@24", 0.8, 3, (x0, 118, w, 32)),
            ("You!", "LilitaOne-Regular.ttf@26", 1.0, 5, (x0, 152, w, 33))):
        mask, cap_top, base = gfx.text_mask(text, spec, xscale)
        bx, by, bw, bh = box
        assert mask.width <= bw, (text, mask.width)
        tx = bx + (bw - mask.width) // 2
        ty = by + (bh - (base - cap_top)) // 2 - cap_top
        m = np.array(mask)
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            X, Y = tx + x, ty + y
            assert x0 <= X < x0 + w and y0 <= Y < y0 + h, (text, X, Y)
            a[Y, X] = (a[Y, X] & 0xF0) | ink
        print(f"placard {text!r}: {mask.width} px")
    save(a, ref, OUT / "Bg__miserare_bg_m.m.png")


def klaus():
    """Replace the white handwritten 仮ウス on the jacket with 'Temp' (inpaint the jacket, then draw)."""
    ref = Image.open(SRC / "kurausu/Bg__kurausu.m.png")
    a = np.array(ref)
    pal = np.array(ref.getpalette()[:768]).reshape(256, 3)
    H, W = a.shape
    rect = (8, 144, 50, 74)              # x, y, w, h around the note
    rx, ry, rw, rh = rect
    rgb = pal[a]
    light = (rgb[..., 0] > 150) & (rgb[..., 1] > 140) & (rgb[..., 2] > 130)
    region = np.zeros((H, W), bool)
    region[ry:ry + rh, rx:rx + rw] = True
    mask = light & region
    grown = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grown |= np.roll(np.roll(mask, dy, 0), dx, 1)
    grown &= region
    # fill each masked run down its column from the pixel above (top half) and below (bottom half): the jacket's
    # fold lines run mostly top to bottom, so they survive where a stroke crossed them
    new = a.copy()
    for x in range(W):
        y = 0
        while y < H:
            if not grown[y, x]:
                y += 1
                continue
            y2 = y
            while y2 < H and grown[y2, x]:
                y2 += 1
            for yy in range(y, y2):
                src = y - 1 if (yy - y) < (y2 - yy) else y2
                new[yy, x] = a[min(max(src, 0), H - 1), x]
            y = y2
    # draw "Temp" reading downward with a slight tilt, white chalk strokes
    SS = 8
    font = ImageFont.truetype(str(gfx.FONTS / "LiberationSans-Regular.ttf"), 15 * SS)
    text = "Temp"
    big = Image.new("L", (60 * SS, 24 * SS), 0)
    ImageDraw.Draw(big).text((2 * SS, 18 * SS), text, font=font, fill=255, anchor="ls")
    big = big.rotate(-78, resample=Image.Resampling.BICUBIC, expand=True)
    small = big.resize((big.width // SS, big.height // SS), Image.Resampling.BOX)
    bb = small.getbbox()
    small = small.crop(bb)
    ox = rx + (rw - small.width) // 2 - 4
    oy = 152
    m = np.array(small)
    cand = [i for i in range(256) if tuple(pal[i]) != (0, 0, 0)]
    candrgb = pal[cand]
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        Y, X = oy + y, ox + x
        al = min(1.0, m[y, x] / 255 * 1.7)
        c = pal[new[Y, X]] * (1 - al) + np.array((238, 232, 228)) * al
        new[Y, X] = cand[int(((candrgb - c) ** 2).sum(1).argmin())]
    print("klaus note: text box", small.size, "at", (ox, oy))
    save(new, ref, OUT / "Bg__kurausu.m.png")


placard()
klaus()
