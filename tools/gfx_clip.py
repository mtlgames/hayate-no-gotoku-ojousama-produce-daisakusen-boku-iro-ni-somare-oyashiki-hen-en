"""clip.py GROUP [KEY..] : revert redrawn pixels that would force the importer to relocate tiles (new tiles).

Repeats the conflict analysis of gfx.plan; every consumer it would move has the pixels it changes put back to the
retail picture, until nothing moves. Rewrites gfx/out/GROUP/*.png in place and prints what was reverted."""
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

group = sys.argv[1]
only = set(sys.argv[2:])
files = gfx.retail_files()
by_key = gfx.collect(files, group)


def moved_consumers(key, edited):
    prime = gfx.primary(files, key)
    views = []
    for vid in gfx.views_of(files, key):
        try:
            v = gfx.View(files, key, vid)
        except gfx.GfxError:
            continue
        full = f"{key}:{vid}"
        v.demands(edited[full] if full in edited else v.render())
        views.append(v)
    consumers = [c for v in views for c in v.consumers]
    units = {}
    for c in consumers:
        per = {}
        for (p, u), d in zip(prime.positions(c.t, c.w, c.h, c.obj), c.demand):
            if d is not None:
                per.setdefault(u, {})[p] = d
        for u, dem in per.items():
            units.setdefault(u, []).append((c, dem))
    orig = prime.px
    relocate = set()
    for u, members in units.items():
        same = [m for m in members if all(orig[p] == v for p, v in m[1].items())]
        changed = [m for m in members if m not in same]
        if not changed:
            continue
        groups = []
        for c, dem in changed:
            for g in groups:
                if all(g[0].get(p, v) == v for p, v in dem.items()):
                    g[0].update(dem)
                    g[1].append(c)
                    break
            else:
                groups.append([dict(dem), [c]])
        sheet = [g for g in groups if any(c.ref is None for c in g[1])]
        if same or sheet:
            keep = sheet[0] if sheet and not same else None
        else:
            keep = max(groups, key=lambda g: len(g[1]))
        for g in groups:
            if g is not keep:
                relocate.update(id(c) for c in g[1])
    return prime, views, [c for c in consumers if id(c) in relocate]


for key, edited in by_key.items():
    if only and key not in only:
        continue
    touched = defaultdict(int)
    for rnd in range(12):
        prime, views, moved = moved_consumers(key, edited)
        if not moved:
            break
        by_view = defaultdict(list)
        for c in moved:
            by_view[c.view].append(c)
        for v, cs in by_view.items():
            full = v.id
            if full not in edited:
                continue
            canvas = edited[full]
            base = v.render()
            for c in cs:
                idx = {id(x): (cx, cy, hf, vf) for x, cx, cy, hf, vf in v.layout}[id(c)]
                pos = prime.positions(c.t, c.w, c.h, c.obj)
                for i, ((p, _), d) in enumerate(zip(pos, c.demand)):
                    if d is None or d == prime.px[p]:
                        continue
                    X, Y = v._canvas_xy(c, *idx, i % c.w, i // c.w)
                    if canvas[Y][X] != base[Y][X]:
                        canvas[Y][X] = base[Y][X]
                        touched[full] += 1
    else:
        print(key, "still moving after 12 rounds")
    for full, n in sorted(touched.items()):
        v = gfx.View(files, key, full.split(":", 1)[1] if ":" in full[len(key):] else full)
        png = next(p for p in (ROOT / "gfx/out" / group).glob("*.png") if gfx.view_id_of(p) == full)
        im = Image.open(png)
        stored = im.transpose(Image.Transpose.ROTATE_270)
        W, H = stored.size
        stored.putdata([x for row in edited[full] for x in row])
        stored.transpose(Image.Transpose.ROTATE_90).save(png)
        print(f"{full}: {n} pixels put back")
    prime, views, moved = moved_consumers(key, edited)
    print(key, "moved after clipping:", len(moved))
