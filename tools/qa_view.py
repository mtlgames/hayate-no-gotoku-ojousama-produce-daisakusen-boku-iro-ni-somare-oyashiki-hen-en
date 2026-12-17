"""Phase 8: show every IKA field and ARM9 string of the English build in the game's own box.

    python -X utf8 tools/qa_view.py run [--jobs N] [--only STEM..]    viewer blocks -> work/qa/cover/view/<block>/
                                                                       (emulator count adapts to CPU load, up to N)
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

sys.path.append(str(SCRIPTS))  # append, not insert: a skill script must not shadow a repo module
import pool  # noqa: E402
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


ENGINE_FILES = ("Font/", "Bg/adv_bg_", "Bg/adv_obj", "Bg/adv_m.", "Bg/adv_s.")  # the speech box and its font


def engine_key():
    """SHA-1 of everything a viewer crop depends on: ARM9/ARM7 code and overlays, the fonts and the speech
    box's own art (ENGINE_FILES). The viewer injects its own payloads into the box, so a rebuild that
    changes script text or other screens' graphics leaves every other block's crops valid; a change to the
    code, the font or the box redraws them all.
    """
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    h = hashlib.sha1(bytes(rom.arm9) + bytes(rom.arm7))
    for ov in (rom.arm9OverlayTable, rom.arm7OverlayTable):
        h.update(ov)
    for i, data in enumerate(rom.files):
        name = rom.filenames.filenameOf(i)
        if name is None or name.startswith(ENGINE_FILES):  # no name: an overlay's code
            h.update(f"{name}#{i}".encode() + b"\0" + hashlib.sha1(data).digest())
    return h.hexdigest()


def block_key(engine, items):
    payload = hashlib.sha1("".join(f"{k}\t{raw.hex()}\n" for k, raw in items).encode()).hexdigest()
    return f"{engine}:{payload}"


def current_keys(size=150):
    engine = engine_key()
    return {name: block_key(engine, items) for name, items in blocks(size)}


def frames_needed(items):
    """Emulated frames one block takes: view.py's budget with --hold 60 --rate 6."""
    return 1100 + sum(max(60, 40 + 6 * len(raw)) + 120 for _, raw in items)


def cmd_run(args):
    """One cold boot per block through the skill's pool.py: longest blocks first, a worker cap, a time limit
    that grows with the block's frames (assuming at least 60 fps) that kills a hung emulator's process tree,
    one retry of a failed block alone, and a skip for blocks whose `done` key is current."""
    sha = engine_key()
    OUT.mkdir(parents=True, exist_ok=True)
    by_name = dict(blocks(args.size, set(args.only or ())))
    print(f"{len(by_name)} blocks, {sum(len(i) for i in by_name.values())} ids, engine {sha[:12]}", flush=True)

    def run(name):
        out = OUT / name
        if out.exists():
            shutil.rmtree(out)
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/view.py"), *(k for k, _ in by_name[name]),
               "--rom", str(ROM), "--out", str(out), "--hold", "60", "--rate", "6"]
        return pool.run_cmd(cmd, OUT / f"{name}.log", 120 + frames_needed(by_name[name]) / 60)

    results = pool.run_pool(list(by_name), run, workers=args.jobs or None,
                            key=lambda n: block_key(sha, by_name[n]), marker=lambda n: OUT / n / "done",
                            cost=lambda n: frames_needed(by_name[n]))
    failed = [n for n, s in results.items() if s.startswith("FAIL")]
    for n, s in sorted(results.items()):
        print(n, s, flush=True)
    if failed:
        sys.exit(f"{len(failed)} blocks failed (logs in {OUT.relative_to(ROOT)}): {' '.join(failed)}")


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


SPEECH = {"dialogue", "speaker", "contest"}  # IKA roles whose real box is the speech box (or narrower)


def cmd_sheets(args):
    kinds = {key: kind for key, (kind, _raw) in stable_fields(lang="en")}
    seen, picked = set(), {"view": [], "viewx": []}
    for key, payload, png in shots():
        if payload not in seen:
            seen.add(payload)
            # Choices (24-cell panel, padded) and ARM9 strings (menus of other widths) wrap at the speech
            # box's 30 cells here: their sheets are judged for glyphs only (docs/visual-qa-brief.md).
            group = "view" if not key.startswith("arm9#") and kinds[key] in SPEECH else "viewx"
            picked[group].append((key, png))
    if SHEETS.exists():
        shutil.rmtree(SHEETS)
    SHEETS.mkdir(parents=True)
    tmp = ROOT / "work/qa/view_src"
    if tmp.exists():
        shutil.rmtree(tmp)
    jobs = []
    for group, items in picked.items():
        for n, i in enumerate(range(0, len(items), args.per), 1):
            part = items[i:i + args.per]
            stem = f"{group}_{n:04d}"
            src = tmp / stem
            src.mkdir(parents=True)
            files = []
            for j, (key, png) in enumerate(part):
                dst = src / f"{j:02d}_{key.replace('#', '-')}.png"
                shutil.copyfile(png, dst)
                files.append(str(dst))
            (SHEETS / f"{stem}.ids.tsv").write_text(
                "".join(f"{j:02d}\t{key}\n" for j, (key, _) in enumerate(part)), encoding="utf8")
            jobs.append([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), *files,
                         "--crop", CROP, "--rotate", "270", "--zoom", "2", "--cols", str(args.cols),
                         "--max", str(args.per), "--changed", "0", "--out", str(SHEETS / f"{stem}.png")])
    picked = picked["view"] + picked["viewx"]

    def make(cmd):
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode

    with ThreadPoolExecutor(8) as ex:
        bad = sum(1 for code in ex.map(make, jobs) if code)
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
    r.add_argument("--jobs", type=int, default=0, help="emulators at once (default: pool.py's min(10, cores/2))")
    r.add_argument("--size", type=int, default=150)
    r.add_argument("--only", nargs="*", help="file stems (adv_00_02, arm9)")
    s = sub.add_parser("sheets")
    s.add_argument("--per", type=int, default=40)
    s.add_argument("--cols", type=int, default=4)
    args = parser.parse_args()
    {"run": cmd_run, "sheets": cmd_sheets, "cover": cmd_cover}[args.cmd](args)


if __name__ == "__main__":
    main()
