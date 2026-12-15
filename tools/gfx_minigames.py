"""gfx.py render for the minigames group, plus the logos and signs that gfx/minigames.tsv can't letter on its own.

  python -X utf8 tools/gfx_minigames.py render minigames    # replaces `tools/gfx.py render minigames`

gfx/minigames.tsv holds the rule screens (flat lettering on the black panels), the Back buttons, and the gameresult
headers. The logo art (Sanzenin stars and stripes, Antarctic Garden Quest, the dojo sign "Butler") is painted over
the rendered PNGs here: 4bpp tile maps give every 8x8 tile one palette, so each painter below only touches tiles whose
palette holds the colours it needs. Reuses the `mode=row` patch of tools/gfx_maps.py. Run `tools/gfx.py extract` for the
views first (fills work/gfx/src).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import gfx_maps  # noqa: E402,F401  (installs the `mode` column patch on gfx.draw_row)

OUT = ROOT / "gfx/out/minigames"
FONTS = ROOT / "fonts"
LILITA = "LilitaOne-Regular.ttf"
TITAN = "TitanOne-Regular.ttf"


class Tiles:
    """A 4bpp view PNG: pixel = palette*16+colour. Remembers each 8x8 tile's palette and refuses to leave it."""

    def __init__(self, path):
        self.path = Path(path)
        self.img = Image.open(path)
        self.idx = np.array(self.img, dtype=np.uint8)
        self.orig = self.idx.copy()
        h, w = self.idx.shape
        self.tp = np.zeros((h // 8, w // 8), dtype=int) - 1
        for ty in range(h // 8):
            for tx in range(w // 8):
                t = self.orig[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                nz = t[(t & 15) != 0]
                if nz.size:
                    self.tp[ty, tx] = int(np.bincount(nz >> 4).argmax())

    def pal_at(self, x, y):
        return self.tp[y // 8, x // 8]

    def allowed(self, pal):
        """Pixel mask of the tiles with this palette."""
        return np.kron(self.tp == pal, np.ones((8, 8), dtype=bool))

    def save(self):
        self.img = Image.fromarray(self.idx, "P")
        self.img.putpalette(Image.open(self.path).getpalette())
        self.img.save(self.path)


def fit_mask(text, font, w, h, ss=8, track=0.0, tilt=0.0):
    """Boolean mask exactly w x h: the text's ink box scaled to fill it (bold display faces only)."""
    f = ImageFont.truetype(str(FONTS / font), 100)
    width = int(sum(f.getlength(c) + track for c in text)) + 200
    im = Image.new("L", (width, 260), 0)
    d = ImageDraw.Draw(im)
    x = 100.0
    for c in text:
        d.text((x, 60), c, font=f, fill=255)
        x += f.getlength(c) + track
    box = im.getbbox()
    im = im.crop(box).resize((w, h), Image.Resampling.LANCZOS)
    return np.array(im) >= 128


def dilate(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
        m = m[: m.shape[0], : m.shape[1]]
    return m


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def place(tl, mask_layers, x0, y0, pal):
    """Paint layers [(mask, colour or fn(y, x)->colour)] (later wins) at (x0, y0) into the tiles of palette `pal`."""
    ok = tl.allowed(pal)
    H, W = tl.idx.shape
    for mask, col in mask_layers:
        ys, xs = np.nonzero(mask)
        for y, x in zip(ys, xs):
            Y, X = y + y0, x + x0
            if 0 <= Y < H and 0 <= X < W and ok[Y, X]:
                c = col(Y, X) if callable(col) else col
                tl.idx[Y, X] = pal * 16 + c


def erase(tl, rect, pal, black):
    x0, y0, w, h = rect
    ok = tl.allowed(pal)
    sub = ok[y0:y0 + h, x0:x0 + w]
    view = tl.idx[y0:y0 + h, x0:x0 + w]
    view[sub] = pal * 16 + black


def wordmark(tl, text, box, pal, black, red, white, blue, yellow, stripe=2, shadow=(1, 1)):
    """Stars-and-stripes lettering: striped red/white face, blue outline, yellow drop shadow."""
    x0, y0, w, h = box
    face = fit_mask(text, LILITA, w - 2 - shadow[0], h - 2 - shadow[1])
    face_p = np.zeros((h, w), dtype=bool)
    face_p[1:1 + face.shape[0], 1:1 + face.shape[1]] = face
    ring_p = dilate(face_p, 1)
    sh_p = shift(ring_p, *shadow)
    place(tl, [(sh_p, yellow), (ring_p, blue),
               (face_p, lambda y, x: red if ((y - y0) // stripe) % 2 == 0 else white)], x0, y0, pal)


def game1_logo_s(path):
    tl = Tiles(path)
    erase(tl, (36, 6, 76, 36), 10, 12)
    # "SANZENIN" on the three rows of palette-10 tiles below the hole at x 72..79, y 8..15
    wordmark(tl, "SANZENIN", (41, 17, 71, 23), 10, 12, 5, 15, 2, 14)
    tl.save()


def game1_logo_m(path):
    tl = Tiles(path)
    erase(tl, (8, 33, 104, 46), 10, 12)
    wordmark(tl, "SAN", (12, 36, 50, 20), 10, 12, 5, 15, 2, 14)
    wordmark(tl, "ZENIN", (12, 58, 92, 20), 10, 12, 5, 15, 2, 14)
    tl.save()


def word_mask(text, font, h, max_w, track=0.0):
    """Boolean mask h tall and as wide as the face allows (squeezed to max_w if needed)."""
    f = ImageFont.truetype(str(FONTS / font), 100)
    width = int(sum(f.getlength(c) + track for c in text)) + 200
    im = Image.new("L", (width, 260), 0)
    d = ImageDraw.Draw(im)
    x = 100.0
    for c in text:
        d.text((x, 60), c, font=f, fill=255)
        x += f.getlength(c) + track
    im = im.crop(im.getbbox())
    w = min(max_w, round(h * im.width / im.height))
    return np.array(im.resize((w, h), Image.Resampling.LANCZOS)) >= 110


def stamp(tl, mask, cx, y, pal, fill, ring, shadow=None, sh=(1, 1)):
    """Lettering with a coloured ring (and drop shadow): mask centred on cx, top at y. fill(frac of height) -> colour."""
    h, w = mask.shape
    face = np.zeros((h + 4, w + 4), dtype=bool)
    face[2:2 + h, 2:2 + w] = mask
    ringm = dilate(face, 1)
    x0, y0 = cx - (w + 4) // 2, y - 2
    layers = []
    if shadow is not None:
        layers.append((shift(ringm, *sh), shadow))
    layers.append((ringm, ring))
    layers.append((face, lambda Y, X: fill((Y - y0 - 2) / max(h - 1, 1))))
    place(tl, layers, x0, y0, pal)


def tuck_logo(tl, orig, black, box, moss_rect, green_box, gold_box, gold_lines, green_h):
    """Antarctic Garden Quest: green script word on the left, two gold lines on the right under the moss."""
    bx, by, bw, bh = box
    mx, my, mw, mh = moss_rect
    greens = [1, 2, 5, 7, 9, 10, 13, 14]
    moss = np.zeros(tl.idx.shape, dtype=bool)
    sub = orig[my:my + mh, mx:mx + mw]
    moss[my:my + mh, mx:mx + mw] = np.isin(sub & 15, greens) & (sub != black)
    saved = tl.idx[moss].copy()
    erase(tl, box, 0, black)
    gx, gy, gw, gh = green_box
    word = word_mask("Antarctic", LILITA, green_h, gw - 4)
    stamp(tl, word, gx + gw // 2, gy + (gh - word.shape[0]) // 2, 0,
          lambda f: 14 if f < .22 else 13 if f < .5 else 10 if f < .78 else 9, 2)
    hx, hy, hw, hh = gold_box
    for text, (ly, lh, tr) in zip(("GARDEN", "QUEST"), gold_lines):
        m = word_mask(text, LILITA, lh, hw - 4, track=tr)
        stamp(tl, m, hx + hw // 2, ly, 0, lambda f: 11 if f < .55 else 8, 4, 3)
    tl.idx[moss] = saved


def game2_logo_s(path):
    tl = Tiles(path)
    tuck_logo(tl, tl.orig, 0, (14, 13, 163, 40), (80, 13, 100, 15), (14, 18, 72, 28), (90, 24, 86, 28),
              [(26, 12, 0), (39, 12, 24)], 17)
    tl.save()


def game2_logo_m(path):
    tl = Tiles(path)
    tuck_logo(tl, tl.orig, 12, (6, 44, 183, 44), (82, 44, 108, 14), (6, 48, 82, 36), (94, 52, 94, 36),
              [(55, 14, 0), (71, 14, 24)], 22)
    tl.save()


def plate_text(tl, rect, plate, ink, lines, cx):
    """Re-letter a hand-held sign. plate: {palette: set of colours that are plate or old writing (white is 15)};
    ink: {palette: colour of the new writing}; lines: [(text, font, size, baseline y)], centred on cx.
    Old writing becomes white; new writing only lands on pixels that were plate."""
    x0, y0, w, h = rect
    isplate = np.zeros(tl.idx.shape, dtype=bool)
    for pal, cols in plate.items():
        sel = (tl.idx >> 4 == pal) & np.isin(tl.idx & 15, list(cols))
        isplate |= sel
    area = np.zeros_like(isplate)
    area[y0:y0 + h, x0:x0 + w] = True
    isplate &= area
    ys, xs = np.nonzero(isplate)
    tl.idx[ys, xs] = (tl.idx[ys, xs] & 0xF0) | 15
    layer = Image.new("1", tl.idx.shape[::-1], 0)
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    for text, font, size, base in lines:
        f = ImageFont.truetype(str(FONTS / font), size)
        wd = f.getlength(text)
        d.text((round(cx - wd / 2), base), text, font=f, fill=1, anchor="ls")
    txt = np.array(layer) & isplate
    ys, xs = np.nonzero(txt)
    for y, x in zip(ys, xs):
        pal = tl.idx[y, x] >> 4
        tl.idx[y, x] = pal * 16 + ink[pal]


PLATE = {9: {3, 7, 11, 13, 14, 15}, 8: {6, 10, 13, 14, 15}}
INK = {9: 3, 8: 6}
BOLD = "LiberationSans-Bold.ttf"


def game1_sign_s(path):
    tl = Tiles(path)
    plate_text(tl, (94, 42, 28, 21), PLATE, INK, [("Can't", BOLD, 9, 51), ("Show!", BOLD, 9, 60)], 108)
    tl.save()


def game1_sign_m(path):
    tl = Tiles(path)
    plate_text(tl, (87, 81, 38, 26), PLATE, INK, [("Can't", BOLD, 12, 94), ("Show!", BOLD, 12, 106)], 106)
    tl.save()


def result_subtitle(path):
    """RESULT's kanji subtitle strip (white band, palette 2, glyphs x 144..184, y 23..31) becomes SCORES in pixel caps."""
    tl = Tiles(path)
    tl.idx[23:32, 144:185] = 2 * 16 + 14
    layer = Image.new("1", tl.idx.shape[::-1], 0)
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    f = ImageFont.truetype(str(FONTS / "Silkscreen-Bold.ttf"), 8)
    text = "SCORES"
    d.text((round(164.5 - f.getlength(text) / 2), 30), text, font=f, fill=1, anchor="ls")
    tl.idx[np.array(layer)] = 2 * 16 + 4
    tl.save()


def game5_sign(path):
    """Dojo plaque: the two kanji for Butler become spaced capitals (palette 2: 8 white, 1 black)."""
    tl = Tiles(path)
    x0, y0, w, h = 57, 65, 80, 16
    blk = (tl.idx >> 4 == 2) & ((tl.idx & 15) == 1)
    blk[:y0] = blk[y0 + h:] = False
    blk[:, :x0] = blk[:, x0 + w:] = False
    tl.idx[blk] = 2 * 16 + 8
    m = word_mask("BUTLER", LILITA, 11, w - 8, track=34)
    place(tl, [(m, 1)], 97 - m.shape[1] // 2, y0 + (h - m.shape[0]) // 2, 2)
    tl.save()


PAINTERS = {
    "Bg__game5_bg_m.m=Bg__game5_bg_m2.png": [game5_sign],
    # gameresult_* belongs to the game_results group (tools/gfx_game_results.py); two groups may not draw one view
    "Bg__game1_bg_s.m.png": [game1_logo_s, game1_sign_s],
    "Bg__game1_bg_m.m=Bg__game1_bg_m0.png": [game1_logo_m, game1_sign_m],
    "Bg__game2_bg_s.m.png": [game2_logo_s],
    "Bg__game2_bg_m.m=Bg__game2_bg_m0.png": [game2_logo_m],
}


def main(argv):
    if len(argv) < 2 or argv[0] != "render":
        print(__doc__)
        return 1
    files = gfx.retail_files()
    for group in argv[1:]:
        gfx.render(files, group)
        print(f"rendered {group}")
        if group == "minigames":
            for name, fns in PAINTERS.items():
                for fn in fns:
                    fn(OUT / name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
