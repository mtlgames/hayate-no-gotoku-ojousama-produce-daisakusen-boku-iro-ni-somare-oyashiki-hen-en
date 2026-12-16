"""Phase 8 choice gate: open every choice set (IKA op 99) on the English and the original ROM and measure it.

    python -X utf8 tools/check_choices.py [--jobs 10] [--only adv_00_22_0 ..]

For each 99 op of each script, warp.lua lands on the script, then jumps to the op (CHOICE) and shows the
"Your Selection" panel. Both shots are rotated upright and inkbox.py measures the black text in each of the
four option boxes. Choices are left-aligned in the original, so a set passes when every option the script
lists has ink, its left margin equals the original's, it keeps >= 2 px clear of the right end and >= 1 px of
the bottom, and no box past the last option has ink. Shots: work/qa/choices/<set>/{en,jp}; panel crops at
zoom 2 for visual QA: work/qa/tour/choices/<set>.png with the twin in work/qa/tour_jp/choices/. Exit 1 on
any failed set.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ndspy.rom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rom import ROOT  # noqa: E402
from skill import SCRIPTS  # noqa: E402

EN = ROOT / "build/hayate_en.nds"
JP = next((ROOT / "rom").glob("*.nds"))
OUT = ROOT / "work/qa/choices"
OPEN, OPTION, CLOSE = bytes((38, 153, 36, 0)), bytes((38, 154, 36, 2)), bytes((38, 155, 36, 0))
BOXES = [(214, 48 + 48 * i, 148, 28) for i in range(4)]  # option interiors in the upright 384x256 frame
PANEL = "128,192,128,192"  # the touch-screen half holding the panel, raw coordinates
PY = [sys.executable, "-X", "utf8"]
# Frames the scene's first line gets before the jump's tap (warp.lua CHOICE_WAIT): English types ~6 frames a
# character, and the 84-character first line of adv_02_23 needs ~550; a tap during typing only completes it.
CHOICE_WAIT = 900


def scene_frames():
    frames = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines():
        data = line.partition("#")[0].split()
        if len(data) == 3:
            frames[data[0]] = int(data[2])
    return frames


def choice_sets():
    en, jp = (ndspy.rom.NintendoDSRom.fromFile(str(p)) for p in (EN, JP))
    sets = []
    for i, data in enumerate(en.files):
        if not data.startswith(b"IKA SEQ SYSTEM "):
            continue
        name = en.filenames.filenameOf(i)
        stem = Path(name).stem
        jdata = jp.getFileByName(name)
        en_at = [m.start() for m in re.finditer(re.escape(OPEN), data)]
        jp_at = [m.start() for m in re.finditer(re.escape(OPEN), jdata)]
        assert len(en_at) == len(jp_at), stem
        for k, (a, b) in enumerate(zip(en_at, jp_at)):
            options = data[a:data.index(CLOSE, a)].count(OPTION)
            sets.append((f"{stem}_{k}", stem, a, b, options))
    return sets


def ink(png):
    out = subprocess.run([*PY, str(Path(SCRIPTS) / "inkbox.py"), str(png),
                          *(",".join(map(str, b)) for b in BOXES), "--ink", "0,0,0", "--diff", "60"],
                         capture_output=True, text=True).stdout
    boxes = []
    for line in out.splitlines():
        m = re.search(r"left (\d+) right (\d+) top (\d+) bottom (\d+)", line)
        boxes.append(tuple(map(int, m.groups())) if m else None)
    assert len(boxes) == 4, out
    return boxes


def shoot(rom, stem, offset, frames, out):
    if out.exists():
        shutil.rmtree(out)
    code = subprocess.run([*PY, str(Path(SCRIPTS) / "emu.py"), str(rom), "--out", str(out),
                           "--script", "tools/debug/warp.lua", "--var", f"SCENE='{stem}'",
                           "--var", f"CHOICE={offset}", "--var", f"CHOICE_WAIT={CHOICE_WAIT}",
                           "--frames", str(frames), "--timeout", "1800"],
                          cwd=ROOT, capture_output=True, text=True).returncode
    assert code == 0, f"emu {code} {out}"
    subprocess.run([*PY, str(Path(SCRIPTS) / "sheet.py"), str(out / "final.png"), "--rotate", "270",
                    "--div", "1", "--out", str(out / "up.png")], check=True, capture_output=True)
    log = (out / "log.txt").read_text(encoding="utf8")
    assert f"choice at {offset}" in log, f"never reached the choice: {out}"
    return ink(out / "up.png")


def check(item, frames):
    name, stem, en_off, jp_off, options = item
    budget = frames.get(stem, 900) + CHOICE_WAIT + 480
    try:
        en = shoot(EN, stem, en_off, budget, OUT / name / "en")
        jp = shoot(JP, stem, jp_off, budget, OUT / name / "jp")
    except AssertionError as e:
        return name, [str(e)]
    problems = []
    for i, (e, j) in enumerate(zip(en, jp)):
        if i < options:
            if e is None:
                problems.append(f"option {i+1}: no ink")
                continue
            # First glyphs differ in side bearing (kana, quotes): the text origin is the same within 4 px.
            # A full-width "（" inks only the right half of its cell; such an option has the right origin when it
            # lines up with a sibling option that does match the original.
            aligned = any(k != i and o and jo and abs(o[0] - jo[0]) <= 4 and abs(e[0] - o[0]) <= 1
                          for k, (o, jo) in enumerate(zip(en[:options], jp)))
            if j and abs(e[0] - j[0]) > 4 and not aligned:
                problems.append(f"option {i+1}: left margin {e[0]} vs original {j[0]}")
            if e[1] < 2:
                problems.append(f"option {i+1}: right margin {e[1]}")
            if e[3] < 1:
                problems.append(f"option {i+1}: bottom margin {e[3]}")
        elif e is not None:
            problems.append(f"box {i+1} has ink but the set has {options} options")
    for lang, tour in (("en", "tour"), ("jp", "tour_jp")):
        dst = ROOT / "work/qa" / tour / "choices" / f"{name}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*PY, str(Path(SCRIPTS) / "sheet.py"), str(OUT / name / lang / "final.png"),
                        "--rotate", "270", "--crop", PANEL, "--zoom", "2", "--out", str(dst)],
                       check=True, capture_output=True)
    return name, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=10)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    sets = [s for s in choice_sets() if not args.only or s[0] in args.only]
    frames = scene_frames()
    print(f"{len(sets)} choice sets", flush=True)
    bad = 0
    lines = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, problems in pool.map(lambda s: check(s, frames), sets):
            status = "ok" if not problems else "FAIL " + "; ".join(problems)
            print(name, status, flush=True)
            lines.append(f"{name}\t{status}\n")
            bad += bool(problems)
    # tools/check_qa.py accepts this record only for the build it names. --only re-runs (an emulator
    # that hung, say) replace their rows in a record of the same build; any other build starts over.
    sha = hashlib.sha1(EN.read_bytes()).hexdigest()
    record = OUT / "results.tsv"
    if args.only:
        old = record.read_text(encoding="utf8").splitlines(keepends=True) if record.exists() else []
        if not old or old[0] != f"#build\t{sha}\n":
            lines = None
        else:
            redone = {line.split("\t")[0]: line for line in lines}
            lines = [redone.pop(line.split("\t")[0], line) for line in old[1:]] + list(redone.values())
    if lines is not None:
        record.write_text(f"#build\t{sha}\n" + "".join(lines), encoding="utf8")
    if bad:
        sys.exit(f"{bad} of {len(sets)} choice sets failed")
    print(f"All {len(sets)} choice sets pass")


if __name__ == "__main__":
    main()
