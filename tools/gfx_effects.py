"""Letter the rotated RUMBLE words on the rumble background (Bg/eff_bg_014).
gfx.py's TSV rows can't draw rotated text, so run `tools/gfx.py render effects` first (it clears the Japanese
glyphs to the flat background) and this script second; it rewrites gfx/out/effects/Bg__eff_bg_014.m.png:
    python -X utf8 tools/gfx_effects.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PNG = ROOT / "gfx/out/effects/Bg__eff_bg_014.m.png"
FONT = ROOT / "fonts/LilitaOne-Regular.ttf"
INK = 1          # the cream the original glyphs were drawn in (palette 0, colour 1)
ANGLE = 20       # the original glyphs rise to the right
SS = 4           # supersample
WORD = "RUMBLE"
# (centre x, centre y, cap height); big words are cropped by the screen edge like the original glyphs
PLACE = [
    (40, 50, 25), (160, 22, 14), (146, 78, 10),
    (46, 118, 17), (146, 124, 17), (40, 166, 10),
    (50, 200, 17), (132, 228, 25), (168, 178, 10),
]


def mask_for(cap):
    size = 8
    while True:  # pick the size whose cap height is `cap`
        f = ImageFont.truetype(str(FONT), size * SS)
        b = f.getbbox("H")
        if (b[3] - b[1]) >= cap * SS:
            break
        size += 1
    w = int(f.getlength(WORD)) + 8 * SS
    h = (f.getbbox("Hg")[3] + 8 * SS)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((4 * SS, 4 * SS), WORD, font=f, fill=255)
    m = m.crop(m.getbbox())
    return m.rotate(ANGLE, expand=True, resample=Image.BICUBIC)


def main():
    img = Image.open(PNG)
    for cx, cy, cap in PLACE:
        m = mask_for(cap)
        w, h = m.size[0] // SS, m.size[1] // SS
        small = m.resize((w, h), Image.BOX).point(lambda v: 255 if v >= 128 else 0)
        img.paste(INK, (cx - w // 2, cy - h // 2), small)
    img.save(PNG)
    print("wrote", PNG)


if __name__ == "__main__":
    main()
