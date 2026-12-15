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
            f, s = fit(en, xs0 - 2 - x0)
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, xs0 - 2 - x0, h), font=f, xscale=str(s), align="r", **ink)
        elif cell == "c12":     # only the tail tile is shared: "Room" must end where the other plates' strip ends
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, x1 - SHIFT - x0, h), font=FONT, align="r", **ink)
        else:
            f, s = fit(en, x1 - x0)
            text(img, en=en, box="%d,%d,%d,%d" % (x0, y0, x1 - x0, h), font=f, xscale=str(s),
                 align="r" if cell in ("c09", "c10") else "c", **ink)
        img.save(path)
    # ---- My Room backgrounds
    DAYS = ("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")
    for n in (1, 2, 3):
        path, img = load(GROUP, "Bg__myroom_bg_s%d.m=Bg__myroom_s%d.png" % (n, n))
        # these maps are 8bpp (palette 0 only): any palette colour can go anywhere
        for rect, en, box in (((3, 21, 34, 24), "Name", (5, 25, 30, 15)), ((3, 58, 34, 24), "Mood", (5, 62, 30, 15))):
            smear(img, rect)
            rgb_text(img, en, box, "LilitaOne-Regular.ttf@12", (255, 255, 255), rings=((247, 165, 0), (247, 165, 0)),
                     shadow=(132, 99, 24), xscale=0.8, eight=True)
        fill_rgb(img, (131, 27, 60, 13), (255, 255, 255), eight=True)   # the katakana reading under the MY ROOM logo
        for i, d in enumerate(DAYS):
            cx = round(20.5 + 24.7 * i)
            fill_rgb(img, (cx - 11, 147, 22, 16), (255, 189, 57), eight=True)
            rgb_text(img, d, (cx - 11, 152, 22, 10), "pixel-b", (222, 82, 66), rings=((255, 255, 255),), eight=True)
        img.save(path)


if __name__ == "__main__":
    main()
