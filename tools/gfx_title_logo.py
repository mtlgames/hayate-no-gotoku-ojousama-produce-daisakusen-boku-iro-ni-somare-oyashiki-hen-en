"""Redraw the English subtitle, slogan and Mansion/School tags of the title logo (Bg/title_obj_s c00, c01).
The art is 8bpp antialiased (245 colours), which gfx.py's flat lettering can't match, so this script paints
RGB text over the retail PNGs and snaps every touched pixel to the nearest NCLR colour. The series logo
(ハヤテのごとく! plus its Latin line) is kept (D5). Run after `tools/gfx.py extract Bg/title_obj_s`:
    python -X utf8 tools/gfx_title_logo.py            # writes gfx/out/title_logo/*.png
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

SRC = ROOT / "work/gfx/src/title_obj_s"
OUT = ROOT / "gfx/out/title_logo"

SUB1, SUB2 = "Ojousama", "Produce Operation"
SLOGAN = "Be My Color!"
TAGS = {"c00": ("Mansion", (232, 74, 40)), "c01": ("School", (64, 96, 190))}

INK, INK_TOP = (66, 74, 123), (123, 130, 172)
RINGS = [(150, 160, 200), (255, 255, 255), (255, 255, 255)]


class Canvas:
    def __init__(self, path):
        self.img = Image.open(path)
        self.pal = np.array(self.img.getpalette()[:768], dtype=int).reshape(256, 3)
        self.idx = np.array(self.img, dtype=np.uint8)
        self.orig = self.idx.copy()
        ok = [i for i in range(1, 256) if tuple(self.pal[i]) != (0, 0, 0)]
        self.cand = np.array(ok)
        self.candrgb = self.pal[self.cand]

    def nearest(self, rgb):
        d = ((self.candrgb - np.array(rgb)) ** 2).sum(1)
        return int(self.cand[d.argmin()])

    def rgb(self, x, y):
        return self.pal[self.idx[y, x]]

    def clear(self, rect, fill=0):
        x, y, w, h = rect
        self.idx[y:y + h, x:x + w] = fill

    def paint(self, mask, colour, thr=128, gain=1.0):
        """mask: L image (0-255) of canvas size; colour: rgb or fn(x, y) -> rgb. AA edges blend into what is there."""
        m = np.array(mask)
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            a = min(1.0, m[y, x] / 255.0 * gain)
            c = np.array(colour(x, y) if callable(colour) else colour, dtype=float)
            if self.idx[y, x] == 0:
                if a < thr / 255.0:
                    continue
                self.idx[y, x] = self.nearest(c)
            else:
                self.idx[y, x] = self.nearest(self.pal[self.idx[y, x]] * (1 - a) + c * a)

    def save(self, path):
        out = Image.fromarray(self.idx, "P")
        out.putpalette(self.img.getpalette())
        path.parent.mkdir(parents=True, exist_ok=True)
        out.save(path)


def hard_text(cv, text, spec, xscale, box, rings, ink, top, dy=0):
    """Flat lettering through gfx.text_mask/lettering, centred in box (x,y,w,h), colours as RGB."""
    mask, cap_top, base = gfx.text_mask(text, spec, xscale)
    bx, by, bw, bh = box
    need = mask.width + 2 * len(rings)
    if need > bw:
        raise SystemExit(f"{text!r}: {need} px wide, box {bw}")
    x0 = bx + (bw - mask.width) // 2
    y0 = by + (bh - (base - cap_top)) // 2 - cap_top + dy
    H, W = cv.idx.shape
    for colour, m in gfx.lettering((W, H), mask, (x0, y0), ink, top, rings, None):
        cv.paint(m, colour, thr=1)
    return mask.width


def inpaint(cv, mask):
    """Replace masked pixels by the nearest unmasked pixel's index (the art underneath the slogan)."""
    H, W = mask.shape
    todo = [(y, x) for y, x in zip(*np.nonzero(mask))]
    done = ~mask
    frontier = [(y, x) for y in range(H) for x in range(W) if done[y, x]
                and any(0 <= y + dy < H and 0 <= x + dx < W and mask[y + dy, x + dx]
                        for dy in (-1, 0, 1) for dx in (-1, 0, 1))]
    src = {}
    for p in frontier:
        src[p] = p
    new = cv.idx.copy()
    while todo:
        nxt = []
        grew = False
        for y, x in list(frontier):
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and not done[yy, xx]:
                        done[yy, xx] = True
                        new[yy, xx] = new[src[(y, x)]]
                        src[(yy, xx)] = src[(y, x)]
                        nxt.append((yy, xx))
                        grew = True
        frontier = nxt
        todo = [p for p in todo if not done[p]]
        if not grew:
            break
    cv.idx = new


# ------------------------------------------------------------ slogan on an arc
PATH = [(106.0, 5.0), (128.3, 9.6), (141.7, 14.6), (153.3, 22.0), (164.0, 33.0)]


