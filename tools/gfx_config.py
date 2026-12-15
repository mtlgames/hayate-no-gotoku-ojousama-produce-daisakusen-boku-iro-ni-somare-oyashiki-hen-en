"""Redraw the two Japanese captions of the config background (Bg/config_bg_s, map config_s): the katakana gloss
under CONFIG and the pink 'Skip Effects' heading. The art is 8bpp antialiased, so gfx.py's flat rows can't do it.
The OBJ buttons (Bg/config_obj_s) are in gfx/config.tsv. Run after `tools/gfx.py extract Bg/config_bg_s`:
    python -X utf8 tools/gfx_config.py        # writes gfx/out/config/Bg__config_bg_s.m=Bg__config_s.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

NAME = "Bg__config_bg_s.m=Bg__config_s.png"
SRC = ROOT / "work/gfx/src/config_bg_s" / NAME
OUT = ROOT / "gfx/out/config" / NAME


def main():
    ref = Image.open(SRC)
    pal = np.array(ref.getpalette()[:768]).reshape(256, 3)
    a = np.array(ref)
    H, W = a.shape
    rgb = pal[a]
    cand = np.array([i for i in range(256) if tuple(pal[i]) != (0, 0, 0)])
    candrgb = pal[cand]

    def idx(c):
        return int(cand[((candrgb - np.array(c)) ** 2).sum(1).argmin()])

    white = idx((255, 255, 255))
    out = a.copy()

    def put(layers):
        """Stamp gfx.lettering layers [(RGB colour, L mask)] onto `out`, snapped to the palette."""
        for colour, m in layers:
            out[np.array(m) > 0] = idx(colour)

    # ---- 1. the katakana gloss inside the CONFIG blob: clear its interior to white, letter "Settings"
    cx, cy, cw, ch = 131, 25, 54, 9
    out[cy:cy + ch, cx:cx + cw] = white
    mask, cap_top, base = gfx.text_mask("SETTINGS", "LilitaOne-Regular.ttf@12", 1.0)
    assert mask.width <= cw, mask.width
    tx = cx + (cw - mask.width) // 2
    ty = cy + (ch - (base - cap_top)) // 2 - cap_top
    layers = gfx.lettering((W, H), mask, (tx, ty), (255, 165, 0), [(255, 206, 74)], [], None)
    put(layers)

    # ---- 2. 演出スキップ: footprint = the pink fill dilated by the ring, shadow and rim
    pink = (rgb[..., 0] > 240) & (rgb[..., 1] > 100) & (rgb[..., 1] < 175) & (rgb[..., 2] > 100) & (rgb[..., 2] < 190) \
        & (rgb[..., 0] - rgb[..., 1] > 70)
    pink[:140, :] = False
    pink[175:, :] = False
    pink[:, 110:] = False
    fp = Image.fromarray((pink * 255).astype(np.uint8))
    for _ in range(4):
        fp = fp.filter(ImageFilter.MaxFilter(3))
    fp = np.array(fp) > 0
    # gap rows 147-163 become the page background (white; the light-yellow swirl at the right end)
    cream = a[:, 103].copy()
    for y in range(147, 164):
        for x in range(0, 110):
            if fp[y, x]:
                out[y, x] = a[y, 3] if x <= 92 else a[y, 104]
    # rows 164-169: the bar's top edge (straight from x 14), copied from a clean column
    for y in range(164, 171):
        for x in range(5, 110):
            if y >= 168 and not fp[y, x]:
                continue           # below the JP footprint: leave the bar alone (fewer new tiles)
            if x < 14:
                out[y, x] = white
            elif x == 14:
                if y >= 166:
                    out[y, x] = idx((206, 99, 0))
            else:
                out[y, x] = cream[y]
    out[144:164, 0:14] = white      # JP specks left of the bars (the bars start at x 14)
    # rows above the gap: the VOICE bar's bottom edge (straight from x 28 on)
    for y in range(140, 147):
        for x in range(28, 110):
            if fp[y, x]:
                out[y, x] = cream[y]
    # letter the English in the gap (y 148-163)
    mask, cap_top, base = gfx.text_mask("Skip Effects", "LilitaOne-Regular.ttf@15", 1.0)
    box = (6, 152, 96, 16)   # ring bounds y 152-167: two tile rows, and the rings overlap the bar edge as the JP did
    assert mask.width + 6 <= box[2], mask.width
    tx = box[0] + (box[2] - mask.width) // 2
    ty = box[1] + (box[3] - (base - cap_top)) // 2 - cap_top
    layers = gfx.lettering((W, H), mask, (tx, ty), (255, 123, 123), [(255, 156, 165)],
                           [(255, 239, 222), (206, 99, 0)], None)
    put(layers)

    img = Image.fromarray(out.astype(np.uint8), "P")
    img.putpalette(ref.getpalette())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print("written", OUT.relative_to(ROOT))


main()
