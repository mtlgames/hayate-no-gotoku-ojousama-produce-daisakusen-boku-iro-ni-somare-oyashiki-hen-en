"""Post-pass for gfx/out/network after `gfx.py render network`: keep each button's text inside the
original text OBJs so the import needs no new tiles.

Back/OK buttons are a text layer (the first N OBJs of the cell) over a body shared by several buttons.
A pixel that leaves the original glyph footprint would land on a shared body tile, so outside the footprint
the picture is forced back to the body underneath. Run after render, before import:

    python -X utf8 tools/gfx.py render network
    python -X utf8 tools/gfx_network.py
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx as g  # noqa: E402

ROOT = g.ROOT


def footprint_clip(files, key, vid, n, png):
    """Outside the opaque pixels of the first n OBJs of the cell, show the body (the other OBJs) only."""
    full = g.View(files, key, vid)
    text = g.View(files, key, vid)
    text.layout = text.layout[:n]
    body = g.View(files, key, vid)
    body.layout = body.layout[n:]
    mask = text.render()
    low = body.render()
    rows = g.load_png(png, full)
    changed = 0
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if mask[y][x] & 15:  # the original text OBJs are opaque here
                continue
            if v != low[y][x]:
                row[x] = low[y][x]
                changed += 1
    W, H = full.size
    stored = Image.frombytes("P", (W, H), bytes(v for row in rows for v in row))
    src = Image.open(png)
    stored.putpalette(src.getpalette())
    up = stored.transpose(Image.Transpose.ROTATE_90)
    up.info = dict(src.info)
    up.save(png)
    return changed


def main(groups):
    files = g.retail_files()
    out = ROOT / "gfx" / "out"
    for group, key, cells in groups:
        for vid, n in cells:
            png = out / group / (key.replace("/", "__") + f".{vid}.png")
            if not png.exists():
                print("missing", png)
                continue
            print(group, key, vid, "clipped", footprint_clip(files, key, vid, n, png), "pixels")


NETWORK = [("network", "Bg/network_obj_m", [(f"c{c}", 4) for c in (17, 18, 19, 20, 21, 22)])]

if __name__ == "__main__":
    main(NETWORK)