def path_at(s):
    for (x0, y0), (x1, y1) in zip(PATH, PATH[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if s <= seg:
            t = s / seg
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, math.atan2(y1 - y0, x1 - x0)
        s -= seg
    x1, y1 = PATH[-1]
    (x0, y0) = PATH[-2]
    return x1, y1, math.atan2(y1 - y0, x1 - x0)


def slogan_mask(size, text, start, font_size=8, SS=6):
    W, H = size
    big = Image.new("L", (W * SS, H * SS), 0)
    font = ImageFont.truetype(str(gfx.FONTS / "LiberationSans-Bold.ttf"), font_size * SS)
    s = start
    for ch in text:
        adv = font.getlength(ch) / SS
        x, y, ang = path_at(s + adv / 2)
        g = Image.new("L", (int(adv * SS) + 4 * SS, font_size * 3 * SS), 0)
        ImageDraw.Draw(g).text((2 * SS, font_size * 2 * SS), ch, font=font, fill=255, anchor="ls")
        cap = font_size * SS * 0.36  # cap height / 2 (Liberation caps are ~0.72 em)
        g = g.rotate(-math.degrees(ang), resample=Image.Resampling.BICUBIC, center=(g.width / 2, g.height * 2 / 3 - cap + cap))
        # glyph centre column is g.width/2, baseline row is 2/3 height; put baseline-centre at (x, y + cap/SS)
        px = x * SS - g.width / 2
        py = y * SS - g.height * 2 / 3 + cap
        big.paste(255, (int(round(px)), int(round(py))), g)
        s += adv
    return big.resize((W, H), Image.Resampling.BOX)


def slogan_band(shape):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    best = np.full(shape, 1e9)
    pts = PATH + [(172.0, 38.0)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy)))
    return best


def do_slogan(cv):
    H, W = cv.idx.shape
    band = slogan_band((H, W)) <= 6.2
    band[:, :104] = False
    band[:, 175:] = False
    band[38:, :] = False   # the ! of ごとく! (logo pink, kept) starts at row 40
    rgb = cv.pal[cv.idx]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = (cv.idx != 0) & (r - g > 20) & (b > g - 10) & (g < 175)
    gone = band & ink
    inpaint(cv, gone)
    m = slogan_mask((W, H), SLOGAN, 1.0)
    L = np.array(m)
    cv.paint(m, lambda x, y: (130 + 100 * min(1, max(0, (x - 108) / 55)), 40 + 0 * x,
                              160 - 40 * min(1, max(0, (x - 108) / 55))), thr=70, gain=1.8)
    return int((L > 0).sum())


# ------------------------------------------------------------ tags
TAG_C, TAG_ANGLE = (156.0, 79.0), 9.5   # centre and tilt (degrees, rising to the right)


def tag_layers(size, text, colour, SS=8):
    W, H = size
    big = Image.new("L", (W * SS, H * SS), 0)
    cx, cy = TAG_C
    pill = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(pill)
    hw, hh = 17.5, 6.5
    d.rounded_rectangle((int((cx - hw) * SS), int((cy - hh) * SS), int((cx + hw) * SS), int((cy + hh) * SS)),
                        radius=int(5.5 * SS), fill=255)
    inner = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(inner)
    d.rounded_rectangle((int((cx - hw + 1.3) * SS), int((cy - hh + 1.3) * SS), int((cx + hw - 1.3) * SS),
                         int((cy + hh - 1.3) * SS)), radius=int(4.2 * SS), fill=255)
    font = ImageFont.truetype(str(gfx.FONTS / "LiberationSans-Bold.ttf"), 7 * SS)
    tw = font.getlength(text)
    txt = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(txt).text((int(cx * SS - tw / 2), int(cy * SS + 2.6 * SS)), text, font=font, fill=255, anchor="ls")
    ang = TAG_ANGLE
    out = []
    for im in (pill, inner, txt):
        im = im.rotate(ang, resample=Image.Resampling.BICUBIC, center=(cx * SS, cy * SS))
        out.append(im.resize((W, H), Image.Resampling.BOX))
    return out, tw / SS


def do_tag(cv, text, colour):
    H, W = cv.idx.shape
    # old pill: every non-white pixel of the tag area goes (the white halo around it stays)
    sub = cv.idx[68:90, 136:178]
    rgb = cv.pal[sub]
    notwhite = (sub != 0) & ~((rgb == 255).all(-1))
    box = np.zeros((H, W), bool)
    box[68:90, 136:178][...] = notwhite
    # keep the TM mark and the logo glyph edge (x < 148 below y 86): limit to the pill's own band
    yy, xx = np.mgrid[0:H, 0:W]
    ang = math.radians(TAG_ANGLE)
    u = (xx - TAG_C[0]) * math.cos(ang) - (yy - TAG_C[1]) * math.sin(ang)
    v = (xx - TAG_C[0]) * math.sin(ang) + (yy - TAG_C[1]) * math.cos(ang)
    box &= (abs(u) <= 20.5) & (abs(v) <= 9.5)
    cv.idx[box] = cv.nearest((255, 255, 255))
    (pill, inner, txt), tw = tag_layers((W, H), text, colour)
    cv.paint(pill, colour, thr=60)
    cv.paint(inner, (255, 255, 255), thr=60)
    cv.paint(txt, colour, thr=90, gain=1.6)
    return tw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("c00", "c01"):
        cv = Canvas(SRC / f"Bg__title_obj_s.{name}.png")
        # subtitle: ojousama line, Produce Operation line
        cv.clear((0, 54, 80, 42))
        cv.clear((80, 69, 52, 27))
        cv.clear((132, 69, 9, 27))
        w1 = hard_text(cv, SUB1, "LilitaOne-Regular.ttf@15", 0.80, (20, 55, 59, 15), RINGS, INK, [INK_TOP, INK_TOP])
        w2 = hard_text(cv, SUB2, "LilitaOne-Regular.ttf@19", 0.80, (3, 71, 134, 23), RINGS, INK, [INK_TOP, INK_TOP])
        n = do_slogan(cv)
        tag, colour = TAGS[name]
        tw = do_tag(cv, tag, colour)
        print(name, "widths", w1, w2, "tag", round(tw, 1))
        cv.save(OUT / f"Bg__title_obj_s.{name}.png")


main()
