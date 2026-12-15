"""Day-screen logo (Bg/today_bg:m=Bg/today_s): the English subtitle of the title logo.

    python -X utf8 tools/gfx_daylogo.py      # -> gfx/out/title_logo/Bg__today_bg.m=Bg__today_s.png

The small logo on the day card repeats the title logo. The title logo (gfx/out/title_logo, hand-made)
reads "Ojousama / Produce Operation" under the series mark; this clears お嬢様 / プロデュース大作戦 here
(the TM stays) and letters the same words in the subtitle's own blue-grey. The series mark and the
5 px slogan above it are kept, as on the title (D5) and as microprint (D13).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

VIEW = "Bg/today_bg:m=Bg/today_s"
OUT = gfx.OUT / "title_logo" / "Bg__today_bg.m=Bg__today_s.png"
CLEAR = [(66, 52, 116, 64), (64, 63, 153, 81)]       # x0, y0, x1, y1 (upright)
LINES = [("Ojousama", "LilitaOne-Regular.ttf@12", 0.9, 70, 53, 46),
         ("Produce Operation", "LilitaOne-Regular.ttf@14", 0.8, 64, 65, 89)]


def main():
    key, vid = gfx.split_id(VIEW)
    day = gfx.View(gfx.retail_files(), key, vid).image()
    pal = np.array(day.getpalette()[:768]).reshape(-1, 3).astype(float)
    d = np.array(day)
    white = int(d[85, 70])
    used = set()
    for x0, y0, x1, y1 in CLEAR:
        used |= set(np.unique(d[y0:y1, x0:x1]).tolist())
        d[y0:y1, x0:x1] = white
    cand = sorted(used | {white})
    cpal = pal[cand]
    ink = pal[min(cand, key=lambda i: pal[i].sum())]
    for text, font, xscale, x, y, w in LINES:
        mask = np.array(gfx.text_mask(text, font, xscale)[0]).astype(float) / 255
        cols = np.where(mask.max(0) > 0)[0]
        rows = np.where(mask.max(1) > 0)[0]
        mask = mask[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
        h, mw = mask.shape
        if mw > w:
            sys.exit(f"{text!r} is {mw} px wide, box {w}")
        x += (w - mw) // 2
        for j in range(h):
            for i in range(mw):
                a = mask[j, i]
                if a < 0.2:
                    continue
                rgb = ink * a + pal[d[y + j, x + i]] * (1 - a)
                d[y + j, x + i] = cand[int(np.argmin(((cpal - rgb) ** 2).sum(1)))]
    out = Image.fromarray(d, "P")
    out.putpalette(day.getpalette())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
