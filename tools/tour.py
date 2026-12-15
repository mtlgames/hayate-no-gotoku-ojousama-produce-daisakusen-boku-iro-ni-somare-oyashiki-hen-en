"""Phase 8 scene tour: cold-boot every scene in tools/debug/scenes.tsv, shoot it, make upright sheets.

    python -X utf8 tools/tour.py [NAME..] [--rom build/hayate_en.nds] [--out work/qa/tour/scenes] [--jobs 10]
    python -X utf8 tools/tour.py --jp          # the same tour on the original ROM -> work/qa/tour_jp/scenes

Each scene is its own cold boot through tools/debug/warp.lua (no SCENE_FLAG, so the run keeps going after
the warp lands). Story and contest-appeal scenes (no menu route in scenes.tsv) tap the speech box every
--tap frames for --pages pages; menu scenes are held for --hold frames. Frames are shot every --every
frames into work/qa/tour_runs/<rom>/<scene>/, and sheet.py keeps the changed ones (rotated upright,
full size) as <out>/<scene>.png (+ _2, _3 when a scene overflows one page). A scene is skipped when its
`done` file names the current ROM's SHA-1, so a killed tour resumes. Exit 1 if any scene failed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rom import ROOT  # noqa: E402
from skill import SCRIPTS  # noqa: E402

SCENES = ROOT / "tools/debug/scenes.tsv"
JP_ROM = next((ROOT / "rom").glob("*.nds"), None)


def scenes():
    rows = []
    for line in SCENES.read_text(encoding="utf8").splitlines():
        data, _, route = line.partition("#")
        if not data.strip():
            continue
        name, _flag, frames = data.strip().split("\t")
        rows.append((name, int(frames), bool(route.split())))
    return rows


def pages(out, name):
    """<name>.png and <name>_2.png.. only: `title_*` must not catch title_menu."""
    return [p for p in out.glob(f"{name}*.png")
            if p.stem == name or (p.stem.startswith(name + "_") and p.stem[len(name) + 1:].isdigit())]


def make_sheet(name, run, out, first):
    """One frame per row at zoom 2 (readable beside its JP twin), 3 per page, no frame dropped, so the
    EN and JP tours give the same pages."""
    for old in pages(out, name):
        old.unlink(missing_ok=True)
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), str(run),
                           "--from", str(first), "--rotate", "270", "--zoom", "2", "--cols", "1",
                           "--max", "3", "--changed", "0", "--out", str(out / f"{name}.png")],
                          cwd=ROOT, capture_output=True, text=True)


def tour_one(name, frames, menu, rom, sha, out, runs, args):
    run = runs / name
    done = run / "done"
    if args.sheets_only:
        shots = sorted(int(p.stem[1:]) for p in run.glob("f*.png") if p.stem[1:].isdigit())
        sheet = make_sheet(name, run, out, shots[0])
        return name, "ok" if not sheet.returncode else f"FAIL sheet {sheet.stderr.strip()[-200:]}"
    if done.exists() and done.read_text().strip() == sha and any(out.glob(f"{name}.png")):
        return name, "skip"
    if run.exists():
        shutil.rmtree(run)
    for old in pages(out, name):  # not name_* globs: `name` must not delete name_confirm's pages
        old.unlink(missing_ok=True)
    story = not menu and not name.startswith("cont_appeal")
    if story:
        shots = [frames + 40 + k * args.tap for k in range(args.pages)]
    else:
        shots = sorted({max(30, frames - 30), frames + 90, *(frames + k * args.hold // 4 for k in range(1, 5))})
    total = shots[-1] + 10
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(rom), "--out", str(run),
           "--script", "tools/debug/warp.lua", "--var", f"SCENE='{name}'", "--frames", str(total),
           "--shots", ",".join(map(str, shots)), "--timeout", "1800"]
    if story:
        cmd += ["--route-str", f"{frames} -", "--mash", str(args.tap), "--mash-key", "t100,90"]
    log = runs / f"{name}.log"
    with log.open("w", encoding="utf8") as f:
        code = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
    if code:
        return name, f"FAIL emu {code} ({log.relative_to(ROOT)})"
    sheet = make_sheet(name, run, out, shots[0])
    if sheet.returncode:
        return name, f"FAIL sheet {sheet.stderr.strip()[-200:]}"
    done.write_text(sha)
    return name, "ok"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--rom", type=Path, default=ROOT / "build/hayate_en.nds")
    parser.add_argument("--jp", action="store_true", help="tour the original ROM into work/qa/tour_jp/scenes")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jobs", type=int, default=10)
    parser.add_argument("--tap", type=int, default=150, help="frames between speech-box taps (story scenes)")
    parser.add_argument("--pages", type=int, default=12, help="shots (one per tap) per story scene")
    parser.add_argument("--hold", type=int, default=600, help="frames held after a menu warp")
    parser.add_argument("--sheets-only", action="store_true", help="rebuild the sheets from the kept runs")
    args = parser.parse_args()
    rom = (JP_ROM if args.jp else args.rom).resolve()
    out = (args.out or ROOT / ("work/qa/tour_jp/scenes" if args.jp else "work/qa/tour/scenes")).resolve()
    runs = ROOT / "work/qa/tour_runs" / ("jp" if args.jp else "en")
    out.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha1(rom.read_bytes()).hexdigest()
    rows = [r for r in scenes() if not args.names or r[0] in args.names]
    missing = set(args.names) - {r[0] for r in rows}
    if missing:
        parser.error(f"unknown scenes: {' '.join(sorted(missing))}")
    print(f"{len(rows)} scenes on {rom.name} ({sha[:12]})", flush=True)
    failed = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, status in pool.map(lambda r: tour_one(*r, rom, sha, out, runs, args), rows):
            print(name, status, flush=True)
            if status.startswith("FAIL"):
                failed.append(name)
    if failed:
        sys.exit(f"{len(failed)} scenes failed: {' '.join(failed)}")


if __name__ == "__main__":
    main()
