"""Graphics text pipeline: extract retail Nitro art to upright indexed PNGs, render English, import it back.

  python -X utf8 tools/gfx.py extract Bg/title_obj_m [--out DIR] [--view c05]
  python -X utf8 tools/gfx.py render title_menu          # gfx/title_menu.tsv -> gfx/out/title_menu/*.png
  python -X utf8 tools/gfx.py import [--group G]         # dry run on the retail ROM: lists changed files and tiles
  python -X utf8 tools/gfx.py roundtrip Bg/title_obj_m ..  # extract + import with no edits must be byte-identical

A *view* is one picture of a tile file (NCGR, its linear twin NCBR and any byte-identical copy):
  ASSET:cNN     cell NN of Cell/<stem>.NCER (OBJ), objects composed as the game draws them
  ASSET:m       Bg/<stem>.NSCR drawn with the tiles (BG); ASSET:m=Bg/other_map for a map that borrows the tiles
  ASSET:t       the bare tile sheet (no map or cells), palette 0
PNG name = view id with "/" -> "__" and ":" -> ".", e.g. Bg__title_obj_m.c05.png, Bg__adv_bg_m.m=Bg__adv_m.png.

PNGs are mode P, upright as the player holds the DS (stored art is rotated; we rotate 90 degrees), 256-entry
palette from the NCLR. Pixel value = palette*16 + colour for 4bpp art (the OBJ attr2 / map entry palette), the
colour itself for 8bpp. Colour 0 of any palette is transparent / backdrop.

Import (build.py calls apply(rom)) reads every gfx/out/*/*.png, groups them by tile file and re-encodes the tiles:
every map entry / OBJ of every view of that file is a consumer that demands pixels (the PNG where one exists, the
original picture otherwise, so nothing outside the PNGs can change). Compatible demands are written in place; a
consumer whose demand clashes with others on a shared tile gets a fresh copy appended to the file and its map
entry / attr2 tile number repointed (flips and palettes kept). The NCGR, its NCBR twin and identical copies are
kept in step. Unchanged PNGs give byte-identical files.
"""
import argparse
import csv
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
OUT = GFX / "out"
FONTS = ROOT / "fonts"
SIZES = ((8, 8), (16, 16), (32, 32), (64, 64),
         (16, 8), (32, 8), (32, 16), (64, 32),
         (8, 16), (8, 32), (16, 32), (32, 64))


class GfxError(Exception):
    pass


# ---------------------------------------------------------------- Nitro files

