"""Redraws that gfx.py's flat TSV rows can't express, for the network_data group (and imported as a library by
gfx_network_fight.py, gfx_extras.py and gfx_game_results.py).

Run order: `python -X utf8 tools/gfx.py render network_data` first (the placeholder rows in gfx/network_data.tsv make
it write the unchanged views), then
    python -X utf8 tools/gfx_network_data.py
which rewrites those PNGs in gfx/out/network_data/.

1. The six type badges of Bg/network_datamanagement_obj_m (cells c04-c09): icon disc + lettered plate drawn into the
   same tiles. The old plate is wiped (right half of the disc rebuilt by mirroring its left half), then an English
   plate is drawn over the disc's lower part.
2. BG captions on gradient art (Art class): clear a rectangle by interpolating the art left and right of it (or a flat
   colour), then letter into it. 4bpp BG tiles may only use their own map-entry palette, so every pixel written is
   snapped to the nearest colour of its tile's palette.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402


def hexrgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Art:
    """An upright indexed view whose 8x8 tiles each carry one palette (BG map views)."""

    def __init__(self, src, out, fixedpal=None, outdir=None):
        """fixedpal: draw every pixel in that palette (OBJ cells, one palette per cell); outdir: PNG folder."""
        self.fixedpal = fixedpal
        self.out = Path(out)
        self.orig = Image.open(src)
        self.img = self.orig.copy()
        self.W, self.H = self.img.size
        self.pal = [tuple(self.orig.getpalette()[i * 3:i * 3 + 3]) for i in range(256)]
        self.o = self.orig.load()
        self.px = self.img.load()
        self._tp = {}
        # 8bpp art (one 256-colour palette) shows several palette nibbles inside one 8x8 tile; 4bpp never does
        self.used = sorted(set(self.orig.tobytes()) - {0})
        self.bpp8 = False
        for ty in range(self.H // 8):
            for tx in range(self.W // 8):
                nibs = {self.o[i, j] >> 4 for j in range(ty * 8, ty * 8 + 8) for i in range(tx * 8, tx * 8 + 8)
                        if self.o[i, j] & 15}
                if len(nibs) > 1:
                    self.bpp8 = True
        self._snap = {}

    def tilepal(self, x, y):
        key = (x // 8, y // 8)
        if key not in self._tp:
            nib = None
            for j in range(key[1] * 8, key[1] * 8 + 8):
                for i in range(key[0] * 8, key[0] * 8 + 8):
                    if i < self.W and j < self.H and self.o[i, j] & 15:
                        nib = self.o[i, j] >> 4
                        break
                if nib is not None:
                    break
            self._tp[key] = nib
        return self._tp[key]

    def rgb(self, x, y):
        v = self.o[x, y]
        return None if v == 0 else self.pal[v]

    def put(self, x, y, rgb):
        """Write rgb (None = transparent) snapped to the palette of the tile at x,y."""
        if not (0 <= x < self.W and 0 <= y < self.H):
            return
        if rgb is None:
            self.px[x, y] = 0
            return
        if self.fixedpal is not None:
            p = self.fixedpal
            if (p, rgb) not in self._snap:
                self._snap[(p, rgb)] = p * 16 + min(
                    range(1, 16), key=lambda c: sum((a - b) ** 2 for a, b in zip(self.pal[p * 16 + c], rgb)))
            self.px[x, y] = self._snap[(p, rgb)]
            return
        if self.bpp8:
            if rgb not in self._snap:
                self._snap[rgb] = min(self.used, key=lambda v: sum((a - b) ** 2 for a, b in zip(self.pal[v], rgb)))
            self.px[x, y] = self._snap[rgb]
            return
        p = self.tilepal(x, y)
        if p is None:
            # empty tile: borrow the palette of the nearest tile that has one
            for r in range(1, 4):
                for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8)):
                    xx, yy = x + dx * r, y + dy * r
                    if 0 <= xx < self.W and 0 <= yy < self.H and self.tilepal(xx, yy) is not None:
                        p = self.tilepal(xx, yy)
                        break
                if p is not None:
                    break
            if p is None:
                raise SystemExit(f"no palette for tile at {x},{y}")
        best = min(range(1, 16), key=lambda c: sum((a - b) ** 2 for a, b in zip(self.pal[p * 16 + c], rgb)))
        self.px[x, y] = p * 16 + best

    def flat(self, rect, rgb):
        x0, y0, w, h = rect
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                self.put(x, y, rgb)

    def copyrow(self, rect, from_y):
        """Clear rect by repeating the art row from_y (a clean row just outside it)."""
        x0, y0, w, h = rect
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                self.put(x, y, self.rgb(x, from_y))

    def interp(self, rect):
        """Clear rect by blending, row by row, the art just left and right of it."""
        x0, y0, w, h = rect
        for y in range(y0, y0 + h):
            a, b = self.rgb(x0 - 1, y), self.rgb(x0 + w, y)
            for x in range(x0, x0 + w):
                if a is None and b is None:
                    self.put(x, y, None)
                    continue
                if a is None or b is None:
                    self.put(x, y, a or b)
                    continue
                t = (x - x0 + 1) / (w + 1)
                self.put(x, y, tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3)))

    def label(self, text, font, box, ink, top=None, rings=(), shadow=None, shoff=(0, 2), align="c", xscale=1.0,
              dy=0, track=None):
        """Letter text into box (x,y,w,h), condensing until it fits. Colours are RGB tuples."""
        bx, by, bw, bh = box
        xs = xscale
        while True:
            mask, cap_top, base = gfx.text_mask(text, font, xs, track)
            if mask.width + 2 * len(rings) <= bw or xs < 0.45:
                break
            xs -= 0.02
        if mask.width + 2 * len(rings) > bw:
            raise SystemExit(f"{text!r} does not fit {bw}")
        r = len(rings)
        x0 = bx + {"l": r, "r": bw - mask.width - r}.get(align, (bw - mask.width) // 2)
        y0 = by + (bh - (base - cap_top)) // 2 - cap_top + dy
        layers = gfx.lettering((self.W, self.H), mask, (x0, y0), ink, [top] if top else [], list(rings), shadow, shoff)
        for colour, m in layers:
            mp = m.load()
            for y in range(self.H):
                for x in range(self.W):
                    if mp[x, y]:
                        self.put(x, y, colour)
        return xs

    def save(self):
        self.out.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(self.out)


SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/network_data"


def view_png(stem, name):
    return SRC / stem / f"Bg__{stem}.{name}.png"


def out_png(stem, name):
    return OUT / f"Bg__{stem}.{name}.png"


# ------------------------------------------------------------------ 1. type badges (OBJ)
# cell, English, palette, ink colour, grey border colour
BADGES = [
    ("c04", "Tsundere", 2, 0x6, 0x1),
    ("c05", "Peppy", 2, 0x2, 0x1),
    ("c06", "Moe", 2, 0x7, 0x1),
    ("c07", "Graceful", 3, 0x2, 0x3),
    ("c08", "Cool", 3, 0x5, 0x3),
    ("c09", "Mystic", 3, 0x4, 0x3),
]
DISC_W = 24  # the disc is 24 px wide (x 0..23), centre 11.5


def badges():
    for cell, text, pal, ink, edge in BADGES:
        stem = "network_datamanagement_obj_m"
        img = Image.open(view_png(stem, cell))  # always start from the retail view
        W, H = img.size
        px = img.load()
        for y in range(H):
            for x in range(12, DISC_W):
                px[x, y] = px[DISC_W - 1 - x, y]
            for x in range(DISC_W, W):
                px[x, y] = 0
        white, grey, col = pal * 16 + 0xF, pal * 16 + edge, pal * 16 + ink
        for size in (10, 9):
            mask, cap_top, base = gfx.text_mask(text, f"LiberationSans-Bold.ttf@{size}", 1.0)
            pw = mask.width + 4
            right = W - 3
            left = right - pw + 1
            if left >= 2:
                break
        else:
            raise SystemExit(f"{cell}: {text} does not fit")
        d = ImageDraw.Draw(img)
        d.rectangle((left - 1, 8, right + 1, 22), fill=white)
        d.rectangle((left, 9, right, 21), fill=grey)
        d.rectangle((left + 1, 10, right - 1, 20), fill=white)
        for x, y in ((left, 9), (right, 9), (left, 21), (right, 21)):
            px[x, y] = white
        y0 = 10 + (11 - (base - cap_top)) // 2 - cap_top
        mp = mask.load()
        for y in range(mask.height):
            for x in range(mask.width):
                if mp[x, y]:
                    px[left + 2 + x, y0 + y] = col
        img.save(out_png(stem, cell))


# ------------------------------------------------------------------ 2. BG captions
def m3():
    """Bg/network_datamanagement_bg_m3: parameter names on the rainbow bars, Fans heading, six type pills."""
    stem = "network_datamanagement_bg_m3"
    a = Art(view_png(stem, "m"), out_png(stem, "m"))
    font = "LilitaOne-Regular.ttf@12"
    bars = [68, 86, 104, 122, 140, 158]
    inks = ["9c8400", "299431", "216bad", "3939ad", "ad397b", "8439ad"]
    left = ["Strength", "Stamina", "Etiquette", "Smarts", "Expression", "Imagination"]
    right = ["Pride", "Freshness", "Kindness", "Diligence", "Sweetness", "Cuteness"]
    for top, ink, l, r in zip(bars, inks, left, right):
        # NOTE: the English names are longer than the 3-4 kana they replace, so they cover bar tiles that are shared
        # with every blank bar tile; those need private copies (26 new tiles in this BG tile file). Keeping the
        # lettering inside the Japanese footprint (32-48 px) would mean abbreviating Imagination, Freshness, ...
        a.interp((3, top + 1, 59, 15))
        a.interp((64, top + 1, 68, 15))
        a.label(l, font, (4, top + 1, 52, 14), hexrgb(ink))
        a.label(r, font, (66, top + 1, 56, 14), hexrgb(ink))
    # Fans heading: restore the tab edge and the empty air above it, then letter
    for y in range(176, 202):
        for x in range(8, 63):
            if y < 189:
                a.put(x, y, None)
            elif y == 189:
                a.put(x, y, (0xbd, 0xbd, 0xbd))
            elif y == 190:
                a.put(x, y, (0xe7, 0xe7, 0xe7))
            else:
                a.put(x, y, (255, 255, 255))
    a.label("Fans", "TitanOne-Regular.ttf@16", (10, 181, 50, 17), (255, 255, 255), top=(255, 247, 214),
            rings=[(247, 165, 0), (247, 165, 0)], shadow=(140, 132, 132))
    # type pills
    pills = [  # x, y-top of pill, fill, ink, text
        (14, 203, "ffffde", "b89c00", "Tsundere"), (14, 218, "efffef", "3a9c42", "Peppy"),
        (14, 233, "eff7ff", "3a76c0", "Graceful"), (102, 203, "efefff", "6e6ee8", "Cool"),
        (102, 218, "ffeff7", "f0589e", "Moe"), (102, 233, "f7efff", "a864e0", "Mystic"),
    ]
    for x, top, fill, ink, text in pills:
        a.flat((x, top + 2, 75, 10), hexrgb(fill))
        a.label(text, "LilitaOne-Regular.ttf@11", (x, top + 1, 75, 12), hexrgb(ink), align="l")
    a.save()


WHITE = (255, 255, 255)
ORANGE = (255, 165, 0)
ORANGE_HI = (255, 200, 80)


def subtitle(stem, name, rect, text, font="LilitaOne-Regular.ttf@11", ink=ORANGE, hi=ORANGE_HI, outname=None):
    """The small kana gloss under a DATA xxx logo: it sits in a white blob with the logo's brown outline, so
    whiten the blob's inside and letter the English there in the logo orange."""
    a = Art(view_png(stem, name), out_png(stem, outname or name))
    subtitle_on(a, rect, text, font, ink)
    a.save()


