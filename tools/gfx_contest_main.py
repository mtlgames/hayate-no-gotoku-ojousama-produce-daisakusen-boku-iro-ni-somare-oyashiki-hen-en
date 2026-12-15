"""Post-pass for gfx/out/contest_main after `gfx.py render contest_main`: keep each button's text inside
the original text OBJs (first 4 OBJs of the cell) so the import needs no new tiles. See gfx_network.py.

    python -X utf8 tools/gfx.py render contest_main
    python -X utf8 tools/gfx_contest_main.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx_network  # noqa: E402

BUTTONS = [f"c{c:02d}" for c in (1, 2, 3, 4, 5, 6, 7, 8, 9, 68, 69, 77, 78, 79)]

if __name__ == "__main__":
    gfx_network.main([("contest_main", "Bg/contest_main_obj_m", [(c, 4) for c in BUTTONS])])
