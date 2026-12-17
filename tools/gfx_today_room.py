"""Second pass for the today_room group (after `python -X utf8 tools/gfx.py render today_room`):
    python -X utf8 tools/gfx.py render today_room && python -X utf8 tools/gfx_today_room.py
Room-name plates (text over a shaded plate), and the three My Room backgrounds: Name / Mood labels, the kana reading
under the MY ROOM logo and the calendar's weekday header. Helpers come from tools/gfx_charsel.py.

Room plates share their last 48 px ("の部屋") as tiles 32 and 20 of Bg/myroom_obj_m, and the OBJ tile file is nearly
full, so every plate that has that strip gets the same "'s Room" bitmap there (right-aligned at the same offset) and only
its name part is unique."""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
from gfx_charsel import fill_rgb, load, rgb_text, text  # noqa: E402

GROUP = "today_room"
FONT = "LiberationSans-Bold.ttf@10"
SHIFT = 8       # the strip's text ends 8 px early so that its overlap column with the tail tile is a letter gap
STRIP, TAIL = 32, 20            # shared tile numbers of the "の部屋" strip (32 wide) and its last 16 px
ROOMS = (("c02", "Nagi", True), ("c03", "Maria", True), ("c04", "Hinagiku", True), ("c05", "Sakuya", True),
         ("c06", "Isumi", True), ("c07", "Saki", True), ("c08", "Wataru", True),
         ("c09", "Ayumu's Room", False), ("c10", "Izumi's Room", False), ("c11", "Duty Room", False),
         ("c12", "Attic Room", False))


def smear(img, rect):
    """Wipe a label off a soft background: each row takes the pixel left of the rect for its left half and the pixel
    right of it for its right half."""
    px = img.load()
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        a, b = px[x0 - 1, y], px[x0 + w, y]
        for x in range(x0, x0 + w):
            px[x, y] = a if x - x0 < w / 2 else b


def text_objs(cell):
    """(x, y, w, h, tile) of the text OBJs (palette 0, right of the portrait) of a room-plate cell."""
    stem = ROOT / "work" / "gfx" / "src" / "myroom_obj_m" / "views.txt"
    for line in stem.open(encoding="utf8"):
        if re.match(r"\S+:%s\s" % cell, line):
            return [tuple(int(v) for v in o.group(1, 2, 3, 4, 5)) for o in
                    re.finditer(r"\[\d+\] (\d+),(\d+),(\d+),(\d+) @\S+ pal0 t(\d+)", line) if int(o.group(1)) >= 40]


_FILES = {}


def plate_without_text(cell, text_tiles):
    """Retail upright image of a room-plate cell with its text OBJs (palette 0, those tiles) left out."""
    if not _FILES:
        _FILES.update(gfx.retail_files())
    view = gfx.View(_FILES, "Bg/myroom_obj_m", cell)
    view.layout = [e for e in view.layout if not (e[0].pal == 0 and e[0].t in text_tiles)]
    return view.image()


def fit(en, w):
    for f in (FONT, "LiberationSans-Bold.ttf@10"):
        for s in (1, .95, .9, .85, .8):
            m, _, _ = gfx.text_mask(en, f, s)
            if m.width <= w:
                return f, s
    raise SystemExit("%r does not fit %d px" % (en, w))