def subtitle_on(a, rect, text, font="LilitaOne-Regular.ttf@11", ink=ORANGE):
    a.flat(rect, WHITE)
    a.label(text, font, rect, ink, top=None)


def tactics():
    """Bg/network_datamanagement_bg_s4 over bg_s6: the white tab caption and the olive question."""
    stem = "network_datamanagement_bg_s4"
    name = "m=Bg__network_datamanagement_bg_s6"
    a = Art(view_png(stem, name), out_png(stem, name))
    a.flat((9, 47, 52, 9), hexrgb("ff9c00"))
    a.label("Tactics", "LilitaOne-Regular.ttf@11", (9, 47, 52, 9), WHITE)
    a.interp((24, 62, 144, 16))
    a.label("Which tactic will you use?", "LilitaOne-Regular.ttf@14", (24, 62, 144, 16), hexrgb("847321"),
            rings=[WHITE], shadow=hexrgb("ad9c6b"), dy=-1)
    a.save()


def nearby():
    """Bg/network_dataget_obj_s c01 (受信可能なスポット) and c02 (受信可能な相手) share their first 88 px of tiles
    (受信可能な), so the English must be identical there too: "Nearby" fills x 0..87 in both, and only the second
    word differs (Spots in c01's own 72 px, Users in c02's own 40 px)."""
    stem = "network_dataget_obj_s"
    for cell, word, box in (("c01", "Spots", (88, 3, 72, 15)), ("c02", "Users", (88, 3, 40, 15))):
        a = Art(SRC / stem / f"Bg__{stem}.{cell}.png", OUT / f"Bg__{stem}.{cell}.png", fixedpal=2)
        for y in range(a.H):
            for x in range(a.W):
                a.put(x, y, None)
        c = lambda i: a.pal[32 + i]
        for text, bx, al in (("Nearby", (0, 3, 88, 15), "r"), (word, box, "l")):
            a.label(text, "LilitaOne-Regular.ttf@20", bx, c(0xf), top=c(0xe), rings=[c(9), c(8)], shadow=c(3), align=al)
        a.save()


