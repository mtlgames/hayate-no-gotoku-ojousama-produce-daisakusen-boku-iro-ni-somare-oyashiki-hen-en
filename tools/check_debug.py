"""Cold boot the scene library, verify coverage and exercise the IKA viewer."""
from pathlib import Path
import subprocess
import sys
import zlib

import ndspy.rom

from check_rom import ROOT
from debug.view import fields
from skill import SCRIPTS

SCENES = ROOT/"tools/debug/scenes.tsv"
ROM = ROOT/"build/hayate_en.nds"
STATES = ROOT/"work/states"


def manifest():
    rows = {}
    for line in SCENES.read_text(encoding="utf8").splitlines():
        data, _, route = line.partition("#")
        if not data.strip():
            continue
        name, flag, duration = data.strip().split("\t")
        assert name.isidentifier() and name not in rows, name
        address, value = (int(n, 16) for n in flag.split("="))
        assert 0x02000000 <= address < 0x02400000 and 0 <= value <= 255, name
        assert int(duration) > 0
        rows[name] = route.split()
    return rows


def coverage(rows, rom):
    names = {Path(rom.filenames.filenameOf(i)).stem for i, data in enumerate(rom.files)
             if data.startswith(b"IKA SEQ SYSTEM ")}
    # These five files are not standalone story or contest scenes.
    names -= {"cont_mesage", "cpu_param", "slg_eff", "slg_start", "slg_test"}
    assert len(names) == 192 and names <= rows.keys(), sorted(names-rows.keys())
    modes = {int(route[0]) for route in rows.values() if route}
    assert {7, 8, 9, 10, 14, 15, 16, 17, 19, 21, 22, 23, 24, 27, 28, 29, *range(34, 43),
            46, 47, *range(51, 69), 70} <= modes
    assert {"title_menu", "credits", "ending", "cg", "game_results", "training_results",
            "opponent_confirm", "winner", "results", "load_error", "save_error",
            "delete_error"} <= rows.keys()
    index = dict(fields(rom))
    for kind in ("dialogue", "speaker", "choice", "contest", "arm9"):
        assert any(group == kind for group, _ in index.values())
    assert all(len(raw) <= 251 for _, raw in index.values())
    print(f"{len(rows)} scenes, {len(index)} viewer IDs", flush=True)


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)


def main():
    if not ROM.exists():
        run("build.py")
    rows = manifest()
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    coverage(rows, rom)
    run(Path(SCRIPTS)/"scene_states.py", "regen", SCENES, "--rom", ROM,
        "--warp", "tools/debug/warp.lua", "--out", STATES, "--jobs", "6")
    for name, route in rows.items():
        for ext in (".dst", ".png"):
            assert (STATES/(name+ext)).stat().st_size > 0
        log = (STATES/"_run"/name/"log.txt").read_text(encoding="utf8")
        assert f"WARP {name} " in log and f"SCENE_OK {name} " in log, name
        if not route:
            assert "IKA " in log, name
        if not route or name.startswith("cont_appeal"):
            # qa-3 writes a 32-byte header followed by a zlib stream. Independently
            # check that the actual NitroFS script made it into the saved RAM.
            state = (STATES/(name+".dst")).read_bytes()
            assert state.startswith(b"DeSmuME SState"), name
            script = rom.getFileByName(f"scra/{name}.bin")
            assert script in zlib.decompress(state[32:]), name
    run("tools/debug/view.py", "adv_00_02:12e", "adv_00_22:5fc", "cont_mesage:30d",
        "arm9:101bc8", "sys_07_03:4730", "adv_op_00:150", "--out", "work/qa/check-view")
    print(f"Verified {len(rows)} states and proofs, plus the six-field viewer tour.")


if __name__ == "__main__":
    main()