def main():
    for cell, en, strip in ROOMS:
        path, img = load(GROUP, "Bg__myroom_obj_m.%s.png" % cell)
        objs = text_objs(cell)
        x0 = min(o[0] for o in objs)
        x1 = max(o[0] + o[2] for o in objs)
        y0 = min(o[1] for o in objs)
        y1 = max(o[1] + o[3] for o in objs)
        px = img.load()
        # the plate as drawn without the text OBJs (the plate tiles are shared by every room, so they must not change)
        bare = plate_without_text(cell, {o[4] for o in objs}).load()
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[x, y] = bare[x, y]
        h = y1 - y0
        ink = dict(ink="7", top="6")
        if strip:
            xs0 = next(o[0] for o in objs if o[4] == STRIP)
            text(img, en="'s Room", box="%d,%d,%d,%d" % (xs0, y0, 47 - SHIFT, h), font=FONT, align="r", **ink)
            # the name runs right up to the strip, whose own 1 px margin is the gap before the apostrophe
            f, s = fit(en, xs0 - x0)
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, xs0 - x0, h), font=f, xscale=str(s), align="r", **ink)
        elif cell == "c12":     # only the tail tile is shared: "Room" must end where the other plates' strip ends
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, x1 - SHIFT - x0, h), font=FONT, align="r", **ink)
        else:
            f, s = fit(en, x1 - x0)
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, x1 - x0, h), font=f, xscale=str(s),
                 align="r" if cell in ("c09", "c10") else "c", **ink)
        img.save(path)
    # ---- buttons: nothing may land outside the text OBJs, or the base OBJs (shared by every button) change
    for cell in BUTTONS:
        path, img = load(GROUP, "Bg__myroom_obj_m.%s.png" % cell)
        confine(img, cell)
        img.save(path)
    # ---- My Room backgrounds
    DAYS = ("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")
    for n in (1, 2, 3):
        path, img = load(GROUP, "Bg__myroom_bg_s%d.m=Bg__myroom_s%d.png" % (n, n))
        # these maps are 8bpp (palette 0 only): any palette colour can go anywhere
        for rect, en, box in (((3, 21, 34, 24), "Name", (5, 25, 30, 15)), ((3, 58, 34, 24), "Mood", (5, 62, 30, 15))):
            smear(img, rect)
            rgb_text(img, en, box, "latin9", (255, 255, 255), rings=((247, 165, 0), (247, 165, 0)),
                     shadow=(132, 99, 24), eight=True)
        fill_rgb(img, (131, 27, 60, 13), (255, 255, 255), eight=True)   # the katakana reading under the MY ROOM logo
        for i, d in enumerate(DAYS):
            # erase the retail kanji at the grid column, then letter inside the 16 px of map cells the header row
            # really draws there: the cells between them are the shared blank tile and would clip the word
            fill_rgb(img, (round(20.5 + 24.7 * i) - 11, 147, 22, 16), (255, 189, 57), eight=True)
            cx = 24 + 24 * i
            # regular, not Bold: the white ring fills in the bold M and W (taller glyphs would need new tiles)
            rgb_text(img, d, (cx - 11, 152, 22, 10), "pixel", (222, 82, 66), rings=((255, 255, 255),), eight=True)
        keep_blank_cells(img, n)
        img.save(path)
        # the TYPE badges: six 96x32 strips in the bank's tile sheet that the engine maps in at run time
        mimg = img
        path, img = load(GROUP, "Bg__myroom_bg_s%d.t.png" % n)
        type_badges(img)
        adventure_logo(img)
        mirror_map_tiles(img, mimg, n)
        img.save(path)


# (word, pill colour index, lettering RGB) from the top of the sheet's badge column down
TYPES = (("Mystic", 165, (222, 41, 173)), ("Moe", 213, (255, 57, 165)), ("Cool", 137, (66, 107, 255)),
         ("Graceful", 164, (41, 173, 255)), ("Peppy", 167, (0, 206, 16)), ("Tsundere", 215, (255, 156, 0)))
BX, BY, WHITE = 120, 64, 255


def type_badges(img):
    px = img.load()
    orig = img.copy()
    for k, (en, pill, ink) in enumerate(TYPES):
        y0 = BY + 32 * k
        end = max(x for x in range(40, 99) if px[BX + x, y0 + 25] == pill)
        for y in range(9, 32):
            for x in range(33, 91):
                if y >= 22 and x <= end - 2 * max(0, 25 - y):
                    px[BX + x, y0 + y] = pill
                else:
                    px[BX + x, y0 + y] = WHITE
        rgb_text(img, en, (BX + 33, y0 + 9, 58, 22), "LiberationSans-Bold.ttf@12", ink, rings=((255, 255, 255),),
                 eight=True)
        # a flat tile (all white or all pill colour) is shared with the rest of the bank and the sheet cannot move:
        # leave those 8x8 blocks as retail so no new tiles are needed
        for ty in range(y0, y0 + 32, 8):
            for tx in range(BX + 32, BX + 96, 8):
                blk = orig.crop((tx, ty, tx + 8, ty + 8))
                if len(set(blk.getdata())) == 1:
                    img.paste(blk, (tx, ty))


BUTTONS = ("c14", "c15", "c16", "c29", "c30", "c34", "c35", "c36", "c37")


def confine(img, cell):
    """Put retail pixels back everywhere except inside the button's text OBJs (all but its last 4 OBJs)."""
    files = _FILES or _FILES.update(gfx.retail_files()) or _FILES
    view = gfx.View(files, "Bg/myroom_obj_m", cell)
    mask = Image.new("L", view.size, 0)
    for c, x, y, _, _ in view.layout[:len(view.layout) - 4]:
        mask.paste(255, (x, y, x + c.w, y + c.h))
    mask = mask.transpose(Image.Transpose.ROTATE_90)
    orig = view.image()
    out = Image.composite(img, orig, mask)
    img.paste(out)


