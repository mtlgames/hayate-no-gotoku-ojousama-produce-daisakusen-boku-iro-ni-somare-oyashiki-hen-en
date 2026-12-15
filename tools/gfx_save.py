"""Second pass for the save group (after `python -X utf8 tools/gfx.py render save`):
    python -X utf8 tools/gfx.py render save && python -X utf8 tools/gfx_save.py
Letters the art that needs inpainting: LOAD/SAVE headings (katakana reading erased), the prev/next page plates and the
file panel's headings and type pills. Helpers come from tools/gfx_charsel.py."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
from gfx_charsel import load, text, vfill, whiten  # noqa: E402

GROUP = "save"


def nearest(pal, rgb, p):
    """Index in palette block p (16 colours) nearest to rgb."""
    best = min(range(16), key=lambda c: sum((pal[(p * 16 + c) * 3 + i] - rgb[i]) ** 2 for i in range(3)))
    return p * 16 + best


def pill_label(img, rect, en, box, ink_rgb, fill_rgb, font="LiberationSans-Bold.ttf@10", xscale="1"):
    """Replace the text on a coloured pill: clear to the pill colour and draw the text in a darker tone, each pixel in
    the palette block of the tile it falls on (the pills mix two blocks)."""
    pal = img.getpalette()
    px = img.load()
    x0, y0, w, h = rect
    blocks = {(x, y): px[x, y] >> 4 for y in range(y0, y0 + h) for x in range(x0, x0 + w)}
    for (x, y), p in blocks.items():
        px[x, y] = nearest(pal, fill_rgb, p)
    mask, cap_top, base = gfx.text_mask(en, font, float(xscale))
    bx, by, bw, bh = box
    oy = by + (bh - (base - cap_top)) // 2 - cap_top
    mp = mask.load()
    for y in range(mask.height):
        for x in range(mask.width):
            if mp[x, y] and (bx + x, oy + y) in blocks:
                px[bx + x, oy + y] = nearest(pal, ink_rgb, blocks[(bx + x, oy + y)])


def main():
    # ---- LOAD / SAVE headings: the katakana reading is erased into the logo's white ring
    for name, rect in (("Bg__save_obj_s.c13.png", (28, 19, 36, 10)), ("Bg__save_obj_s.c14.png", (28, 18, 36, 12))):
        path, img = load(GROUP, name)
        whiten(img, rect, lambda v: 1, glow=(0, 9, 10, 11, 12, 13, 15))
        img.save(path)
    # ---- prev / next page plates (64x24): interior copied down from the clean row 16, then lettered
    for name, en, pal, ink, ring in (("c19", "Prev Page", 9, "2", ""), ("c20", "Next Page", 9, "2", ""),
                                     ("c21", "Prev Page", 12, "2", ""), ("c22", "Next Page", 12, "2", ""),
                                     ("c23", "Prev Page", 10, "c", "4"), ("c24", "Next Page", 10, "c", "4")):
        path, img = load(GROUP, "Bg__save_obj_s.%s.png" % name)
        px = img.load()
        mirrored = en.startswith("Next")        # the next-page plates are the previous-page art flipped
        for x in range(6, 61):
            for y in range(3, 16):
                if mirrored:
                    mx = 63 - x
                    px[mx, y] = px[mx, 16] if mx <= 54 else px[58, y]
                else:
                    px[x, y] = px[x, 16] if x >= 9 else px[5, y]
        kw = dict(rings="%d:%s" % (pal, ring)) if ring else {}
        text(img, en=en, box="4,3,52,13" if mirrored else "8,3,52,13", font="LiberationSans-Bold.ttf@10",
             ink="%d:%s" % (pal, ink), **kw)
        img.save(path)
    # ---- file panel (bottom screen)
    path, img = load(GROUP, "Bg__save_bg_m2.m.png")
    HEAD = dict(font="LilitaOne-Regular.ttf@12", ink="31", rings="23", shadow="18", shoff="0,2")
    for rect, en, box in (((89, 9, 40, 22), "Name", "94,11,32,15"),
                          ((31, 99, 40, 22), "Date", "36,101,31,15"),
                          ((129, 99, 63, 24), "Contest In", "131,101,59,15"),
                          ((103, 145, 89, 24), "Current Fans", "105,147,85,15")):
        edge = (160, 154) if en == "Current Fans" else None
        vfill(img, rect, edge=edge, empty=(0, 16))
        xs = "0.75"
        for s in ("1", "0.95", "0.9", "0.85", "0.8", "0.75"):
            m, _, _ = gfx.text_mask(en, HEAD["font"], float(s))
            if m.width + 2 <= int(box.split(",")[2]):
                xs = s
                break
        text(img, en=en, box=box, xscale=xs, **HEAD)
    # type pills: (rect, text, fill rgb, ink rgb)
    PILLS = (((9, 177, 70, 14), "Tsundere", (255, 231, 0), (156, 132, 0)),
             ((9, 195, 70, 14), "Peppy", (107, 222, 115), (41, 148, 49)),
             ((9, 213, 70, 14), "Graceful", (99, 181, 255), (33, 107, 173)),
             ((102, 177, 70, 14), "Cool", (132, 132, 255), (57, 49, 156)),
             ((102, 195, 70, 14), "Moe", (255, 132, 206), (156, 57, 115)),
             ((102, 213, 70, 14), "Mystic", (206, 132, 255), (115, 57, 156)))
    for rect, en, fill, ink in PILLS:
        x0, y0, w, h = rect
        pill_label(img, rect, en, (x0 + 3, y0, w - 6, h), ink, fill)
    img.save(path)


if __name__ == "__main__":
    main()
