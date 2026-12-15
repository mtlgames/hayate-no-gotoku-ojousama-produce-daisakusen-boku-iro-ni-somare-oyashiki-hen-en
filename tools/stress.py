"""Phase 8 stress cases: the longest entered names on every screen that shows the name, plus the stat panel.

    python -X utf8 tools/stress.py [--rom build/hayate_en.nds] [--jobs 6]

Names are the widest the keyboard can enter, 10 characters: fullwidth Ｗ (`name_w`), kana ending in a small kana
(`name_kana`), and ASCII W (`ascii_w`, a pasted or edited name). Each case gives sheets in work/qa/tour/stress/
for the visual-QA gate (zoom 2, upright):

- <case>.png         the @p/@t lines (greeting, dialogue) drawn by the string viewer with that name;
- <case>_load.png    title -> LOAD GAME with work/saves/stress_<case>.dsv: slot 01 shows the name, date and the
                     panel shows the character, type, day and fans. Only the title path reads the slot list; a
                     warp into the save or load mode shows NO DATA;
- name_w_<scene>.png for name_w only, the warp scenes that print the entered name (name_confirm, day), and the
                     status screen (stat panel, longest labels).

The saves are real game saves, made once (they do not depend on the build): New Game with
tools/debug/name.lua holding the name, character select, My Room, Save data, slot 01, OK, run with
`emu.py --sav work/saves/blank.dsv` (an empty file) so DeSmuME writes DIR/<rom>.dsv. work/states/
stress_save_screen.dst is the save screen just before OK; from it:
    emu.py ROM --out D --state-in work/states/stress_save_screen.dst --sav work/saves/blank.dsv
           --route-str "6 t17,175;300 -" --script tools/debug/name.lua --var "PLAYER_NAME=<lua string>"
Exit 1 if any run fails.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rom import ROOT  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = [*PY, str(Path(SCRIPTS) / "emu.py")]
SHEET = [*PY, str(Path(SCRIPTS) / "sheet.py")]
OUT = ROOT / "work/qa/tour/stress"
RUNS = ROOT / "work/qa/stress/runs"
NAMES = {"name_w": "Ｗ" * 10, "name_kana": "あ" * 9 + "ぁ", "ascii_w": "W" * 10}
NAME_LINES = ["adv_op_00#0002", "adv_01_11#0004", "adv_03_25#0050"]  # every @p/@t field
NAME_SCENES = ["name_confirm", "day"]
# Cold boot, touch the title, LOAD GAME (twice: select, then open), let the slot list settle.
LOAD_ROUTE = "900 -;6 t128,96;600 -;6 t173,97;80 -;6 t173,97;400 -"


def lua_string(text):
    return "string.char(" + ",".join(str(b) for b in text.encode("cp932")) + ")"


def run(label, cmd):
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return label, proc.returncode, (proc.stdout + proc.stderr).strip()[-300:]


def sheet(src, out):
    for old in OUT.glob(f"{out}*.png"):
        if old.stem == out or old.stem[len(out) + 1:].isdigit():
            old.unlink()
    return run(f"sheet {out}", [*SHEET, *src, "--rotate", "270", "--zoom", "2", "--cols", "1", "--max", "3",
                                "--out", str(OUT / f"{out}.png")])


def jobs(rom):
    for case, name in NAMES.items():
        if case != "ascii_w":
            yield case, [*PY, "tools/debug/view.py", *NAME_LINES, "--rom", str(rom), "--player-name", name,
                         "--out", str(RUNS / case)], [RUNS / case / "final.png"]
        sav = ROOT / f"work/saves/stress_{case}.dsv"
        yield f"{case}_load", [*EMU, str(rom), "--out", str(RUNS / f"{case}_load"), "--route-str", LOAD_ROUTE,
                               "--sav", str(sav), "--timeout", "900"], [RUNS / f"{case}_load" / "final.png"]
    for scene in NAME_SCENES:
        yield f"name_w_{scene}", [*EMU, str(rom), "--out", str(RUNS / f"name_w_{scene}"), "--script",
                                  "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var",
                                  f"PLAYER_NAME={lua_string(NAMES['name_w'])}", "--frames", "900",
                                  "--timeout", "900"], [RUNS / f"name_w_{scene}" / "final.png"]
    yield "name_w_status", [*EMU, str(rom), "--out", str(RUNS / "name_w_status"), "--script",
                            "tools/debug/warp.lua", "--var", "SCENE='status'", "--frames", "900",
                            "--timeout", "900"], [RUNS / "name_w_status" / "final.png"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "build/hayate_en.nds")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    todo = list(jobs(args.rom.resolve()))
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda j: run(j[0], j[1]), todo))
    failed = 0
    for (label, _, shots), (_, code, tail) in zip(todo, results):
        if code:
            failed += 1
            print(f"{label} FAIL exit {code}: {tail}")
            continue
        if label in NAMES:  # viewer: every page it showed, in order
            shots = sorted((RUNS / label).glob("f*.png"), key=lambda p: p.name)
        _, scode, stail = sheet([str(p) for p in shots], label)
        print(f"{label} {'ok' if not scode else 'FAIL sheet ' + stail}")
        failed += bool(scode)
    for stale in ("name_w_save", "name_w_saved"):  # warp saves wrote no slot; replaced by <case>_load
        for old in OUT.glob(f"{stale}*.png"):
            old.unlink()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
