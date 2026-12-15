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
# English, white-fill rect (x,y,w,h), text box (x,y,w,h), dy. This is a BG map: a tile the Japanese text never touched
# is shared with every blank pill tile, so English that spills onto one forces a private copy (new tiles that push
# other VRAM data out). The text boxes therefore stay inside the tiles the Japanese lettering covered (x, and the
# rows of its tile rows).
PILLS = [
    ("Previous Track", (40, 18, 110, 13), (40, 17, 107, 16), 0),
    ("Play", (40, 44, 32, 12), (40, 42, 32, 16), 0),
    ("Stop", (39, 69, 33, 12), (40, 67, 32, 16), 0),
    ("Next Track", (39, 95, 111, 12), (40, 93, 107, 16), 2),
    ("Play All", (90, 123, 58, 13), (91, 122, 52, 16), 0),
    ("Loop", (90, 148, 71, 12), (91, 147, 52, 16), -3),
]
ORANGE_TAP = (230, 160, 40)


def bgm_screen():
    a = art("omake_bg_m4", "m")
    for text, rect, box, dy in PILLS:
        a.flat(rect, WHITE)
        a.label(text, "LilitaOne-Regular.ttf@14", box, INK, align="l", dy=dy)
    # "Tap to switch" gloss left of the two arrows: refill the dithered cream from the clean rows above it
    for y in range(122, 162):
        for x in range(2, 46):
            a.put(x, y, a.rgb(1, y))
    a.label("Tap to", "LilitaOne-Regular.ttf@10", (2, 126, 43, 11), ORANGE_TAP)
    a.label("switch", "LilitaOne-Regular.ttf@10", (2, 139, 43, 11), ORANGE_TAP)
    # speech bubble: wipe the old brown text (brown and its anti-aliasing; the character art is left alone)
    for y in range(198, 239):
        for x in range(2, 127):
            c = a.rgb(x, y)
            if not c or c == WHITE:
                continue
            if x < 117 or (y < 222 and x < 129) or (c[0] < 222 and 12 < c[0] - c[1] < 70 and 15 < c[1] - c[2] < 100):
                a.put(x, y, WHITE)
    for i, line in enumerate(["Plug in headphones", "to keep listening", "with the lid shut!"]):
        a.label(line, "LiberationSans-Bold.ttf@11", (5, 197 + i * 12, 111, 12), INK, align="l", dy=1)
    a.save()


def regions():
    """{PNG name: [x,y,w,h]} every rect this pass may change, for `rectcover.py ORIG RECTS --new EN`."""
    out = {}
    for stem, view, _text, xl, xr in GLOSSES:
        rects = [(xl, 23, xr - xl + 1, 11)]          # the white fill is rows 24-32; i dots and g tails reach 23/33
        if stem == "omake_bg3_s":
            rects.append((10, 46, 65, 12))
        out.setdefault(name(stem, view), []).extend(rects)
    bgm = []
    for _text, (x, y, w, h), (bx, by, bw, bh), dy in PILLS:
        x0, y0 = min(x, bx), min(y, by + dy)
        bgm.append((x0, y0, max(x + w, bx + bw) - x0, max(y + h, by + bh + dy) - y0))
    bgm += [(2, 122, 44, 40), (2, 195, 127, 44)]     # Tap to switch, the speech bubble
    out[name("omake_bg_m4", "m")] = bgm
    return out


def check():
    """rectcover --new on every view this pass rewrites: no pixel may change outside its regions."""
    import subprocess
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True,
                           check=True).stdout.strip()
    bad = 0
    for png, rects in regions().items():
        stem = png.split(".")[0][4:]
        cmd = [sys.executable, "-X", "utf8", str(Path(skill) / "scripts/rectcover.py"), str(SRC / stem / png),
               *[",".join(map(str, r)) for r in rects], "--new", str(OUT / png)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(f"{png}: {'ok' if r.returncode == 0 else 'FAIL'} {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''}")
        bad += r.returncode != 0
    return 1 if bad else 0


def main():
    if sys.argv[1:] == ["check"]:
        return check()
    glosses()
    bgm_screen()
    nd.clip_footprint("extras")
    return 0


if __name__ == "__main__":
    sys.exit(main())
