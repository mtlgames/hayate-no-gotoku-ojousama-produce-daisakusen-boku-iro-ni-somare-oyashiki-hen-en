"""Reconcile the phase-1 graphics-text survey (docs/re/graphics.md) with the redraws in gfx/out/.

    python -X utf8 tools/survey_audit.py            exit 1 if any surveyed asset or named item is unaccounted for
    python -X utf8 tools/survey_audit.py --list     also print what covers each glob and item

1. Every asset glob in the survey tables (the backticked NitroFS globs in each row's first column) must match at least
   one redrawn picture (gfx/out/<group>/*.png, gfx/out/textures/tex/*.png), or have a row in gfx/survey.tsv.
2. Every row of gfx/survey.tsv is checked: `redrawn` needs a picture for that asset in gfx/out; `twin` (a
   byte-identical copy the importer keeps in step) needs its NCGR to equal the NCGR of the redrawn asset its reason
   starts with; `kept` and `latin` need a reason. Items name one asset (`bga/cg_022_l`) or one texture
   (`1Body/b_075:logo00`).
gfx/survey.tsv columns: asset, status (redrawn | twin | kept | latin), reason or what was drawn.
"""
import fnmatch
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "docs/re/graphics.md"
ITEMS = ROOT / "gfx/survey.tsv"


def redrawn_assets():
    """{asset: [png]} for every picture the build imports. A view `Bg__a.m=Bg__b` counts for both a and b."""
    out = {}
    for p in (ROOT / "gfx/out").rglob("*.png"):
        stem = p.name[:-4]
        if p.parent.name == "tex":
            asset, _, tex = stem.partition(".")
            names = [asset.replace("__", "/"), asset.replace("__", "/") + ":" + tex]
        else:
            head, _, view = stem.partition(".")
            names = [head.replace("__", "/")]
            if m := re.search(r"=([^.]+)$", view):
                names.append(m[1].replace("__", "/"))
        for n in names:
            out.setdefault(n, []).append(p)
    return out


def survey_globs():
    """[(line, glob)] from the first column of every table row in the survey."""
    globs = []
    for n, line in enumerate(SURVEY.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):          # the inventory tables end at the first section heading
            break
        if not line.startswith("| `"):
            continue
        first = line.split("|")[1]
        globs += [(n, g) for g in re.findall(r"`([^`]+)`", first) if "/" in g]
    return globs


def load_items():
    rows, errors = [], []
    for n, line in enumerate(ITEMS.read_text(encoding="utf-8").splitlines(), 1):
        if n == 1 or not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) != 3 or cols[1] not in ("redrawn", "twin", "kept", "latin") or not cols[2].strip():
            errors.append(f"{ITEMS.name}:{n}: need asset<TAB>redrawn|twin|kept|latin<TAB>reason: {line!r}")
            continue
        rows.append((n, *cols))
    return rows, errors


def main(argv):
    have = redrawn_assets()
    items, errors = load_items()
    listed = {a for _, a, _, _ in items}
    for n, glob in survey_globs():
        hits = sorted(a for a in have if ":" not in a and fnmatch.fnmatchcase(a, glob))
        cover = [a for a in listed if fnmatch.fnmatchcase(a.split(":")[0], glob)]
        if not hits and not cover:
            errors.append(f"graphics.md:{n}: `{glob}` has no redrawn picture and no gfx/survey.tsv row")
        elif "--list" in argv:
            print(f"{glob}: {len(hits)} redrawn assets{', items ' + ', '.join(sorted(cover)) if cover else ''}")
    files = None
    for n, asset, status, reason in items:
        if status == "redrawn" and asset not in have:
            errors.append(f"{ITEMS.name}:{n}: {asset} is marked redrawn but gfx/out has no picture for it")
        if status == "twin":
            if files is None:
                sys.path.insert(0, str(ROOT / "tools"))
                import gfx
                files = gfx.retail_files()
            src = reason.split()[0].rstrip(":,")
            if src not in have or files.get(asset + ".NCGR") is None or \
                    files.get(asset + ".NCGR") != files.get(src + ".NCGR"):
                errors.append(f"{ITEMS.name}:{n}: {asset} is not a byte-identical twin of redrawn {src}")
        if status not in ("redrawn", "twin") and asset in have and ":" not in asset:
            errors.append(f"{ITEMS.name}:{n}: {asset} is marked {status} but gfx/out redraws it")
    for e in errors:
        print(e)
    print(f"survey_audit: {len(survey_globs())} globs, {len(items)} items, errors {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
