"""gfx.py render with one extra TSV column, `mode`, for lettering that sits on shaded artwork (no flat `paper` works).

  python -X utf8 tools/gfx_produce.py render GROUP [GROUP..]     # same output as tools/gfx.py render GROUP

`mode` repaints the `clear` rects before the English is drawn (everything else in the TSV is gfx.py's):

  near                  every cleared pixel takes the colour of the nearest pixel outside all the clear rects
                        (4-neighbour distance, up/down before left/right). For lettering over soft shapes.
  WIN;WIN;..|x,y,w,h;.. repaints ONE clear rect from other pictures of the same plate (windows) where the
                        lettering differs. WIN is `[VIEW]@x,y`: the corner of a window the size of the clear rect,
                        in the same image when VIEW is empty (`c31@22,4` is another cell). The rects after `|` are
                        clean samples of the plate (x,y,w,h relative to each window's corner). A window colour is
                        mapped to this picture's colour from the samples (so plates in other palettes work, and a
                        colour seen only in lettering maps to nothing). Each pixel takes the most common mapped
                        colour; a pixel no window can answer copies the nearest repainted pixel on its row.
  up                    every cleared pixel copies the pixel just above its clear rect (flat bands).
  strokes[:DARKEST[:GROW]]
                        only the dark lettering pixels (shades 1..DARKEST of their palette row, default 4) and GROW
                        px around them (default 1) take a neighbour's colour, for Japanese drawn over art that must
                        stay (the English watermark on the stat cells).
Several rows may share a view: each clears its own rects, only a row with `en` draws text.
"""
import sys
from collections import Counter, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

# status_bg_m keeps the six TYPE badges in its bare tile sheet (patched into the map at run time); until tools/gfx.py
# lists it in SHEET_TOO this wrapper does
gfx.SHEET_TOO.add("Bg/status_bg_m")
_files = None
_views = {}
_orig_draw_row = gfx.draw_row


def _image_of(src_key, vid):
    global _files
    if _files is None:
        _files = gfx.retail_files()
    k = (src_key, vid)
    if k not in _views:
        _views[k] = gfx.View(_files, src_key, vid).image()
    return _views[k]


def _near(img, rects):
    W, H = img.size
    px = img.load()
    inside = set()
    for x0, y0, w, h in rects:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if 0 <= x < W and 0 <= y < H:
                    inside.add((x, y))
    known = deque()
    seen = {}
    for y in range(H):
        for x in range(W):
            if (x, y) not in inside:
                continue
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                n = (x + dx, y + dy)
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in inside and n not in seen:
                    seen[n] = px[n]
                    known.append(n)
    out = {}
    # multi-source BFS from the pixels bordering the clear; vertical neighbours are tried first
    queue = deque((p, seen[p]) for p in known)
    visited = set(known)
    while queue:
        (x, y), v = queue.popleft()
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            n = (x + dx, y + dy)
            if n in inside and n not in visited:
                visited.add(n)
                out[n] = v
                queue.append((n, v))
    for (x, y), v in out.items():
        px[x, y] = v


def _windows(img, row, view):
    (rx, ry, rw, rh), = gfx.rects(row["clear"], view.origin if view is not None else (0, 0))
    spec, _, samples = row["mode"].partition("|")
    samp = [tuple(int(v) for v in s.split(",")) for s in samples.split(";") if s.strip()]
    key, own = gfx.split_id(row["src"])
    four = view is None or view.prime.bpp == 4
    nib = 15 if four else 255
    base = img.copy()
    px = img.load()
    pals = Counter(px[x, y] >> 4 for y in range(ry, ry + rh) for x in range(rx, rx + rw) if px[x, y])
    pal = pals.most_common(1)[0][0] if (pals and four) else 0
    wins = []
    for part in spec.split(";"):
        part = part.strip()
        if not part:
            continue
        name, _, pos = part.partition("@")
        wx, wy = (int(v) for v in pos.split(","))
        wimg = _image_of(key, name or own)  # always the retail picture, never an earlier row's edits
        wp = wimg.load()
        pairs = {}
        for (x0, y0, w, h) in samp:
            for j in range(h):
                for i in range(w):
                    q = wp[wx + x0 + i, wy + y0 + j] & nib
                    p = base.getpixel((rx + x0 + i, ry + y0 + j)) & nib
                    pairs.setdefault(q, Counter())[p] += 1
        wins.append((wp, wx, wy, {q: c.most_common(1)[0][0] for q, c in pairs.items()}))
    if not wins:
        raise gfx.GfxError(f"{row['id']}: mode has no window")
    for dy in range(rh):
        vals = []
        for dx in range(rw):
            votes = Counter()
            for wp, wx, wy, cmap in wins:
                c = wp[wx + dx, wy + dy] & nib
                if c in cmap:
                    votes[cmap[c]] += 1
            vals.append(votes.most_common(1)[0][0] if votes else None)
        for dx in range(rw):
            v = vals[dx]
            if v is None:
                left = next((vals[i] for i in range(dx - 1, -1, -1) if vals[i] is not None), None)
                right = next((vals[i] for i in range(dx + 1, rw) if vals[i] is not None), None)
                v = left if left is not None else (right if right is not None else 0)
            px[rx + dx, ry + dy] = (pal << 4 | v) if (v and four) else v


