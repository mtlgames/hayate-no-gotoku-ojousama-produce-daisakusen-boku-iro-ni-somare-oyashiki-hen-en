"""Redraw the text painted into two event stills: the cake plate message (Bg/cg_013_r) and the manga cover
(bga/cg_032_r). Both are 8bpp antialiased art, so like tools/gfx_locations.py this paints RGB text over the retail
PNGs and snaps every touched pixel to the nearest palette colour. Run after
`python -X utf8 tools/gfx.py render cg` (which writes the untouched views and deletes stale PNGs):
    python -X utf8 tools/gfx_cg.py              # writes gfx/out/cg/*.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from gfx_locations import Canvas, FONTS, SRC  # noqa: E402

OUT = ROOT / "gfx/out/cg"


def flat_text(text, font, px, xscale=1.0, SS=4, track=0):
    """AA mask (L) of the text, cropped to ink; also returns the cap height in px."""
    f = ImageFont.truetype(str(FONTS / font), px * SS)
    adv = [f.getlength(c) + track * SS for c in text]
    asc, desc = f.getmetrics()
    big = Image.new("L", (int(sum(adv)) + 8 * SS, asc + desc + 8 * SS), 0)
    d = ImageDraw.Draw(big)
    x = 4 * SS
    for c, a in zip(text, adv):
        d.text((x, 4 * SS), c, font=f, fill=255)
        x += a
    box = big.getbbox()
    big = big.crop(box)
    return big.resize((max(1, round(big.width * xscale / SS)), max(1, round(big.height / SS))), Image.Resampling.BOX)


def place(size, flat, centre, angle):
    """Rotate `flat` by `angle` degrees counter-clockwise (PIL) about its centre and put that centre at `centre`."""
    SSR = 4
    big = flat.resize((flat.width * SSR, flat.height * SSR), Image.Resampling.BICUBIC)
    rot = big.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    rot = rot.resize((max(1, round(rot.width / SSR)), max(1, round(rot.height / SSR))), Image.Resampling.BOX)
    layer = Image.new("L", size, 0)
    layer.paste(rot, (round(centre[0] - rot.width / 2), round(centre[1] - rot.height / 2)))
    return layer


def grow(mask, n):
    for _ in range(n):
        mask = mask.filter(ImageFilter.MaxFilter(3))
    return mask


# ------------------------------------------------------------------ cg_013_r cake plate "何でも"
def cg_013_r():
    cv = Canvas(SRC / "cg_013_r/Bg__cg_013_r.m.png")
    H, W = cv.H, cv.W
    rgb = cv.rgb().astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    yy, xx = np.mgrid[0:H, 0:W]
    p0, p1 = np.array([46.0, 107.0]), np.array([77.0, 168.0])
    d = p1 - p0
    t = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / (d @ d), 0, 1)
    dist = np.hypot(xx - (p0[0] + t * d[0]), yy - (p0[1] + t * d[1]))
    spread = np.maximum(np.maximum(abs(r - g), abs(g - b)), abs(r - b))
    ink = (dist <= 11) & (spread < 30) & (r < 175) & (r > 90)
    for _ in range(1):
        g2 = ink.copy()
        g2[1:] |= ink[:-1]
        g2[:-1] |= ink[1:]
        g2[:, 1:] |= ink[:, :-1]
        g2[:, :-1] |= ink[:, 1:]
        ink = g2 & (dist <= 12) & (spread < 36)
    okp = (r > 170) & (spread < 34) & ~ink
    cv.inpaint(ink, ok=okp)
    rgb = cv.rgb().astype(int)
    plate = (rgb[..., 0] > 150) & (np.maximum(abs(rgb[..., 0] - rgb[..., 1]), abs(rgb[..., 1] - rgb[..., 2])) < 34)
    flat = flat_text("Anything", "LiberationSans-Regular.ttf", 13, xscale=0.95)
    layer = place((W, H), flat, (71.0, 137.0), -64.0)
    layer = Image.fromarray((np.array(layer) * plate).astype(np.uint8))
    cv.paint(layer, (126, 118, 128), gain=1.5)
    cv.save("bga__cg_013_r.m.png" if False else "Bg__cg_013_r.m.png", OUT)
    return int(ink.sum())


# ------------------------------------------------------------------ cg_032_r manga cover
U = np.array([0.7947, -0.607])      # text direction (rising to the right)
V = np.array([0.607, 0.7947])       # across the lines, downwards
C = np.array([78.085, 120.973])
ANGLE = float(np.degrees(np.arctan2(0.607, 0.7947)))   # 37.4 degrees counter-clockwise


def at(t, s):
    return C + U * t + V * s


def cg_032_r():
    cv = Canvas(SRC / "cg_032_r/bga__cg_032_r.m.png")
    H, W = cv.H, cv.W
    rgb = cv.rgb().astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    yy, xx = np.mgrid[0:H, 0:W]
    t = (xx - C[0]) * U[0] + (yy - C[1]) * U[1]
    s = (xx - C[0]) * V[0] + (yy - C[1]) * V[1]
    yellow = (r > 215) & (g > 190) & (b < 130)
    magenta = (r > 140) & (b > 120) & (g < 120) & (r - g > 60)
    dark = (r + g + b) < 190
    lettering = yellow | magenta | dark
    # line 1 kana (the star after it stays), line 2, and the small violet 世紀末伝説 line above
    l1 = (t > -49) & (t < 22.5) & (s > -24) & (s < 0)
    l2 = (t > -46) & (t < 72) & (s > -1.5) & (s < 24)
    top = (t > -24) & (t < 38) & (s > -42) & (s < -19.5)
    zone = l1 | l2 | top
    star = (t > 22) & (s < 0)
    hair = (r > 200) & (g > 190) & (b >= 140)
    teal = (g - r > 40) & ~lettering
    tan = (r > g) & (g > b) & (r - b > 30) & (r < 235) & (b > 70) & (g < 190)   # the fist
    ink = zone & ~star & ~hair & ~teal & ~(tan & (t > 24)) & (yy < 160)
    # the cover's backdrop is a soft teal gradient: fit a plane to the teal pixels around the text and paint with it
    cyan = (r < 130) & (g > 140) & (b > 140) & (g - r > 60)
    near = (xx > 14) & (xx < 150) & (yy > 40) & (yy < 175) & cyan & ~ink
    sy, sx = np.nonzero(near)
    src = rgb[sy, sx].astype(float)
    for y, x in zip(*np.nonzero(ink)):
        d2 = (sx - x) ** 2 + (sy - y) ** 2
        k = np.argsort(d2)[:60]
        w = 1.0 / (d2[k] + 25.0)
        col = (src[k] * w[:, None]).sum(0) / w.sum()
        cv.idx[y, x] = cv.nearest(np.clip(col, 0, 255))
    size = (W, H)

    def line(text, tcen, scen, px, xscale, rings, ink_c, shadow=None, font="LilitaOne-Regular.ttf"):
        flat = flat_text(text, font, px, xscale)
        layer = place(size, flat, tuple(at(tcen, scen)), ANGLE)
        hard = layer.point(lambda v: 255 if v >= 110 else 0)
        grown = [hard]
        for _ in rings:
            grown.append(grow(grown[-1], 1))
        if shadow is not None:
            sh = Image.new("L", size, 0)
            sh.paste(grown[-1], (1, 2))
            cv.paint(sh, shadow, gain=2)
        for col, m in reversed(list(zip(rings, grown[1:]))):
            cv.paint(m, col, gain=2)
        cv.paint(hard, ink_c, gain=2)
        return flat.width

    YEL, MAG, DARK = (255, 238, 40), (190, 50, 215), (50, 14, 60)
    w1 = line("Magical", -10.0, -11.0, 17, 0.9, [MAG], YEL, DARK)
    w2 = line("Destroyer", 4.0, 10.0, 17, 0.9, [MAG], YEL, DARK)
    w3 = line("DOOM LEGEND", 8.0, -31.0, 9, 0.85, [(235, 200, 255)], (110, 30, 170))
    print("widths", w1, w2, w3, "erased", int(ink.sum()))
    cv.save("bga__cg_032_r.m.png", OUT)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print("cg_013_r", cg_013_r())
    cg_032_r()