def clip_footprint(group):
    """Button cells (TSV rows with `paper under:N`): the first N OBJs hold the old lettering and the rest hold the
    plate, which several buttons (OK/Back, normal/disabled, ...) share tile for tile. English pixels the importer
    would have to put into a plate tile (outside the old lettering's footprint) force a private copy of the plate
    (new tiles, which push other graphics out of VRAM), so every such pixel goes back to the original (plate)
    value. Run after `gfx.py render <group>`; the group scripts call it last."""
    n_clipped = 0
    files = gfx.retail_files()
    for line in (ROOT / f"gfx/{group}.tsv").read_text(encoding="utf8").split("\n")[1:]:
        f = line.split("\t")
        if len(f) < 17 or not f[4].startswith("under:") or ":c" not in f[2]:
            continue
        key, vid = f[2].split(":", 1)
        stem = key.replace("Bg/", "")
        n = f"Bg__{stem}.{vid}.png"
        enp = ROOT / "gfx/out" / group / n
        if not enp.exists():
            continue
        view = gfx.View(files, key, vid)
        prime = gfx.primary(files, key)
        en = Image.open(enp).transpose(Image.Transpose.ROTATE_270)
        ex = en.load()
        mask = 15 if prime.bpp == 4 else 255
        first_plate = int(f[4][6:])
        for _ in range(6):
            canvas = [[ex[X, Y] for X in range(en.width)] for Y in range(en.height)]
            view.demands(canvas)
            fixes = {}
            for k, (c, cx, cy, hf, vf) in enumerate(view.layout):
                if k < first_plate:
                    continue
                for i, ((p, _), d) in enumerate(zip(prime.positions(c.t, c.w, c.h, True), c.demand)):
                    if d is not None and prime.px[p] != d:
                        old = prime.px[p]
                        fixes[view._canvas_xy(c, cx, cy, hf, vf, i % c.w, i // c.w)] = (c.pal << 4 | old) if old else 0
            if not fixes:
                break
            for (X, Y), v in fixes.items():
                ex[X, Y] = v
                n_clipped += 1
        en.transpose(Image.Transpose.ROTATE_90).save(enp)
    return n_clipped


def main():
    badges()
    m3()
    tactics()
    subtitle("network_datamanagement_bg_s", "m", (131, 26, 51, 8), "Manage")
    subtitle("network_datamanagement_bg_s2", "m", (129, 27, 53, 7), "Data List")
    subtitle("network_datamanagement_bg_s2", "m=Bg__network_datamanagement_bg_s5", (134, 27, 47, 7), "Send Data")
    subtitle("network_datamanagement_bg_s3", "m", (117, 28, 67, 7), "Versus Data")
    subtitle("network_dataget_bg_s", "m", (131, 26, 51, 8), "Receive")
    subtitle("network_dataget_bg_s", "m=Bg__network_dataget_bg_s4", (131, 26, 51, 8), "Receive")
    subtitle("network_dataget_bg_s2", "m", (131, 26, 51, 8), "Receive")
    nearby()
    clip_footprint("network_data")


if __name__ == "__main__":
    main()
