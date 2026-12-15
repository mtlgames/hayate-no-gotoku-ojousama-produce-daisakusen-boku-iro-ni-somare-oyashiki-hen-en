"""Graphics pipeline: extract -> import with no edits is byte-identical; edits land exactly; shared tiles move."""
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
from check_rom import ROOT as _  # noqa: E402,F401

ROM_OK = any((ROOT / "rom").glob("*.nds"))
pytestmark = pytest.mark.skipif(not ROM_OK, reason="no dump in rom/")

# pilot asset, OBJ with linear twin (+ stale NCGR), BG 4bpp/8bpp maps, a borrowed map, a BG linear twin
SAMPLES = ["Bg/title_obj_m", "Bg/map2_obj_m", "Bg/map1_obj_m", "Bg/config_obj_s", "Bg/config_bg_s",
           "Bg/KONAMI_logo", "Bg/bg_027", "Bg/map1_bg_s1", "Bg/contest_audience_char02"]


@pytest.fixture(scope="module")
def files():
    return gfx.retail_files()


@pytest.mark.parametrize("key", SAMPLES)
def test_roundtrip_identical(files, key, tmp_path):
    if not any(key + e in files for e in (".NCGR", ".NCBR")):
        pytest.skip(f"{key} not in this ROM")
    assert gfx.roundtrip(files, key, tmp_path) == {}


def test_extract_png_is_indexed_and_upright(files, tmp_path):
    paths = gfx.extract(files, "Bg/title_obj_m", tmp_path, ["c05"])
    from PIL import Image
    img = Image.open(paths[0])
    assert img.mode == "P" and img.size == (112, 32)  # stored 32 x 112, shown rotated
    assert gfx.view_id_of(paths[0]) == "Bg/title_obj_m:c05"


def test_pilot_import_exact(files):
    """gfx/out/title_menu imports in place (all states drawn alike) and re-decodes to the PNGs (plan verifies)."""
    if not (gfx.OUT / "title_menu").is_dir():
        pytest.skip("pilot not rendered")
    changes = gfx.import_all(files, "title_menu", log=None)
    assert set(changes) == {"Bg/title_obj_m.NCGR", "Bg/title_obj_m.NCBR", "Bg/titile_obj_m.NCGR"}
    assert changes["Bg/title_obj_m.NCGR"] == changes["Bg/titile_obj_m.NCGR"]
    for name, data in changes.items():
        assert len(data) == len(files[name])


def test_render_is_reproducible(files, tmp_path):
    if not (gfx.GFX / "title_menu.tsv").is_file():
        pytest.skip("no pilot tsv")
    gfx.render(files, "title_menu", tmp_path)
    for png in tmp_path.glob("*.png"):
        assert png.read_bytes() == (gfx.OUT / "title_menu" / png.name).read_bytes(), png.name


def _edit(files, key, vid, fn):
    v = gfx.View(files, key, vid)
    canvas = v.render()
    fn(canvas, v)
    return gfx.plan(files, key, {v.id: canvas})


def test_bg_shared_tile_moves(files):
    def paint(canvas, v):
        t = Counter(c.t for c in v.consumers).most_common(1)[0][0]
        c, cx, cy, *_ = next(lay for lay in v.layout if lay[0].t == t)
        for y in range(2, 6):
            for x in range(2, 6):
                canvas[cy + y][cx + x] = c.pal * 16 + 3
    out, info = _edit(files, "Bg/KONAMI_logo", gfx.views_of(files, "Bg/KONAMI_logo")[0], paint)
    assert info["moved"] == 1 and info["fresh_tiles"] == 1
    assert set(out) == {"Bg/KONAMI_logo.NCGR", "Bg/konami_logo.NSCR"}


def test_bg_linear_twin_kept_in_step(files):
    key = "Bg/map1_bg_s1"
    vid = gfx.views_of(files, key)[0]

    def paint(canvas, v):
        c, cx, cy, *_ = v.layout[0]
        canvas[cy + 3][cx + 3] = (canvas[cy + 3][cx + 3] & 0xF0) | 1 if canvas[cy + 3][cx + 3] & 15 != 1 else 2
    out, _ = _edit(files, key, vid, paint)
    assert {key + ".NCGR", key + ".NCBR"} <= set(out)


def test_obj_shared_tile_moves_and_limit(files):
    def bump(canvas, v):
        c, cx, cy, *_ = v.layout[0]
        for y in range(c.h):
            for x in range(c.w):
                p = canvas[cy + y][cx + x]
                if p & 15:
                    canvas[cy + y][cx + x] = (p & 0xF0) | ((p & 15) % 15 + 1)
    out, info = _edit(files, "Bg/contest_audience_char02", "c00", bump)
    assert info["moved"] == 1 and "Cell/contest_audience_char02.NCER" in out
    # title_obj_m is 1018 of 1024 tiles: redrawing OK (c20) without its disabled copy (c21) can't fit
    with pytest.raises(gfx.GfxError, match="OBJ mapping holds 1024"):
        _edit(files, "Bg/title_obj_m", "c20", lambda canvas, v: canvas[10].__setitem__(10, 3))
