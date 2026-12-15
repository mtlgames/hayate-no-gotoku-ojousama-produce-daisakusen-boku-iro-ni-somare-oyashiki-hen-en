"""Redraws that gfx.py's flat TSV rows can't express, for the game_results group.

Run order: `python -X utf8 tools/gfx.py render game_results` first (the placeholder rows in gfx/game_results.tsv make
it write the unchanged views), then
    python -X utf8 tools/gfx_game_results.py
which rewrites those PNGs in gfx/out/game_results/. Uses the Art class of gfx_network_data.py.

1. Bg/gameresult_bg_m m0: the orange tab 入手アイテム (white letters, orange rings, brown shadow) over the item box.
2. Bg/gameresult_bg_m m1: the gloss 結果発表 in the white sticker under the RESULT logo.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx_network_data as nd  # noqa: E402

SRC = ROOT / "work/gfx/src/gameresult_bg_m"
OUT = ROOT / "gfx/out/game_results"
WHITE = (255, 255, 255)


def view(n):
    f = f"Bg__gameresult_bg_m.m=Bg__gameresult_bg_m{n}.png"
    return nd.Art(SRC / f, OUT / f)


def items_tab():
    a = view(0)
    # wipe the old lettering (tab area, rows 139..153): panel orange below its top edge (row 142), clear above it
    for y in range(138, 157):
        for x in range(16, 94):
            a.put(x, y, a.rgb(96, y) if y >= 141 else None)
    a.label("Rewards","TitanOne-Regular.ttf@11", (15, 138, 66, 14), WHITE,
            rings=[(255, 198, 66)], shadow=(148, 90, 0), shoff=(0, 1), dy=-1)
    a.save()


def gloss():
    a = view(1)
    rect = (143, 23, 43, 10)
    a.flat(rect, WHITE)
    a.label("Results", "TitanOne-Regular.ttf@10", rect, (255, 189, 49), dy=-1)
    a.save()


def main():
    items_tab()
    gloss()
    nd.clip_footprint("game_results")


if __name__ == "__main__":
    main()
