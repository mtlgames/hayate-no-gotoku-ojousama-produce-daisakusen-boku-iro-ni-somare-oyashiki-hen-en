"""Redraws that gfx.py's flat TSV rows can't express, for the extras group (the Omake menus).

Run order: `python -X utf8 tools/gfx.py render extras` first (the placeholder rows in gfx/extras.tsv make it write
the unchanged views), then
    python -X utf8 tools/gfx_extras.py
which rewrites those PNGs in gfx/out/extras/. Uses the Art class of gfx_network_data.py.

The omake_bg*_s views extract with a grey palette (no NCLR is found for them); the real colours are in
Bg/omake_bg_s, so the real palette is read from the recoloured copy in work/gfx/extras/view/ (made by
work/gfx/extras/recolor.py) just to snap colours. Only the indices go back into the PNG.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx_network_data as nd  # noqa: E402

SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/extras"
VIEW = ROOT / "work/gfx/extras/view"
WHITE = (255, 255, 255)
ORANGE = (255, 165, 0)


def name(stem, view):
    return f"Bg__{stem}.{view}.png"


def art(stem, view):
    n = name(stem, view)
    a = nd.Art(SRC / stem / n, OUT / n)
    real = Image.open(VIEW / stem / n).getpalette()
    a.pal = [tuple(real[i * 3:i * 3 + 3]) for i in range(256)]
    return a


# ---------------------------------------------------------------- heading glosses
# (stem, view, English, white-fill x range). The gloss sits in a white sticker with a brown outline under the
# Latin MENU title; whiten its inside (rows 25..33) and letter the English there in the title orange.
G = "m=Bg__omake_bg"
GLOSSES = [
    ("omake_bg1_s", G + "1_s1", "Extras", 113, 185),
    ("omake_bg1_s", G + "1_s2", "Minigames", 93, 187),
    ("omake_bg1_s", G + "1_s3", "Sound Test", 72, 187),
    ("omake_bg1_s", G + "1_s4", "Game Center", 115, 185),
    ("omake_bg2_s", G + "2_s1", "Voices", 113, 187),
    ("omake_bg2_s", G + "2_s2", "Gallery", 129, 187),
    ("omake_bg2_s", G + "2_s3", "Voices", 113, 187),
    ("omake_bg2_s", G + "2_s4", "Gallery", 129, 187),
    ("omake_bg3_s", "m", "Music", 116, 185),
]


def glosses():
    for stem, view, text, xl, xr in GLOSSES:
        a = art(stem, view)
        rect = (xl, 24, xr - xl + 1, 9)
        a.flat(rect, WHITE)
        a.label(text, "TitanOne-Regular.ttf@11", rect, ORANGE, dy=0)
        if stem == "omake_bg3_s":
            now_playing(a)
        a.save()


def now_playing(a):
    """Bg/omake_bg3_s:m, the orange tab above the track box: 再生中の音楽 (white letters on orange)."""
    a.flat((10, 46, 65, 12), ORANGE)
    a.label("Now Playing", "TitanOne-Regular.ttf@10", (10, 46, 65, 11), WHITE)


# ---------------------------------------------------------------- BGM screen (omake_bg_m4)
INK = (115, 90, 33)
PILLS = [  # English, white-fill rect (x,y,w,h), text starts at x+2
    ("Previous Track", (38, 17, 112, 16)),
    ("Play", (38, 42, 52, 16)),
    ("Stop", (38, 67, 52, 16)),
    ("Next Track", (38, 93, 112, 16)),
    ("Play in Order", (89, 122, 73, 16)),
    ("Loop", (89, 147, 73, 16)),
]
ORANGE_TAP = (230, 160, 40)


def bgm_screen():
    a = art("omake_bg_m4", "m")
    for text, rect in PILLS:
        a.flat(rect, WHITE)
        x, y, w, h = rect
        a.label(text, "LilitaOne-Regular.ttf@14", (x + 2, y, w - 2, h), INK, align="l", dy=0)
    # "Tap to switch" gloss left of the two arrows: refill the dithered cream from the clean rows above it
    for y in range(122, 162):
        for x in range(2, 46):
            a.put(x, y, a.rgb(1, y))
    a.label("Tap to", "LilitaOne-Regular.ttf@10", (2, 126, 43, 11), ORANGE_TAP)
    a.label("switch", "LilitaOne-Regular.ttf@10", (2, 139, 43, 11), ORANGE_TAP)
    # speech bubble: wipe the old brown text (brown and its anti-aliasing; the character art is left alone)
    for y in range(194, 239):
        for x in range(2, 127):
            c = a.rgb(x, y)
            if not c or c == WHITE:
                continue
            if x < 117 or (y < 222 and x < 129) or (c[0] < 222 and 12 < c[0] - c[1] < 70 and 15 < c[1] - c[2] < 100):
                a.put(x, y, WHITE)
    for i, line in enumerate(["Plug in headphones", "and you can listen", "to BGM with the", "system closed!"]):
        a.label(line, "LiberationSans-Bold.ttf@11", (5, 193 + i * 11, 111, 11), INK, align="l")
    a.save()


def main():
    glosses()
    bgm_screen()


if __name__ == "__main__":
    main()
