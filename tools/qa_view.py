"""Phase 8: show every IKA field and ARM9 string of the English build in the game's own box.

    python -X utf8 tools/qa_view.py run [--jobs 10] [--only STEM..]   viewer blocks -> work/qa/cover/view/<block>/
    python -X utf8 tools/qa_view.py sheets                             text-box crop sheets -> work/qa/tour/view/
    python -X utf8 tools/qa_view.py cover                              textcover.py: every ID shown (exit 0)

`run` splits the stable IDs (tools/debug/view.py, English payloads) into blocks of at most --size IDs,
one cold boot each, in parallel. A block is skipped when its `done` file names the current build's SHA-1,
so a killed run resumes. Each block logs `TEXT <code>` lines and keeps its strings.tsv for textcover.py.

`sheets` crops the text box (rotated upright, zoom 2) from each block's shots, keeps the first shot of
each distinct payload (14,805 speaker fields repeat a handful of names), and writes id-labelled sheets
of --per crops for visual QA. Each sheet's ids are listed beside it in <sheet>.ids.tsv.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent / "debug"))
from check_rom import ROOT  # noqa: E402
from skill import SCRIPTS  # noqa: E402
from view import stable_fields  # noqa: E402

ROM = ROOT / "build/hayate_en.nds"
OUT = ROOT / "work/qa/cover/view"
SHEETS = ROOT / "work/qa/tour/view"
CROP = "0,190,66,194"  # the speech box in raw 256x384 frames (before the 270-degree rotation)


def blocks(size, only=None):
    groups = {}
    for key, (_kind, raw) in stable_fields(lang="en"):
        stem = key.partition("#")[0]
        if only and stem not in only:
            continue
        groups.setdefault(stem, []).append((key, raw))
    out = []
    for stem, items in groups.items():
        for i in range(0, len(items), size):
            out.append((f"{stem}_{i // size:02d}", items[i:i + size]))
    return out


def build_sha():
    return hashlib.sha1(ROM.read_bytes()).hexdigest()


def run_block(name, items, sha):
    out = OUT / name
    done = out / "done"
    if done.exists() and done.read_text().strip() == sha:
        return name, "skip"
    if out.exists():
        shutil.rmtree(out)
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/view.py"), *(k for k, _ in items),
           "--rom", str(ROM), "--out", str(out), "--hold", "60", "--rate", "6"]
    log = OUT / f"{name}.log"
    with log.open("w", encoding="utf8") as f:
        code = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
    if code:
        return name, f"FAIL {code} (see {log.relative_to(ROOT)})"
    done.write_text(sha)
    return name, "ok"


def cmd_run(args):
    sha = build_sha()
    OUT.mkdir(parents=True, exist_ok=True)
    work = blocks(args.size, set(args.only or ()))
    print(f"{len(work)} blocks, {sum(len(i) for _, i in work)} ids, build {sha[:12]}", flush=True)
    failed = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, status in pool.map(lambda b: run_block(*b, sha), work):
            print(name, status, flush=True)
            if status.startswith("FAIL"):
                failed.append(name)
    if failed:
        sys.exit(f"{len(failed)} blocks failed: {' '.join(failed)}")


def shots():
    """(id, payload hex, png) in block order, from each block's pages.tsv and log."""
    for block in sorted(p for p in OUT.iterdir() if p.is_dir()):
        pages = {}
        for line in (block / "pages.tsv").read_text(encoding="ascii").splitlines():
            key, _code, hexdata, *_ = line.split("\t")
            pages[key] = hexdata
        for line in (block / "log.txt").read_text(encoding="utf8").splitlines():
            if line.startswith("VIEW "):
                _, key, _, frame, *_ = line.split()
                yield key, pages[key], block / f"f{int(frame):06d}.png"


def cmd_sheets(args):
    seen, picked = set(), []
    for key, payload, png in shots():
        if payload not in seen:
            seen.add(payload)
            picked.append((key, png))
    if SHEETS.exists():
        shutil.rmtree(SHEETS)
    SHEETS.mkdir(parents=True)
    tmp = ROOT / "work/qa/view_src"
    if tmp.exists():
        shutil.rmtree(tmp)
    jobs = []
    for n, i in enumerate(range(0, len(picked), args.per), 1):
        part = picked[i:i + args.per]
        src = tmp / f"view_{n:04d}"
        src.mkdir(parents=True)
        files = []
        for j, (key, png) in enumerate(part):
            dst = src / f"{j:02d}_{key.replace('#', '-')}.png"
            shutil.copyfile(png, dst)
            files.append(str(dst))
        sheet = SHEETS / f"view_{n:04d}.png"
        (SHEETS / f"view_{n:04d}.ids.tsv").write_text(
            "".join(f"{j:02d}\t{key}\n" for j, (key, _) in enumerate(part)), encoding="utf8")
        jobs.append([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), *files,
                     "--crop", CROP, "--rotate", "270", "--zoom", "2", "--cols", str(args.cols),
                     "--max", str(args.per), "--changed", "0", "--out", str(sheet)])

    def make(cmd):
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode

    with ThreadPoolExecutor(8) as pool:
        bad = sum(1 for code in pool.map(make, jobs) if code)
    print(f"{len(picked)} distinct pages of {len(seen)} payloads -> {len(jobs)} sheets in {SHEETS}")
    if bad:
        sys.exit(f"{bad} sheets failed")


def cmd_cover(args):
    """Every stable ID must have been shown by some viewer block (textcover.py over all logs)."""
    runs = sorted(p for p in OUT.iterdir() if p.is_dir() and (p / "strings.tsv").exists())
    if not runs:
        sys.exit("no viewer runs yet: qa_view.py run")
    # view.py numbers every legacy and stable key the same way in each run; keep the stable ones.
    codes = dict(line.split("\t") for line in (runs[0] / "strings.tsv").read_text(encoding="ascii").splitlines())
    wanted = [key for key, _ in stable_fields(lang="en")]
    strings = OUT.parent / "strings.tsv"
    strings.write_text("".join(f"{key}\t{codes[key]}\n" for key in wanted), encoding="ascii")
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "textcover.py"), str(OUT.parent), str(strings)]
    waive = ROOT / "docs/text_unshown.tsv"
    if waive.exists():
        cmd += ["--waive", str(waive)]
    code = subprocess.run(cmd, cwd=ROOT).returncode
    print(f"{len(wanted)} ids required, textcover exit {code}")
    sys.exit(code)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("cover")
    r = sub.add_parser("run")
    r.add_argument("--jobs", type=int, default=10)
    r.add_argument("--size", type=int, default=150)
    r.add_argument("--only", nargs="*", help="file stems (adv_00_02, arm9)")
    s = sub.add_parser("sheets")
    s.add_argument("--per", type=int, default=40)
    s.add_argument("--cols", type=int, default=4)
    args = parser.parse_args()
    {"run": cmd_run, "sheets": cmd_sheets, "cover": cmd_cover}[args.cmd](args)


if __name__ == "__main__":
    main()