def _strokes(img, rects, darkest=4, grow=1):
    """Repaint only the dark lettering (shades 1..darkest of each 16-colour palette row) and `grow` px around it,
    so art behind it stays."""
    px = img.load()
    inside = {(x, y) for x0, y0, w, h in rects for x in range(x0, x0 + w) for y in range(y0, y0 + h)}
    ink = {p for p in inside if 1 <= px[p] & 15 <= darkest}
    for _ in range(grow):
        ink |= {(x + dx, y + dy) for x, y in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1)} & inside
    _near(img, [(x, y, 1, 1) for x, y in ink])


def _inpaint(img, row, view):
    mode = row["mode"].strip()
    if mode.startswith("strokes"):
        _strokes(img, gfx.rects(row["clear"], view.origin if view is not None else (0, 0)),
                 *(int(v) for v in mode.split(":")[1:]))
    elif mode == "near":
        _near(img, gfx.rects(row["clear"], view.origin if view is not None else (0, 0)))
    elif mode == "up":
        px = img.load()
        for x0, y0, w, h in gfx.rects(row["clear"], view.origin if view is not None else (0, 0)):
            for x in range(x0, x0 + w):
                v = px[x, y0 - 1]
                for y in range(y0, y0 + h):
                    px[x, y] = v
    else:
        _windows(img, row, view)


def _fix_palettes(img, view):
    """4bpp BG maps give each 8x8 tile one palette (the map entry's). Pixels painted from a neighbouring tile or with a
    fixed index may carry another palette: recolour them to the nearest colour of the tile's own palette."""
    if view is None or view.kind != "map" or view.prime.bpp != 4:
        return
    Wst = view.size[0]  # stored width; upright (ux, uy) = (Y, Wst - 1 - X)
    tilepal = {}
    for c, cx, cy, hf, vf in view.layout:
        for y in range(8):
            for x in range(8):
                X, Y = view._canvas_xy(c, cx, cy, hf, vf, x, y)
                tilepal[(Y, Wst - 1 - X)] = c.pal
    px = img.load()
    pal = view.pal
    cache = {}
    for (ux, uy), tp in tilepal.items():
        v = px[ux, uy]
        if v & 15 and v >> 4 != tp:
            key = (v, tp)
            if key not in cache:
                r, g, b = pal[v * 3:v * 3 + 3]
                cache[key] = min(range(1, 16), key=lambda k: (pal[(tp * 16 + k) * 3] - r) ** 2 +
                                 (pal[(tp * 16 + k) * 3 + 1] - g) ** 2 + (pal[(tp * 16 + k) * 3 + 2] - b) ** 2)
            px[ux, uy] = tp * 16 + cache[key]


def draw_row(img, row, view=None):
    if (row.get("mode") or "").strip():
        _inpaint(img, row, view)
        row = dict(row, clear="")
    out = _orig_draw_row(img, row, view)
    _fix_palettes(img, view)
    return out


gfx.draw_row = draw_row


def main(argv):
    if len(argv) < 2 or argv[0] != "render":
        print(__doc__)
        return 1
    files = gfx.retail_files()
    for group in argv[1:]:
        gfx.render(files, group)
        print(f"rendered {group}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
