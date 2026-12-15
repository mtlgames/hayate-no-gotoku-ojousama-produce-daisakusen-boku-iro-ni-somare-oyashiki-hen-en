"""batches.py adapter and tools/textfit.py layout."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import textfit  # noqa: E402


def test_cells_count_ascii_fullwidth_and_placeholders():
    assert textfit.cells("Nagi") == 4
    assert textfit.cells("♪") == 2
    assert textfit.cells("@p-san") == 20 + 4  # the player name: 10 fullwidth characters
    assert textfit.cells("%2d days") == 2 + 5
    assert textfit.cells("@j{3}") == 8  # @j draws the selected character's given name (Hermione = 8)


def test_wrap_keeps_hard_breaks_and_words():
    text = "Then I'm stronger than Sakuya-san.@nCome watch me practice!"
    assert textfit.wrap(text, 30) == ["Then I'm stronger", "than Sakuya-san.", "Come watch me practice!"]
    assert textfit.wrap("a{br}b", 30) == ["a", "b"]
    assert textfit.layout("one line", 10, wraps=False) == ["one line"]


def test_batches_selftest():
    out = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "--selftest"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
    assert "selftest ok" in out.stdout


def test_arm9_boxes_cover_script():
    import json
    ids = [e["id"] for e in json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))["entries"]]
    table = [line.split("\t")[0] for line in (ROOT / "tbl/arm9_boxes.tsv").read_text(encoding="utf-8").splitlines()
             if line and not line.startswith("#")]
    assert table == ids