class Char:
    """NCGR/NCBR pixel store: one colour index per pixel in storage order."""

    def __init__(self, name, data):
        self.name, self.data = name, data
        (self.rows, self.cols, depth, self.mapping, self.linear,
         self.size, self.start) = struct.unpack_from("<HHIIIII", data, 24)
        if data[:4] != b"RGCN" or depth not in (3, 4):
            raise GfxError(f"{name}: not a 4/8bpp RGCN")
        self.bpp = 4 if depth == 3 else 8
        raw = data[24 + self.start:24 + self.start + self.size]
        if self.bpp == 4:
            self.px = bytearray(p for x in raw for p in (x & 15, x >> 4))
        else:
            self.px = bytearray(raw)
        self.obj = self.rows == 0xFFFF

    @property
    def ntiles(self):
        return len(self.px) // 64

    def positions(self, t, w, h, obj):
        """Storage position and grouping unit of each pixel of a w x h picture starting at tile t, row-major."""
        out = []
        if self.linear and obj:
            for y in range(h):
                for x in range(w):
                    p = t * 64 + y * w + x
                    out.append((p, p // 64))
        elif self.linear:
            span = self.cols * 8
            tx, ty = t % self.cols, t // self.cols
            for y in range(h):
                for x in range(w):
                    out.append(((ty * 8 + y) * span + tx * 8 + x, t))
        else:
            k = w // 8
            for y in range(h):
                for x in range(w):
                    u = t + (y // 8) * k + x // 8
                    out.append((u * 64 + (y % 8) * 8 + x % 8, u))
        return out

    def encode(self, px):
        if self.bpp == 4:
            raw = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
        else:
            raw = bytes(px)
        d = bytearray(self.data)
        body = 24 + self.start
        grow = len(raw) - self.size
        d[body:body + self.size] = raw
        if grow:
            struct.pack_into("<I", d, 8, struct.unpack_from("<I", d, 8)[0] + grow)
            struct.pack_into("<I", d, 0x14, struct.unpack_from("<I", d, 0x14)[0] + grow)
            struct.pack_into("<I", d, 0x28, len(raw))
            if not self.obj and self.cols and len(px) % (self.cols * 64) == 0:
                struct.pack_into("<H", d, 0x18, len(px) // (self.cols * 64))
        return bytes(d)


def palette(files, key):
    """256 RGB triples from the NCLR that goes with ASSET (same stem, or the stem without its last characters)."""
    stem = key
    cands = [stem, stem[:-1], stem[:-2], stem.rstrip("0123456789_"), stem.rstrip("0123456789_")[:-1]]
    for c in cands:
        data = files.get(c + ".NCLR")
        if data:
            size, off = struct.unpack_from("<II", data, 0x20)
            cols = [c for c, in struct.iter_unpack("<H", data[0x18 + off:0x18 + off + size][:512])]
            break
    else:
        cols = [(i % 16) * 0x421 * 2 for i in range(256)]
    rgb = []
    for c in (cols + [0] * 256)[:256]:
        rgb += [((c >> s) & 31) << 3 | ((c >> s) & 31) >> 2 for s in (0, 5, 10)]
    return rgb


# ---------------------------------------------------------------- views

class Consumer:
    """One map entry or one OBJ: shows w x h pixels starting at tile t; ref says how to repoint it."""
    __slots__ = ("view", "t", "w", "h", "pal", "ref", "demand", "obj")

    def __init__(self, view, t, w, h, pal, ref, obj):
        self.view, self.t, self.w, self.h, self.pal, self.ref, self.obj = view, t, w, h, pal, ref, obj
        self.demand = None


class View:
    def __init__(self, files, key, vid):
        self.key, self.vid = key, vid
        self.prime = self.char = primary(files, key)
        self.pal = palette(files, key)
        stem = key.split("/")[-1]
        self.consumers = []
        if vid.startswith("c"):
            self.kind = "cell"
            self.src = "Cell/" + stem + ".NCER"
            self._cell(files[self.src], int(vid[1:]))
        elif vid.startswith("m"):
            self.kind = "map"
            self.src = vid[2:] + ".NSCR" if vid.startswith("m=") else key + ".NSCR"
            self._map(files[self.src])
        elif vid == "t":
            self.kind = "sheet"
            self.src = None
            ch = self.prime
            cols = 32 if ch.obj or not ch.cols else ch.cols
            n = ch.ntiles
            self.size = (cols * 8, (n + cols - 1) // cols * 8)
            self.layout = []
            for t in range(n):
                c = Consumer(self, t, 8, 8, 0, None, False)
                self.consumers.append(c)
                self.layout.append((c, t % cols * 8, t // cols * 8, 0, 0))
        else:
            raise GfxError(f"bad view {vid}")

    @property
    def id(self):
        return f"{self.key}:{self.vid}"

    def _map(self, nscr):
        w, h = struct.unpack_from("<HH", nscr, 24)
        size = struct.unpack_from("<I", nscr, 32)[0]
        self.size = (w, h)
        self.layout = []
        n = self.prime.ntiles
        for i in range(min(size // 2, (w // 8) * (h // 8))):
            off = 36 + i * 2
            u = struct.unpack_from("<H", nscr, off)[0]
            t = u & 1023
            if t >= n:
                continue
            c = Consumer(self, t, 8, 8, u >> 12, (self.src, off), False)
            self.consumers.append(c)
            self.layout.append((c, i * 8 % w, i * 8 // w * 8, u >> 10 & 1, u >> 11 & 1))

    def _cell(self, ncer, index):
        count, ext, off, mapping = struct.unpack_from("<HHII", ncer, 24)
        if index >= count:
            raise GfxError(f"{self.src} has {count} cells, not {index}")
        if mapping > 3:
            raise GfxError(f"{self.src}: 2D OBJ mapping unsupported")
        self.shift = mapping
        self.unit = self.char.bpp // 4
        stride = 16 if ext else 8
        base = 24 + off + count * stride
        n, _, pos = struct.unpack_from("<HHI", ncer, 24 + off + index * stride)
        objs = []
        for j in range(n):
            o = base + pos + j * 6
            a, b, c = struct.unpack_from("<HHH", ncer, o)
            w, h = SIZES[(a >> 14) * 4 + (b >> 14)]
            x, y = ((b + 256) % 512) - 256, ((a + 128) % 256) - 128
            t = ((c & 1023) << mapping) // self.unit
            hf, vf = (0, 0) if a & 256 else (b >> 12 & 1, b >> 13 & 1)
            if t * 64 + w * h > len(self.prime.px):
                continue
            con = Consumer(self, t, w, h, c >> 12, (self.src, o + 4), True)
            objs.append((con, x, y, hf, vf))
        if not objs:
            raise GfxError(f"{self.id}: empty cell")
        left, top = min(o[1] for o in objs), min(o[2] for o in objs)
        self.left, self.top = left, top
        self.size = (max(o[1] + o[0].w for o in objs) - left, max(o[2] + o[0].h for o in objs) - top)
        self.layout = [(c, x - left, y - top, hf, vf) for c, x, y, hf, vf in objs]
        self.consumers = [o[0] for o in self.layout]

    left = top = 0

    @property
    def origin(self):
        """Upright position of the cell's OAM origin (0, 0): a stored x range [a, b) lands on rows [Oy-b, Oy-a)."""
        return (-self.top, self.size[0] + self.left)

    # pixel (x, y) inside a consumer's own picture -> canvas coordinates
    @staticmethod
    def _canvas_xy(c, cx, cy, hf, vf, x, y):
        return cx + (c.w - 1 - x if hf else x), cy + (c.h - 1 - y if vf else y)

    def render(self, char=None, skip=0):
        """Canvas (unrotated, as stored) as a list of rows of full palette indices; skip drops the first OBJs."""
        char = char or self.prime
        W, H = self.size
        canvas = [[0] * W for _ in range(H)]
        hi = 16 if char.bpp == 4 else 0
        for c, cx, cy, hf, vf in reversed(self.layout[skip:]):
            pos = char.positions(c.t, c.w, c.h, c.obj)
            for i, (p, _) in enumerate(pos):
                v = char.px[p]
                if c.obj and not v:
                    continue
                X, Y = self._canvas_xy(c, cx, cy, hf, vf, i % c.w, i // c.w)
                canvas[Y][X] = c.pal * hi + v
        return canvas

    def image(self, skip=0):
        W, H = self.size
        img = Image.new("P", (W, H))
        img.putdata([v for row in self.render(skip=skip) for v in row])
        img.putpalette(self.pal)
        return img.transpose(Image.Transpose.ROTATE_90)

    def demands(self, canvas):
        """Fill each consumer's demand (list of colour or None per own pixel) from a desired canvas."""
        bpp4 = self.prime.bpp == 4
        W, H = self.size
        orig = self.render()

        def split(v):
            return (v & 15, v >> 4) if bpp4 else (v, None)

        if self.kind != "cell":
            for c, cx, cy, hf, vf in self.layout:
                d = []
                for y in range(8):
                    for x in range(8):
                        X, Y = self._canvas_xy(c, cx, cy, hf, vf, x, y)
                        low, pal = split(canvas[Y][X])
                        if low and pal is not None and pal != c.pal and self.kind == "map":
                            raise GfxError(f"{self.id}: pixel ({X},{Y}) stored uses palette {pal}, "
                                           f"map entry has palette {c.pal}")
                        d.append(low)
                c.demand = d
            return
        # OBJ: who covers each canvas pixel, and who shows it in the original
        cover = {}
        for k, (c, cx, cy, hf, vf) in enumerate(self.layout):
            pos = self.prime.positions(c.t, c.w, c.h, True)
            for i, (p, _) in enumerate(pos):
                X, Y = self._canvas_xy(c, cx, cy, hf, vf, i % c.w, i // c.w)
                cover.setdefault((X, Y), []).append((k, i, self.prime.px[p]))
        for c, *_ in self.layout:
            c.demand = [None] * (c.w * c.h)
        for (X, Y), objs in cover.items():
            v = canvas[Y][X]
            low, pal = split(v)
            if v == orig[Y][X] or (not low and not orig[Y][X] & (15 if bpp4 else 255)):
                # unchanged: the visible owner keeps its pixel, objects above stay clear
                for k, i, old in objs:
                    self.layout[k][0].demand[i] = old
                    if old:
                        break
                continue
            if not low:
                for k, i, _ in objs:
                    self.layout[k][0].demand[i] = 0
                continue
            def fits(n):
                return pal is None or self.layout[objs[n][0]][0].pal == pal
            # an OBJ underneath that already holds this colour (text cleared to reveal the button), else the
            # visible owner, else the topmost OBJ in the right palette
            owner = next((n for n, (k, i, old) in enumerate(objs) if old == low and fits(n)), None)
            if owner is None:
                vis = next((n for n, (k, i, old) in enumerate(objs) if old), None)
                owner = vis if vis is not None and fits(vis) else next(
                    (n for n in range(len(objs)) if fits(n)), None)
            if owner is None:
                raise GfxError(f"{self.id}: pixel ({X},{Y}) uses palette {pal}; no OBJ there has it")
            k, i, _ = objs[owner]
            for n in range(owner):
                kk, ii, _ = objs[n]
                self.layout[kk][0].demand[ii] = 0
            self.layout[k][0].demand[i] = low
        for (X, Y) in ((x, y) for y in range(H) for x in range(W)):
            if (X, Y) not in cover and canvas[Y][X] & (15 if bpp4 else 255):
                raise GfxError(f"{self.id}: pixel ({X},{Y}) drawn where no OBJ covers the cell")


def primary(files, key):
    """The tile file the game draws from: the linear NCBR for OBJ sheets that have one, else the NCGR."""
    g, b = files.get(key + ".NCGR"), files.get(key + ".NCBR")
    if b and (not g or struct.unpack_from("<H", b, 24)[0] == 0xFFFF):
        return Char(key + ".NCBR", b)
    return Char(key + ".NCGR", g)


# Maps that have an NCGR of their own but draw with another bank's tiles; their own "m" view is garbage and unused.
# shop_bg_s1.NSCR is the dress-shop buy screen, drawn with shop_bg_s0 tiles (its own view overflows 1024 tiles).
FOREIGN_MAPS = {
    "Bg/shop_bg_s1": "Bg/shop_bg_s0",
    # credits roll pages (matched against the retail roll frames)
    "Bg/end_bg3d_l": "Bg/end_bg3c_l", "Bg/end_bg3d_r": "Bg/end_bg3a_r", "Bg/end_bg3e_r": "Bg/end_bg3a_r",
    "Bg/end_bg3f_l": "Bg/end_bg3d_l", "Bg/end_bg3g_l": "Bg/end_bg3f_l", "Bg/end_bg3g_r": "Bg/end_bg3c_r",
    "Bg/end_bg3h_l": "Bg/end_bg3c_r", "Bg/end_bg3h_r": "Bg/end_bg3c_r", "Bg/end_bg3i_l": "Bg/end_bg3g_l",
    "Bg/end_bg3i_r": "Bg/end_bg3j_r", "Bg/end_bg3j_l": "Bg/end_bg3g_l", "Bg/end_bg3j_r": "Bg/end_bg3d_r",
    "Bg/end_bg3k_l": "Bg/end_bg3h_l", "Bg/end_bg3l_l": "Bg/end_bg3h_l", "Bg/end_bg3m_l": "Bg/end_bg3i_l",
    "Bg/end_bg3n_l": "Bg/end_bg3i_l",
}
# Banks whose bare tile sheet also holds art no map shows at rest: adv_bg_m keeps the 22 location strips the
# engine copies into the top-screen map at run time, so the sheet ("t") is a view beside its maps.
# myroom_bg_s1-3 keep the six TYPE badges (tiles 480+), which the game patches into the map at run time;
# rentalshop_bg_m keeps the twelve type bars (colour and pale) it copies into the POW panel.
# shop_bg_s1 keeps the item-quantity prompts (tiles 0x1DA+, 18x2 each) the game writes over the s3 popup.
SHEET_TOO = {"Bg/adv_bg_m", "Bg/myroom_bg_s1", "Bg/myroom_bg_s2", "Bg/myroom_bg_s3", "Bg/rentalshop_bg_m",
             "Bg/status_bg_m",  # status_bg_m: the same six TYPE badges for the status screen
             "Bg/shop_bg_s1"}


def views_of(files, key):
    """Every view id that draws from ASSET's tiles: all cells of its NCER, its NSCR and borrowed maps."""
    stem = key.split("/")[-1]
    out = []
    ncer = files.get("Cell/" + stem + ".NCER")
    if ncer:
        count = struct.unpack_from("<H", ncer, 24)[0]
        out += [f"c{i:02}" for i in range(count)]
    if key + ".NSCR" in files and key not in FOREIGN_MAPS:
        out.append("m")
    for name in files:
        if name.endswith(".NSCR") and name[:-5] != key and name[:-5] + ".NCGR" not in files \
                and borrowed_bank(name[:-5]) == key:
            out.append("m=" + name[:-5])
    out += ["m=" + m for m, bank in FOREIGN_MAPS.items() if bank == key and m + ".NSCR" in files]
    if not out or key in SHEET_TOO:
        out.append("t")
    return out


def borrowed_bank(map_key):
    """Tile bank a map without its own NCGR borrows (same rules as recon_art.alternate_maps)."""
    aliases = {
        "adv_m": "adv_bg_m", "adv_s": "adv_bg_s", "config_s": "config_bg_s",
        "network_s": "network_bg_s", "setup_s": "setup_bg_s", "today_s": "today_bg",
        "contest_exp_bg_m2": "contest_exp_bg_m", "contest_res_bg_s2": "contest_res_bg_s1",
        "contest_res_bg_s3": "contest_res_bg_s1", "network_dataget_bg_s4": "network_dataget_bg_s",
        "network_datamanagement_bg_s5": "network_datamanagement_bg_s2",
        "network_datamanagement_bg_s6": "network_datamanagement_bg_s4",
        "shop_bg_s2": "shop_bg_s1", "shop_bg_s3": "shop_bg_s1", "shop_win_s": "shop_win",
        "konami_logo": "KONAMI_logo",
        # credits roll: each map matched to the bank it really draws with against the retail roll frames
        # (work/qa/credits_roll; tools/gfx_credits.py has the measurement notes)
        "end_bg3a2_l": "end_bg3a_l", "end_bg3b_l": "end_bg3a_l", "end_bg3d2_r": "end_bg3b2_r",
        "end_bg3e_l": "end_bg3d_l", "end_bg3l_r": "end_bg3d_r", "end_bg3m_r": "end_bg3e_r", "end_bg3n_r": "end_bg3j_l",
        "end_bg3p_l": "end_bg3j_l", "end_bg3p_r": "end_bg3f_r", "end_bg3q_l": "end_bg3k_l", "end_bg3q_r": "end_bg3f_r",
        "end_bg3r_l": "end_bg3k_l", "end_bg3r_r": "end_bg3g_r", "end_bg3s_l": "end_bg3l_l", "end_bg3s_r": "end_bg3g_r",
        "end_bg3t_l": "end_bg3l_l", "end_bg3t_r": "end_bg3h_r", "end_bg3u_l": "end_bg3m_l", "end_bg3u_r": "end_bg3h_r",
        "end_bg3v_l": "end_bg3m_l", "end_bg3v_r": "end_bg3i_r", "end_bg3w_l": "end_bg3n_l", "end_bg3w_r": "end_bg3k_r",
    }
    name = map_key.split("/")[-1]
    bank = aliases.get(name, name[:-1])
    if name.startswith("myroom_s"):
        bank = "myroom_bg_s" + name[-1]
    elif name.startswith("contest_vs_bg"):
        bank = "contest_vs_bg2"
    elif name.startswith(("end_bg1_", "end_bg2_")):
        bank = name[:-2]
    elif name in ("contest_main_bg_s11", "contest_main_bg_s12"):
        bank = "contest_main_bg_s0"  # the strategy panel: no chara11/12 bank exists
    elif name.startswith(("contest_main_bg_s", "network_fight_bg_s")):
        bank = name[:-3] + "chara" + name[-2:]
    return "Bg/" + bank


def png_name(view_id):
    return view_id.replace("/", "__").replace(":", ".") + ".png"


def view_id_of(path):
    stem = Path(path).name[:-4]
    key, vid = stem.split(".", 1)
    return key.replace("__", "/") + ":" + vid.replace("__", "/")


def split_id(view_id):
    key, vid = view_id.split(":", 1)
    return key, vid


def unique_cells(files, key):
    """Cell views with duplicates (same OBJ list as an earlier cell) dropped."""
    seen, out = set(), []
    for vid in views_of(files, key):
        if not vid.startswith("c"):
            out.append(vid)
            continue
        try:
            v = View(files, key, vid)
        except GfxError:
            continue
        sig = tuple((c.t, c.w, c.h, c.pal, x, y, hf, vf) for c, x, y, hf, vf in v.layout)
        if sig not in seen:
            seen.add(sig)
            out.append(vid)
    return out


# ---------------------------------------------------------------- import

def load_png(path, view):
    img = Image.open(path)
    if img.mode != "P":
        raise GfxError(f"{path}: must be an indexed (mode P) PNG with the extracted palette")
    img = img.transpose(Image.Transpose.ROTATE_270)
    if img.size != view.size:
        raise GfxError(f"{path}: size {img.size} (stored), view is {view.size}")
    data = list(img.tobytes())
    W = img.size[0]
    return [data[y * W:(y + 1) * W] for y in range(img.size[1])]


def plan(files, key, edited):
    """Resolve one tile family. edited: {view id: canvas}. Returns {file name: new bytes} for changed files."""
    prime = primary(files, key)
    views = []
    for vid in views_of(files, key):
        vfull = f"{key}:{vid}"
        try:
            v = View(files, key, vid)
        except GfxError:
            if vfull in edited:
                raise
            continue
        v.demands(edited[vfull] if vfull in edited else v.render())
        views.append(v)
    for vfull in edited:
        if vfull not in {v.id for v in views}:
            raise GfxError(f"{vfull}: not a view of {key}")
    consumers = [c for v in views for c in v.consumers]
    # per unit: list of (consumer, {pos: value})
    units = {}
    for c in consumers:
        per = {}
        for (p, u), d in zip(prime.positions(c.t, c.w, c.h, c.obj), c.demand):
            if d is not None:
                per.setdefault(u, {})[p] = d
        c_units = []
        for u, dem in per.items():
            units.setdefault(u, []).append((c, dem))
            c_units.append(u)
    orig = prime.px
    relocate = set()
    for u, members in units.items():
        same = [m for m in members if all(orig[p] == v for p, v in m[1].items())]
        changed = [m for m in members if m not in same]
        if not changed:
            continue
        groups = []  # [merged demand, members]
        for c, dem in changed:
            for g in groups:
                if all(g[0].get(p, v) == v for p, v in dem.items()):
                    g[0].update(dem)
                    g[1].append(c)
                    break
            else:
                groups.append([dict(dem), [c]])
        keep = None
        sheet = [g for g in groups if any(c.ref is None for c in g[1])]
        if same or sheet:
            for c, _ in changed:
                if c.ref is None and same:
                    raise GfxError(f"{c.view.id}: tile {u} is also used unchanged elsewhere; a sheet can't move")
            keep = sheet[0] if sheet and not same else None
        else:
            keep = max(groups, key=lambda g: len(g[1]))
        for g in groups:
            if g is not keep:
                relocate.update(id(c) for c in g[1])
    moved = [c for c in consumers if id(c) in relocate]
    if any(c.ref is None for c in moved):
        raise GfxError(f"{key}: a sheet tile would need moving")
    fam = family(files, key)
    chars = {name: Char(name, files[name]) for name in fam}
    new_px = {name: bytearray(ch.px) for name, ch in chars.items()}
    written = {name: {} for name in chars}
    for c in consumers:
        if id(c) in relocate:
            continue
        for name, ch in chars.items():
            for (p, _), d in zip(ch.positions(c.t, c.w, c.h, c.obj), c.demand):
                if d is None:
                    continue
                if written[name].get(p, d) != d:
                    raise GfxError(f"{name}: pixel {p} demanded twice differently (shared tiles seen in a "
                                   f"different OBJ shape); redraw both views alike")
                written[name][p] = d
                new_px[name][p] = d
    # relocations: one fresh run per distinct (shape, content); BG maps first reuse an identical tile
    end = prime.ntiles
    fresh = {}
    repoint = {}
    runs = []
    final = new_px[prime.name]
    for c in moved:
        content = tuple(orig[p] if d is None else d
                        for (p, _), d in zip(prime.positions(c.t, c.w, c.h, c.obj), c.demand))
        sig = (c.w, c.h, c.obj, content)
        if sig not in fresh and not c.obj:
            for t in range(prime.ntiles):
                if tuple(final[p] for p, _ in prime.positions(t, 8, 8, False)) == content:
                    fresh[sig] = t
                    break
        if sig not in fresh:
            if c.obj:
                align = max(1, (1 << c.view.shift) // c.view.unit)
                end = -(-end // align) * align
            fresh[sig] = end
            runs.append((c, end))
            end += c.w * c.h // 64
        repoint[c] = fresh[sig]
    if runs:
        c0 = runs[0][0]
        if c0.obj and end * c0.view.unit > 1024 << c0.view.shift:
            raise GfxError(f"{key}: {end} tiles after moving {len(moved)} OBJs; the OBJ mapping holds "
                           f"{(1024 << c0.view.shift) // c0.view.unit}. Draw the views that share tiles alike "
                           f"(e.g. every state of a button) so they stay in place")
        if not c0.obj and end > 1024:
            raise GfxError(f"{key}: {end} tiles after moving map entries; a BG map reaches 1024")
        lin = any(Char(n, files[n]).linear for n in fam if n != prime.name) or prime.linear
        grid = lin and not prime.obj and prime.cols and prime.rows * prime.cols == prime.ntiles
        if grid:
            end = -(-end // prime.cols) * prime.cols
        for name, ch in chars.items():
            if ch.linear and not ch.obj and not grid:
                raise GfxError(f"{name}: can't append tiles to a linear BG bitmap that isn't a full grid")
            new_px[name].extend(b"\0" * (end * 64 - len(new_px[name])))
            for c, t in runs:
                for (p, _), (q, _), d in zip(ch.positions(c.t, c.w, c.h, c.obj),
                                             ch.positions(t, c.w, c.h, c.obj), c.demand):
                    new_px[name][q] = ch.px[p] if d is None else d
    out = {}
    for name, ch in chars.items():
        if new_px[name] != ch.px:
            data = ch.encode(new_px[name])
            for twin in identical(files, name):
                out[twin] = data
    # pointer edits
    edits = {}
    for c, t in repoint.items():
        src, off = c.ref
        buf = edits.setdefault(src, bytearray(files[src]))
        u = struct.unpack_from("<H", buf, off)[0]
        if c.obj:
            field = t * c.view.unit >> c.view.shift
            if field << c.view.shift != t * c.view.unit or field > 1023:
                raise GfxError(f"{src}: tile {t} out of OBJ range ({prime.name} has 1024 tile slots)")
        else:
            field = t
            if field > 1023:
                raise GfxError(f"{src}: tile {t} past the 1024 BG tile limit")
        struct.pack_into("<H", buf, off, (u & ~1023) | field)
    for src, buf in edits.items():
        out[src] = bytes(buf)
    info = {"moved": len(moved), "fresh_tiles": end - prime.ntiles, "tiles": end,
            "views": len(views), "edited": len(edited)}
    if out:
        verify(files, out, key, views, edited)
    return out, info


def verify(files, out, key, views, edited):
    """Re-decode the new files: every edited view must show its PNG exactly, every other view must not change,
    through each tile file of the family (NCGR and NCBR alike)."""
    new = dict(files)
    new.update(out)

    def norm(canvas, bpp):
        if bpp != 4:
            return canvas
        return [[v if v & 15 else 0 for v in row] for row in canvas]
    for v in views:
        bpp = v.prime.bpp
        want = norm(edited.get(v.id) or v.render(), bpp)
        nv = View(new, key, v.vid)
        for name in family(new, key):
            got = norm(nv.render(Char(name, new[name])), bpp)
            if got != want:
                if (len(got), len(got[0])) != (len(want), len(want[0])):
                    raise GfxError(f"{v.id}: re-import check in {name}: size {len(got[0])}x{len(got)} "
                                   f"vs PNG {len(want[0])}x{len(want)}")
                bad = next((x, y) for y in range(len(want)) for x in range(len(want[0])) if got[y][x] != want[y][x])
                raise GfxError(f"{v.id}: re-import check failed in {name} at stored pixel {bad} "
                               f"(got {got[bad[1]][bad[0]]}, want {want[bad[1]][bad[0]]})")


def family(files, key):
    """The primary tile file and its twin when the twin holds the same number of pixels (Bg/map1_obj_m.NCGR is a
    stale 1284-tile copy of the 1376-tile NCBR the game loads, so it is left alone)."""
    prime = primary(files, key)
    out = []
    for name in (key + ".NCGR", key + ".NCBR"):
        if name in files and (name == prime.name or len(Char(name, files[name]).px) == len(prime.px)):
            out.append(name)
    return out


def identical(files, name):
    data = files[name]
    out = [name]
    if name.endswith((".NCGR", ".NCBR")):
        out += [n for n, d in files.items() if n != name and n.endswith((".NCGR", ".NCBR")) and d == data
                and n.rsplit(".", 1)[0] != name.rsplit(".", 1)[0]]
    return out


def collect(files, group=None):
    """{asset key: {view id: canvas}} from gfx/out/*/*.png (or one group)."""
    by_key = {}
    dirs = [OUT / group] if group else sorted(p for p in OUT.glob("*") if p.is_dir())
    for d in dirs:
        for png in sorted(d.glob("*.png")):
            vfull = view_id_of(png)
            key, vid = split_id(vfull)
            view = View(files, key, vid)
            if vfull in by_key.get(key, {}):
                raise GfxError(f"{vfull}: drawn by two groups")
            by_key.setdefault(key, {})[vfull] = load_png(png, view)
    return by_key


def import_all(files, group=None, log=print):
    changes = {}
    for key, edited in collect(files, group).items():
        out, info = plan(files, key, edited)
        for name, data in out.items():
            if name in changes and changes[name] != data:
                raise GfxError(f"{name}: changed by two tile families")
            changes[name] = data
        if log:
            log(f"gfx {key}: {info['edited']} PNGs, {info['views']} views, {info['moved']} consumers moved, "
                f"{info['fresh_tiles']} new tiles ({info['tiles']} total), files: {', '.join(sorted(out)) or 'none'}")
    return changes


def rom_files(rom):
    return {rom.filenames.filenameOf(i): bytes(b) for i, b in enumerate(rom.files)
            if rom.filenames.filenameOf(i)}


def apply(rom, log=print):
    """build.py hook: write every redrawn image in gfx/out/*/ into the ndspy rom."""
    files = rom_files(rom)
    changes = import_all(files, log=log)
    for name, data in changes.items():
        rom.files[rom.filenames.idOf(name)] = data
    return changes


# ---------------------------------------------------------------- render

def font_spec(spec):
    """'class' from gfx/fonts.tsv, or 'File.ttf@size'. Returns (path, size, track)."""
    classes = {}
    table = GFX / "fonts.tsv"
    if table.is_file():
        for row in csv.DictReader(table.open(encoding="utf8"), delimiter="\t"):
            classes[row["class"]] = (row["file"], int(row["size"]), int(row.get("track") or 0))
    if spec in classes:
        name, size, track = classes[spec]
    else:
        name, _, size = spec.partition("@")
        size, track = int(size), 0
    path = FONTS / name
    if not path.is_file():
        raise GfxError(f"{path}: font missing (fonts/ holds the OFL files listed in docs/fonts.md)")
    return path, size, track


def latin9_mask(text, track=None):
    """text_mask for font `latin9`: the in-game glyphs (fonts/latin9.txt), 1 px apart, never scaled.
    A negative `track` also closes the gap between letters whose facing columns do not touch (a tight fit)."""
    import vwf  # tools/ is on sys.path for every gfx entry point

    glyphs = vwf.load()
    img = Image.new("L", (sum(vwf.advance(glyphs[ord(c)]) for c in text), 9), 0)
    x, left = 0, set()  # rows lit in the previous glyph's last column
    for c in text:
        rows = glyphs[ord(c)]
        first = {y for y, row in enumerate(rows) if row[0] == "#"}
        if (track or 0) < 0 and left and not any(abs(a - b) <= 1 for a in left for b in first):
            x -= 1
        for y, row in enumerate(rows):
            for dx, bit in enumerate(row):
                if bit == "#":
                    img.putpixel((x + dx, y), 255)
        x += vwf.advance(rows)
        left = {y for y, row in enumerate(rows) if row[-1] == "#"}
    box = img.getbbox()
    if not box:
        raise GfxError(f"empty text {text!r}")
    return img.crop((box[0], 0, box[2], 9)), 0, 7


def text_mask(text, spec, xscale=1.0, track=None):
    """1-bit text mask (L image, 0/255) cropped to ink horizontally, and the cap top/baseline rows in it."""
    if spec == "latin9":
        return latin9_mask(text, track)
    path, size, ftrack = font_spec(spec)
    track = ftrack if track is None else track
    ss = 1 if xscale == 1 else 4
    font = ImageFont.truetype(str(path), size * ss)
    asc, desc = font.getmetrics()
    width = int(sum(font.getlength(ch) for ch in text) + track * ss * len(text)) + 8 * ss
    img = Image.new("L", (width, asc + desc + 8 * ss), 0)
    draw = ImageDraw.Draw(img)
    if ss == 1:
        draw.fontmode = "1"
    x = 4 * ss
    for ch in text:
        draw.text((x, 4 * ss), ch, font=font, fill=255)
        x += font.getlength(ch) + track * ss
    ref = Image.new("L", img.size, 0)
    rd = ImageDraw.Draw(ref)
    if ss == 1:
        rd.fontmode = "1"
    rd.text((4 * ss, 4 * ss), "H", font=font, fill=255)
    if ss > 1:
        size2 = (max(1, round(img.width * xscale / ss)), round(img.height / ss))
        img = img.resize(size2, Image.Resampling.BOX).point(lambda v: 255 if v >= 112 else 0)
        ref = ref.resize(size2, Image.Resampling.BOX).point(lambda v: 255 if v >= 112 else 0)
    box = img.getbbox()
    if not box:
        raise GfxError(f"empty text {text!r}")
    _, cap_top, _, base = ref.getbbox()
    img = img.crop((box[0], 0, box[2], img.height))
    return img, cap_top, base


def idx(s):
    """Palette index: '5:d' (palette 5, colour 0xd), or a plain number (93, 0x5d)."""
    s = s.strip()
    if ":" in s:
        p, c = s.split(":")
        return int(p) * 16 + int(c, 16)
    return int(s, 0)


def idxs(s):
    return [idx(v) for v in s.split(",") if v.strip()] if s and s.strip() else []


def rects(s, origin=(0, 0)):
    """'x,y,w,h;x,y,w,h' in upright pixels; a leading @ makes one rect relative to the cell's OAM origin."""
    out = []
    for part in (s or "").split(";"):
        part = part.strip()
        if not part:
            continue
        rel = part.startswith("@")
        v = [int(n, 0) for n in part.lstrip("@").split(",")]
        if len(v) != 4:
            raise GfxError(f"rect {part!r}: need x,y,w,h")
        if rel:
            v[0] += origin[0]
            v[1] += origin[1]
        out.append(tuple(v))
    return out


def dilate(mask, k):
    """Grow a 0/255 L mask by k pixels (8-neighbour steps)."""
    for _ in range(k):
        mask = mask.filter(ImageFilter.MaxFilter(3))
    return mask


def lettering(size, mask, at, ink, top=(), rings=(), shadow=None, shoff=(0, 2)):
    """Layers for one label on a canvas of `size`: [(colour, L mask)], drawn in order.
    ink fills the glyphs, top[n] replaces it on the n-th pixel row of every stroke from its top edge, rings are
    1-px outlines from the inside out, shadow is the outermost outline shape moved by shoff, drawn first."""
    full = Image.new("L", size, 0)
    full.paste(mask, at)
    grown = [full]
    for _ in rings:
        grown.append(dilate(grown[-1], 1))
    layers = []
    if shadow is not None:
        sh = Image.new("L", size, 0)
        sh.paste(grown[-1], shoff)
        layers.append((shadow, sh))
    for colour, m in reversed(list(zip(rings, grown[1:]))):
        layers.append((colour, m))
    layers.append((ink, full))
    if top:
        fp = full.load()
        for n, colour in enumerate(top):
            m = Image.new("L", size, 0)
            mp = m.load()
            for y in range(size[1]):
                for x in range(size[0]):
                    if fp[x, y] and all(y - j - 1 >= 0 and fp[x, y - j - 1] for j in range(n)) \
                            and (y - n - 1 < 0 or not fp[x, y - n - 1]):
                        mp[x, y] = 255
            layers.append((colour, m))
    return layers


def seal(img, areas, rings, shadow, shoff, colour_mask):
    """Close art cut open by a clear: grow 1-px rings (then a shadow) from the art left outside, inside areas."""
    W, H = img.size
    px = img.load()
    inside = Image.new("L", img.size, 0)
    for x0, y0, w, h in areas:
        inside.paste(255, (x0, y0, x0 + w, y0 + h))
    ip = inside.load()

    def solid():
        m = Image.new("L", img.size, 0)
        m.putdata([255 if v & colour_mask else 0 for v in img.tobytes()])
        return m
    for colour in rings:
        base = solid()
        grown = dilate(base, 1).load()
        bp = base.load()
        for y in range(H):
            for x in range(W):
                if grown[x, y] and not bp[x, y] and ip[x, y]:
                    px[x, y] = colour
    if shadow and shadow.strip():
        base = solid()
        bp = base.load()
        for y in range(H):
            for x in range(W):
                sx, sy = x - shoff[0], y - shoff[1]
                if ip[x, y] and not bp[x, y] and 0 <= sx < W and 0 <= sy < H and bp[sx, sy]:
                    px[x, y] = idx(shadow)


def draw_row(img, row, view=None):
    """Clear the row's rects and letter its English into an upright P image, in place."""
    W, H = img.size
    px = img.load()
    origin = view.origin if view is not None else (0, 0)
    paper = (row.get("paper") or "").strip()
    under = None
    if paper.startswith("under:"):
        if view is None or view.kind != "cell":
            raise GfxError(f"{row['id']}: paper under:N works on cell views only")
        under = view.image(skip=int(paper[6:])).load()
    keep = set(idxs(row.get("keep", "")))
    cleared = rects(row.get("clear", ""), origin)
    for x0, y0, w, h in cleared:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if 0 <= x < W and 0 <= y < H and px[x, y] not in keep:
                    px[x, y] = under[x, y] if under else idx(paper)
    if (row.get("seal") or "").strip():
        seal(img, cleared, idxs(row["seal"]), row.get("sealshadow"),
             tuple(int(v) for v in (row.get("shoff") or "0,2").split(",")),
             15 if view is None or view.prime.bpp == 4 else 255)
    text = row.get("en", "")
    if not text:
        return
    (bx, by, bw, bh), = rects(row["box"], origin)
    xscale = float(row.get("xscale") or 1)
    track = int(row["track"]) if row.get("track") else None
    mask, cap_top, base = text_mask(text, row["font"], xscale, track)
    rings = idxs(row.get("rings", ""))
    if mask.width + 2 * len(rings) > bw:
        raise GfxError(f"{row['id']}: {text!r} is {mask.width} px wide plus {len(rings)} px rings, box {bw}; "
                       "condense (xscale) or use a smaller size")
    align = row.get("align") or "c"
    x0 = bx + {"l": len(rings), "r": bw - mask.width - len(rings)}.get(align, (bw - mask.width) // 2)
    y0 = by + (bh - (base - cap_top)) // 2 - cap_top + int(row.get("dy") or 0)
    shadow = idx(row["shadow"]) if (row.get("shadow") or "").strip() else None
    shoff = tuple(int(v) for v in (row.get("shoff") or "0,2").split(","))
    for colour, m in lettering(img.size, mask, (x0, y0), idx(row["ink"]), idxs(row.get("top", "")),
                               rings, shadow, shoff):
        mp = m.load()
        for y in range(H):
            for x in range(W):
                if mp[x, y]:
                    px[x, y] = colour


def read_tsv(group):
    path = GFX / f"{group}.tsv"
    rows = [r for r in csv.DictReader(path.open(encoding="utf8"), delimiter="\t")
            if r.get("id") and not r["id"].startswith("#")]
    return rows


def render(files, group, out_dir=None):
    out_dir = Path(out_dir or OUT / group)
    out_dir.mkdir(parents=True, exist_ok=True)
    images, views = {}, {}
    for row in read_tsv(group):
        vfull = row["src"]
        if vfull not in images:
            key, vid = split_id(vfull)
            views[vfull] = View(files, key, vid)
            images[vfull] = views[vfull].image()
        try:
            draw_row(images[vfull], row, views[vfull])
        except GfxError as e:
            raise GfxError(f"{group} row {row['id']}: {e}") from None
    for old in out_dir.glob("*.png"):
        if view_id_of(old) not in images:
            old.unlink()
    for vfull, img in images.items():
        img.save(out_dir / png_name(vfull))
    return images


# ---------------------------------------------------------------- CLI

def retail_files():
    sys.path.insert(0, str(ROOT / "tools"))
    from recon import retail
    _, rom = retail()
    return rom_files(rom)


def extract(files, key, out, vids=None):
    out.mkdir(parents=True, exist_ok=True)
    written, notes = [], []
    for vid in vids or unique_cells(files, key):
        try:
            view = View(files, key, vid)
        except GfxError as e:
            print("skip", e)
            continue
        path = out / png_name(view.id)
        view.image().save(path)
        written.append(path)
        notes.append(describe(view))
    (out / "views.txt").write_text("\n".join(notes) + "\n", encoding="utf8")
    return written


def describe(view):
    """One line per view for views.txt: size, OAM origin, and each OBJ's upright rect, palette and first tile
    (OBJ order = drawing priority, first on top; under:N skips the first N)."""
    W, H = view.size
    line = f"{view.id}\t{H}x{W} upright\t{view.kind}"
    if view.kind == "cell":
        ox, oy = view.origin
        objs = " ".join(f"[{n}] {cy},{W - cx - c.w},{c.h},{c.w} @{cy - ox},{W - cx - c.w - oy} pal{c.pal} t{c.t}"
                        for n, (c, cx, cy, hf, vf) in enumerate(view.layout))
        line += f"\torigin {ox},{oy}\t{objs}"
    else:
        pals = sorted({c.pal for c in view.consumers})
        line += f"\t{len(view.consumers)} entries, {len({c.t for c in view.consumers})} distinct tiles, palettes {pals}"
    return line


def roundtrip(files, key, tmp):
    """Extract every view and import them unchanged: must change no file."""
    edited = {}
    for vid in views_of(files, key):
        try:
            view = View(files, key, vid)
        except GfxError:
            continue
        path = Path(tmp) / png_name(view.id)
        view.image().save(path)
        edited[view.id] = load_png(path, view)
    out, _ = plan(files, key, edited)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="decode ASSET (NitroFS path without extension) into upright PNGs")
    e.add_argument("asset")
    e.add_argument("--out", type=Path, help="default work/gfx/src/<stem>")
    e.add_argument("--view", action="append", help="only these views (c05, m, m=Bg/x, t); default all distinct")
    r = sub.add_parser("render", help="draw gfx/GROUP.tsv into gfx/out/GROUP/")
    r.add_argument("group")
    i = sub.add_parser("import", help="dry-run the import on the retail ROM and list what changes")
    i.add_argument("--group")
    t = sub.add_parser("roundtrip", help="extract + import unchanged must be byte-identical")
    t.add_argument("asset", nargs="+")
    args = ap.parse_args()
    files = retail_files()
    try:
        if args.cmd == "extract":
            out = args.out or ROOT / "work/gfx/src" / args.asset.split("/")[-1]
            for p in extract(files, args.asset, out, args.view):
                print(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
        elif args.cmd == "render":
            imgs = render(files, args.group)
            print(f"rendered {len(imgs)} images into gfx/out/{args.group}/")
        elif args.cmd == "import":
            changes = import_all(files, args.group)
            print(f"{len(changes)} files change")
        elif args.cmd == "roundtrip":
            import tempfile
            bad = 0
            for key in args.asset:
                with tempfile.TemporaryDirectory() as tmp:
                    out = roundtrip(files, key, tmp)
                print(key, "identical" if not out else f"CHANGED {sorted(out)}")
                bad += bool(out)
            sys.exit(1 if bad else 0)
    except GfxError as err:
        sys.exit(f"gfx: {err}")


if __name__ == "__main__":
    main()
