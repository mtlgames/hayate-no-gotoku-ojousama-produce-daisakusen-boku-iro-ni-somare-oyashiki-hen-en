"""Second pass for the error_newchara group: the rotated "ERROR!" in the error speech bubble.

Run after `python -X utf8 tools/gfx.py render error_newchara` (render rewrites the PNG from retail; this letters it):
    python -X utf8 tools/gfx_error_newchara.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

PNG = ROOT / "gfx" / "out" / "error_newchara" / "Bg__error_bg_s.m.png"
WHITE = 15
# the retail katakana (and its shadow) sits inside these rects; the bubble outline is left alone
CLEAR = [(11, 64, 59, 18), (2, 80, 68, 30), (24, 108, 44, 16)]


def tilted(text, size, angle, scale=4):
    font = ImageFont.truetype(str(ROOT / "fonts" / "TitanOne-Regular.ttf"), size * scale)
    w = int(font.getlength(text)) + 8 * scale
    img = Image.new("L", (w, size * scale * 2), 0)
    ImageDraw.Draw(img).text((4 * scale, size * scale // 2), text, font=font, fill=255)
    img = img.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
    img = img.resize((img.width // scale, img.height // scale), Image.Resampling.BOX)
    img = img.point(lambda v: 255 if v >= 112 else 0)
    return img.crop(img.getbbox())


def main():
    img = Image.open(PNG)
    px = img.load()
    for x0, y0, w, h in CLEAR:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                px[x, y] = WHITE
    lines = [("ERROR!", 18, 20, (3, 78))]
    for text, size, angle, at in lines:
        mask = tilted(text, size, angle)
        for colour, m in gfx.lettering(img.size, mask, at, 11, (8,), (5,), None):
            mp = m.load()
            for y in range(img.height):
                for x in range(img.width):
                    if mp[x, y]:
                        px[x, y] = colour
    img.save(PNG)


if __name__ == "__main__":
    main()
