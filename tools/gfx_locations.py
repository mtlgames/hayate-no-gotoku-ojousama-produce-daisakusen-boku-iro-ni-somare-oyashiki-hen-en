"""Redraw the lettering inside the full-colour location backgrounds (Bg/bg_027, 030, 031, 032).
These are 8bpp antialiased paintings, which gfx.py's flat lettering can't match, so this script paints text over
the retail PNGs and snaps every touched pixel to the nearest palette colour. Run after
`python -X utf8 tools/gfx.py render locations` (which writes the untouched views and deletes stale PNGs):
    python -X utf8 tools/gfx_locations.py            # writes gfx/out/locations/*.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/locations"


class Canvas:
    def __init__(self, path):
        self.img = Image.open(path)
        self.pal = np.array(self.img.getpalette()[:768], dtype=int).reshape(256, 3)
        self.idx = np.array(self.img, dtype=np.uint8)
        self.cand = np.array([i for i in range(1, 256) if tuple(self.pal[i]) != (0, 0, 0)] + [0])
        self.candrgb = self.pal[self.cand]

    @property
    def H(self):
        return self.idx.shape[0]

    @property
    def W(self):
        return self.idx.shape[1]

    def nearest(self, rgb):
        d = ((self.candrgb - np.array(rgb)) ** 2).sum(1)
        return int(self.cand[d.argmin()])

    def rgb(self):
        return self.pal[self.idx]

    def paint(self, mask, colour, thr=0.0, gain=1.0):
        """mask: L image canvas-sized. Antialiased edges blend into what is there."""
        m = np.array(mask)
        for y, x in zip(*np.nonzero(m)):
            a = min(1.0, m[y, x] / 255.0 * gain)
            if a < thr:
                continue
            under = self.pal[self.idx[y, x]]
            c = np.array(colour(x, y) if callable(colour) else colour, dtype=float)
            self.idx[y, x] = self.nearest(under * (1 - a) + c * a)

    def erase(self, rect, pred, grow=1):
        """Replace the pixels of rect where pred(rgb array) holds (grown by `grow`) by the nearest outside colour."""
        x0, y0, w, h = rect
        rgb = self.rgb()
        sel = np.zeros((self.H, self.W), bool)
        sel[y0:y0 + h, x0:x0 + w] = pred(rgb[y0:y0 + h, x0:x0 + w])
        for _ in range(grow):
            g = sel.copy()
            g[1:] |= sel[:-1]
            g[:-1] |= sel[1:]
            g[:, 1:] |= sel[:, :-1]
            g[:, :-1] |= sel[:, 1:]
            sel = g
        box = np.zeros_like(sel)
        box[y0:y0 + h, x0:x0 + w] = True
        sel &= box
        self.inpaint(sel)
        return sel

    def inpaint(self, mask, ok=None):
        """Fill `mask` from the nearest unmasked pixels; with `ok` (bool array) only those pixels may be sources."""
        if ok is not None:
            done = self._fill(mask, ok & ~mask)
            left = mask & ~done
            if left.any():
                self._fill(left, ~left)
            return
        self._fill(mask, ~mask)

    def _fill(self, mask, source):
        done = source.copy()
        new = self.idx.copy()
        H, W = mask.shape
        frontier = [(y, x) for y in range(H) for x in range(W) if done[y, x]
                    and any(0 <= y + dy < H and 0 <= x + dx < W and mask[y + dy, x + dx]
                            for dy in (-1, 0, 1) for dx in (-1, 0, 1))]
        src = {p: p for p in frontier}
        while frontier:
            nxt = []
            for y, x in frontier:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not done[yy, xx]:
                            done[yy, xx] = True
                            new[yy, xx] = new[src[(y, x)]]
                            src[(yy, xx)] = src[(y, x)]
                            nxt.append((yy, xx))
            frontier = nxt
        self.idx = new
        return done

    def save(self, name, folder=None):
        out = Image.fromarray(self.idx, "P")
        out.putpalette(self.img.getpalette())
        folder = Path(folder or OUT)
        folder.mkdir(parents=True, exist_ok=True)
        out.save(folder / name)


def text_layer(size, text, font, px, box, xscale=1.0, aa=True, dy=0, align="c", track=0, SS=6):
    """L mask of `text` in `font`@px fitted in box (x,y,w,h): centred horizontally and by cap height vertically."""
    W, H = size
    bx, by, bw, bh = box
    f = ImageFont.truetype(str(FONTS / font), px * SS)
    adv = [f.getlength(c) + track * SS for c in text]
    wide = int(sum(adv)) + 8 * SS
    asc, desc = f.getmetrics()
    big = Image.new("L", (wide, asc + desc + 8 * SS), 0)
    d = ImageDraw.Draw(big)
    x = 4 * SS
    for c, a in zip(text, adv):
        d.text((x, 4 * SS), c, font=f, fill=255)
        x += a
    ref = Image.new("L", big.size, 0)
    ImageDraw.Draw(ref).text((4 * SS, 4 * SS), "H", font=f, fill=255)
    sz = (max(1, round(big.width * xscale / SS)), round(big.height / SS))
    small = big.resize(sz, Image.Resampling.BOX)
    rsmall = ref.resize(sz, Image.Resampling.BOX)
    if not aa:
        small = small.point(lambda v: 255 if v >= 112 else 0)
        rsmall = rsmall.point(lambda v: 255 if v >= 112 else 0)
    bb = small.getbbox()
    _, cap_top, _, base = rsmall.getbbox()
    small = small.crop((bb[0], 0, bb[2], small.height))
    if small.width > bw:
        raise SystemExit(f"{text!r}: {small.width} px wide, box {bw}")
    x0 = bx + {"l": 0, "r": bw - small.width}.get(align, (bw - small.width) // 2)
    y0 = by + (bh - (base - cap_top)) // 2 - cap_top + dy
    layer = Image.new("L", size, 0)
    layer.paste(small, (x0, y0))
    return layer, small.width


def sample(cv, rect, pick="dark"):
    x, y, w, h = rect
    rgb = cv.rgb()[y:y + h, x:x + w].reshape(-1, 3)
    lum = rgb.sum(-1)
    return rgb[lum.argmin() if pick == "dark" else lum.argmax()]


# ------------------------------------------------------------------ bg_031 Video Rental Tachibana storefront
def bg_031():
    cv = Canvas(SRC / "bg_031/Bg__bg_031.m.png")
    # top sign: small black "ビデオレンタル", the kana flanking the big V, and the red タチバナ
    cv.erase((69, 5, 63, 8), lambda p: (p[..., 1] < 170) & (p[..., 0] < 170), grow=1)
    cv.erase((50, 18, 12, 12), lambda p: (p[..., 1] < 150) & (p[..., 0] < 150))
    cv.erase((73, 20, 10, 10), lambda p: (p[..., 1] < 150) & (p[..., 0] < 150))
    cv.erase((84, 16, 58, 15), lambda p: (p[..., 1] < 150))
    sub, _ = text_layer((cv.W, cv.H), "VIDEO RENTAL", "LiberationSans-Bold.ttf", 8, (76, 7, 66, 8), xscale=0.8)
    cv.paint(sub, (40, 36, 30), gain=1.4)
    tach, w = text_layer((cv.W, cv.H), "Tachibana", "LilitaOne-Regular.ttf", 13, (86, 16, 60, 14), xscale=0.86)
    cv.paint(tach, (176, 22, 32), gain=1.6)
    # lower sign
    cv.erase((88, 85, 56, 11), lambda p: (p[..., 1] < 150))
    t2, w2 = text_layer((cv.W, cv.H), "Tachibana", "LilitaOne-Regular.ttf", 11, (90, 85, 60, 10), xscale=0.86)
    cv.paint(t2, (165, 36, 46), gain=1.3)
    # standing sign ビデオ -> a red V mark (the shop's logo letter)
    cv.erase((15, 140, 5, 15), lambda p: (p[..., 1] < 150))
    v, _ = text_layer((cv.W, cv.H), "V", "LiberationSans-Bold.ttf", 12, (14, 141, 7, 13), xscale=0.7)
    cv.paint(v, (176, 22, 32), gain=1.6)
    cv.save("Bg__bg_031.m.png")


# ------------------------------------------------------------------ bg_032 price board
def bg_032():
    cv = Canvas(SRC / "bg_032/Bg__bg_032.m.png")
    white = (250, 250, 252)
    # (x, y, w, h) of each white cell (the diagonal-ruled corner cell and the Latin CD / DVD labels stay)
    heads = [("1D", (67, 82, 22, 6)), ("2D", (91, 82, 21, 6)), ("3D", (114, 82, 18, 6))]
    for text, (x, y, w, h) in heads:
        cv.erase((x, y, w, h), lambda p: p.sum(-1) < 735, grow=0)
        m, _ = text_layer((cv.W, cv.H), text, "LiberationSans-Regular.ttf", 7, (x, y, w, h), xscale=1.0, track=1)
        cv.paint(m, (132, 148, 165), gain=1.3)
    x, y, w, h = 41, 107, 24, 8
    cv.erase((x, y, w, h), lambda p: p.sum(-1) < 735, grow=0)
    m, _ = text_layer((cv.W, cv.H), "Video", "LiberationSans-Regular.ttf", 7, (x, y, w, h), xscale=0.95, track=1)
    cv.paint(m, (82, 90, 115), gain=1.3)
    cv.save("Bg__bg_032.m.png")


# ------------------------------------------------------------------ bg_030 title interstitial
SLOGAN_PATH = [(112.0, 79.0), (122.0, 81.5), (132.0, 85.0), (142.0, 89.0), (152.0, 94.0), (160.0, 98.0)]


def path_at(path, s):
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        seg = float(np.hypot(x1 - x0, y1 - y0))
        if s <= seg:
            t = s / seg
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, float(np.arctan2(y1 - y0, x1 - x0))
        s -= seg
    (x0, y0), (x1, y1) = path[-2], path[-1]
    return x1, y1, float(np.arctan2(y1 - y0, x1 - x0))


def arc_mask(size, text, path, start, px, font="LiberationSans-Bold.ttf", xscale=1.0, SS=6):
    W, H = size
    big = Image.new("L", (W * SS, H * SS), 0)
    f = ImageFont.truetype(str(FONTS / font), px * SS)
    s = start
    for ch in text:
        adv = f.getlength(ch) * xscale / SS
        x, y, ang = path_at(path, s + adv / 2)
        g = Image.new("L", (int(f.getlength(ch)) + 8 * SS, px * 3 * SS), 0)
        ImageDraw.Draw(g).text((4 * SS, px * 2 * SS), ch, font=f, fill=255, anchor="ls")
        g = g.resize((max(1, round(g.width * xscale)), g.height), Image.Resampling.BOX)
        cap = px * SS * 0.36
        g = g.rotate(-float(np.degrees(ang)), resample=Image.Resampling.BICUBIC, center=(g.width / 2, g.height * 2 / 3 - cap))
        px_, py_ = x * SS - g.width / 2, y * SS - g.height * 2 / 3 + cap
        big.paste(255, (int(round(px_)), int(round(py_))), g)
        s += adv
    return big.resize((W, H), Image.Resampling.BOX)


def bg_030():
    cv = Canvas(SRC / "bg_030/Bg__bg_030.m.png")
    orange = lambda p: (p[..., 0] >= 225) & (p[..., 1] < 238) & (p[..., 2] < p[..., 1] - 6)
    cv.erase((30, 124, 58, 19), orange, grow=2)
    cv.erase((12, 138, 76, 5), orange, grow=2)
    cv.erase((12, 141, 132, 25), orange, grow=2)
    # slogan ボク色に染まれ on its arc: remove inside a band around the path, left of the swoosh tail
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    band = np.full((cv.H, cv.W), 1e9)
    for (x0, y0), (x1, y1) in zip(SLOGAN_PATH, SLOGAN_PATH[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        band = np.minimum(band, np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy)))
    rgb = cv.rgb()
    gone = (band <= 5.5) & orange(rgb)
    gone[:, :111] = False
    gone[:, 162:] = False
    cv.inpaint(gone)
    colour = (255, 186, 104)
    for text, font, px, xs, box in (("Ojousama", "LilitaOne-Regular.ttf", 15, 0.8, (30, 126, 58, 16)),
                                    ("Produce Operation", "LilitaOne-Regular.ttf", 19, 0.8, (14, 144, 126, 19))):
        m, w = text_layer((cv.W, cv.H), text, font, px, box, xscale=xs)
        print(text, w)
        cv.paint(m, colour, gain=1.8)
    sl = arc_mask((cv.W, cv.H), "Be My Color!", SLOGAN_PATH, 1.0, 8, xscale=0.95)
    cv.paint(sl, (250, 170, 80), thr=0.25, gain=2.2)
    cv.save("Bg__bg_030.m.png")


# ------------------------------------------------------------------ bg_027 gate plate
GLYPH3 = {
    "A": ("010", "101", "111", "101", "101"),
    "C": ("011", "100", "100", "100", "011"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "H": ("101", "101", "111", "101", "101"),
    "K": ("101", "110", "100", "110", "101"),
    "M": ("101", "111", "111", "101", "101"),
    "O": ("010", "101", "101", "101", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "Y": ("101", "101", "010", "010", "010"),
}


def bg_027():
    cv = Canvas(SRC / "bg_027/Bg__bg_027.m.png")
    ink = cv.nearest((240, 224, 214))
    # clear the four kanji: plate interior is x 5..14, y 25..78; keep its rim. Fill from the dark pixels around.
    cv.erase((5, 25, 10, 54), lambda p: p.sum(-1) > 150, grow=2)
    # "HAKUO ACADEMY" in 3x5 capitals turned 90 degrees clockwise, reading downwards (the plate is 10 px wide)
    text = "HAKUO ACADEMY"
    length = sum(2 if ch == " " else 3 for ch in text) + (len(text) - 1)
    y = 25 + (54 - length) // 2
    for ch in text:
        if ch == " ":
            y += 3
            continue
        for r, row in enumerate(GLYPH3[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    # glyph column c runs down the plate, glyph row r runs left (top of the letter to the right)
                    cv.idx[y + c, 11 - r] = ink
        y += 4
    cv.save("Bg__bg_027.m.png")


if __name__ == "__main__":
    which = sys.argv[1:] or ["031"]
    for w in which:
        globals()["bg_" + w]()
