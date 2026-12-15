"""Draw the English copyright credit into Bg/Copy_logo (the text runs bottom to top, so gfx.py's horizontal
lettering can't do it). The Japanese line was one line; the English credit needs two, set above the Konami line
at the same pitch. Writes gfx/out/copyright/Bg__Copy_logo.m.png.  python -X utf8 tools/gfx_copyright.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work/gfx/src/Copy_logo/Bg__Copy_logo.m.png"
OUT = ROOT / "gfx/out/copyright/Bg__Copy_logo.m.png"
# (text, baseline column); cap tops point left. The Konami line has its baseline at column 109.
LINES = [("© Kenjiro Hata/Shogakukan", 69),
         ("Sanzenin Family Butlers/TV Tokyo", 89)]
SIZE, SS = 11, 8
CLEAR = (56, 10, 38, 236)   # x,y,w,h: the Japanese line (x 82-91) and the room for the first English line
START_Y = 243               # lines start at the bottom, as the Latin line does


def main():
    img = Image.open(SRC)
    x0, y0, w, h = CLEAR
    img.paste(15, (x0, y0, x0 + w, y0 + h))
    font = ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Regular.ttf"), SIZE * SS)
    px = img.load()
    for text, base_x in LINES:
        big = Image.new("L", (int(font.getlength(text)) + 8, SIZE * 3 * SS), 0)
        ImageDraw.Draw(big).text((0, SIZE * SS), text, font=font, fill=255, anchor="ls")
        small = big.resize((big.width // SS, big.height // SS), Image.Resampling.BOX)
        rot = small.transpose(Image.Transpose.ROTATE_90)  # the top row becomes the left column
        mp = rot.load()
        ox = base_x - SIZE  # the baseline row of `small` is SIZE
        oy = START_Y - rot.height + 1
        for y in range(rot.height):
            for x in range(rot.width):
                v = mp[x, y]
                if v:
                    X, Y = ox + x, oy + y
                    assert x0 <= X < x0 + w and y0 <= Y < y0 + h, (X, Y)
                    px[X, Y] = 15 - round(v * 14 / 255)
        print(f"{text!r}: {small.getbbox()[2]} px long")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(f"written {OUT.relative_to(ROOT)}")


main()