def keep_blank_cells(img, n):
    """Map cells that show the blank tile 0 stay blank: that tile is shared by dozens of cells and the tile sheet, which
    cannot move, still holds it, so editing a few cells would need new tiles."""
    key = "Bg/myroom_bg_s%d" % n
    files = _FILES or _FILES.update(gfx.retail_files()) or _FILES
    vm = gfx.View(files, key, "m=Bg/myroom_s%d" % n)
    rot = Image.Transpose
    ref = Image.open(ROOT / "work" / "gfx" / "src" / ("myroom_bg_s%d" % n) /
                     ("Bg__myroom_bg_s%d.m=Bg__myroom_s%d.png" % (n, n))).transpose(rot.ROTATE_270)
    st = img.transpose(rot.ROTATE_270)
    for c, x, y, _, _ in vm.layout:
        if c.t == 0:
            st.paste(ref.crop((x, y, x + 8, y + 8)), (x, y))
    img.paste(st.transpose(rot.ROTATE_90))


LOGO_X = (126, 247)         # ADVENTURE logo in the sheet: columns it spans
LOGO_PROFILE = (254, 255, 255, 191, 32, 32, 199)    # below a letter's fill: white edge, orange outline, shadow


def adventure_logo(img):
    """Drop the katakana gloss under the ADVENTURE logo: below each column's letter fill the sticker edge (white,
    orange outline, grey shadow) is drawn again from a clean column's profile, and the gloss rows go white."""
    px = img.load()
    pal = img.getpalette()

    def fill(v):
        r, g, b = pal[v * 3:v * 3 + 3]
        return r >= 240 and 150 <= g <= 215 and b <= 120
    bottoms = {}
    for x in range(*LOGO_X):
        ys = [y for y in range(36, 50) if fill(px[x, y])]     # the gloss starts at row 50 or lower
        bottoms[x] = max(ys) if ys else None
    good = {x: y for x, y in bottoms.items() if y and 43 <= y <= 49}
    for x in bottoms:
        if x not in good:       # a gap between letters or a highlight stopped the scan: join the neighbours' edge
            lo = max((g for g in good if g < x), default=None)
            hi = min((g for g in good if g > x), default=None)
            if lo is None or hi is None:
                bottoms[x] = good[lo if hi is None else hi]
            else:
                bottoms[x] = round(good[lo] + (good[hi] - good[lo]) * (x - lo) / (hi - lo))
    for x, yf in bottoms.items():
        for y in range(yf + 1, 64):
            k = y - yf - 1
            px[x, y] = LOGO_PROFILE[k] if k < len(LOGO_PROFILE) else 255


def mirror_map_tiles(sheet, mapimg, n):
    """The bank's tile sheet and its map are views of the same tiles and the sheet cannot move, so every tile the map
    edits (labels, headings, weekdays) is written into the sheet as well; otherwise the importer must copy it."""
    key = "Bg/myroom_bg_s%d" % n
    files = _FILES or _FILES.update(gfx.retail_files()) or _FILES
    vt = gfx.View(files, key, "t")
    vm = gfx.View(files, key, "m=Bg/myroom_s%d" % n)
    pos = {c.t: (x, y) for c, x, y, _, _ in vt.layout}
    rot = gfx.Image.Transpose
    ms, ss = mapimg.transpose(rot.ROTATE_270), sheet.transpose(rot.ROTATE_270)
    ref = Image.open(ROOT / "work" / "gfx" / "src" / ("myroom_bg_s%d" % n) /
                     ("Bg__myroom_bg_s%d.m=Bg__myroom_s%d.png" % (n, n))).transpose(rot.ROTATE_270)
    done = set()
    kept = {c.t for c, x, y, _, _ in vm.layout
            if ms.crop((x, y, x + 8, y + 8)).tobytes() == ref.crop((x, y, x + 8, y + 8)).tobytes()}
    for c, x, y, hf, vf in vm.layout:
        blk = ms.crop((x, y, x + 8, y + 8))
        # a tile some other map cell still shows unchanged stays as retail: the edited cells get a copy
        if blk.tobytes() == ref.crop((x, y, x + 8, y + 8)).tobytes() or c.t in done or c.t in kept:
            continue
        done.add(c.t)
        if hf:
            blk = blk.transpose(rot.FLIP_LEFT_RIGHT)
        if vf:
            blk = blk.transpose(rot.FLIP_TOP_BOTTOM)
        ss.paste(blk, pos[c.t])
    sheet.paste(ss.transpose(rot.ROTATE_90))


if __name__ == "__main__":
    main()
