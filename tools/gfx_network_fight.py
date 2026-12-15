"""Redraws that gfx.py's flat TSV rows can't express, for the network_fight group. Needs tools/gfx_network_data.py
(Art class). Run order: `tools/gfx.py render network_fight` first (the placeholder rows in gfx/network_fight.tsv make it
write the unchanged views), then `python -X utf8 tools/gfx_network_fight.py`:
  - the Manual / Auto pills (Bg/network_fight_obj_m c03-c08): text lettered on a gradient pill, drawn in the cell's palette
  - the OPERATION SELECT screen (Bg/network_fight_bg_m): gloss under the logo and the tab caption.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx_network_data as nd  # noqa: E402

SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/out/network_fight"


def src_png(stem, name):
    return SRC / stem / f"Bg__{stem}.{name}.png"


def out_png(stem, name):
    return OUT / f"Bg__{stem}.{name}.png"


def pills():
    stem = "network_fight_obj_m"
    for cell, pal, text in [("c03", 3, "Manual"), ("c04", 2, "Manual"), ("c05", 4, "Manual"),
                            ("c06", 3, "Auto"), ("c07", 2, "Auto"), ("c08", 4, "Auto")]:
        a = nd.Art(src_png(stem, cell), out_png(stem, cell), fixedpal=pal)
        ink, edge = a.pal[pal * 16 + 0xF], a.pal[pal * 16 + (0x6 if pal == 2 else 0xA)]
        a.interp((18, 8, 85, 17))
        a.label(text, "LilitaOne-Regular.ttf@18", (18, 8, 85, 17), ink, rings=[edge])
        a.save()


def operation_select():
    stem = "network_fight_bg_m"
    a = nd.Art(src_png(stem, "m"), out_png(stem, "m"))
    # tab caption: white letters, orange outline, grey shadow
    a.copyrow((11, 38, 74, 4), 37)
    a.interp((11, 42, 74, 15))
    a.label("Control Select", "LilitaOne-Regular.ttf@13", (11, 41, 74, 15), nd.WHITE,
            rings=[(255, 173, 0)], shadow=(165, 150, 110))
    nd.subtitle_on(a, (138, 35, 42, 8), "Controls")
    a.save()


def main():
    pills()
    operation_select()


if __name__ == "__main__":
    main()
