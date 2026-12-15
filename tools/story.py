"""Story pass: one read-only review per chapter by the review agent (D9: codex), verdicts through qa_gate.

    python -X utf8 tools/story.py init                 regenerate chapter files and the story manifest
    python -X utf8 tools/story.py run [CH ..] [--jobs 3] [--spec codex]   review chapters lacking a current verdict
    python -X utf8 tools/story.py fix CH ..            apply a chapter's Critical/Important suggestions (batches.py fix)

init runs `batches.py chapters` and `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob *.txt`.
run builds a prompt (docs/story-reviewer-brief.md, synopsis, style reference, glossary, the chapter), writes the report
to work/qa/story/reports/<chapter>.md and records it with `qa_gate.py verdict ... --polish docs/polish.md`.
fix turns the report's Critical/Important lines into rows checked one by one; rejected rows go to
work/review/rejected.tsv. After fixes run init again: a changed chapter loses its verdict and is reviewed again.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
from apply_review import parse  # noqa: E402

STORY = ROOT / "work/qa/story"
CHAPTERS, REPORTS, VERDICTS = STORY / "chapters", STORY / "reports", STORY / "verdicts"
PY = [sys.executable, "-X", "utf8"]
QA = str(Path(SKILL) / "scripts/qa_gate.py")


def run(*args, **kw):
    r = subprocess.run([*PY, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", **kw)
    return r.returncode, (r.stdout + r.stderr).strip()


def init():
    rc, out = run("tools/batches.py", "chapters")
    print(out)
    if rc:
        return rc
    rc, out = run(QA, "init", str(STORY / "manifest.tsv"), str(CHAPTERS), "--glob", "*.txt")
    print(out)
    return rc


def todo():
    """Chapters whose verdict is missing or older than the chapter file."""
    out = []
    for ch in sorted(CHAPTERS.glob("*.txt")):
        v = VERDICTS / f"{ch.stem}.tsv"
        if not v.exists() or v.stat().st_mtime < ch.stat().st_mtime:
            out.append(ch.stem)
    return out


def review(stem, spec):
    parts = [(ROOT / "docs/story-reviewer-brief.md").read_text(encoding="utf-8")]
    for name in ("docs/synopsis.md", "docs/style-reference.md", "glossary.md"):
        parts.append(f"# {name}\n\n" + (ROOT / name).read_text(encoding="utf-8"))
    parts.append(f"# Chapter {stem}\n\n" + (CHAPTERS / f"{stem}.txt").read_text(encoding="utf-8"))
    report = REPORTS / f"{stem}.md"
    rc, out = run(str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(report), input="\n\n".join(parts))
    if rc:
        return stem, rc, out[-300:]
    VERDICTS.mkdir(parents=True, exist_ok=True)
    rc, out = run(QA, "verdict", str(report), str(VERDICTS / f"{stem}.tsv"), "--polish", "docs/polish.md")
    return stem, rc, out[-300:]


def fix(stems):
    for stem in stems:
        found = parse((REPORTS / f"{stem}.md").read_text(encoding="utf-8"))
        good = 0
        for sec in ("Critical", "Important"):
            for i, note, sug in found[sec]:
                one = ROOT / "work/review/story.one.tsv"
                one.write_text(f"{i}\t{sug}\n", encoding="utf-8", newline="\n")
                rc, out = run("tools/batches.py", "fix", str(one), "--dry") if sug else (1, "no suggestion")
                if rc:
                    print(f"{stem}: rejected {i}: {out.splitlines()[-1] if out else ''}")
                    with (ROOT / "work/review/rejected.tsv").open("a", encoding="utf-8", newline="\n") as f:
                        f.write(f"{i}\t{sug}\t{note}\n")
                    continue
                run("tools/batches.py", "fix", str(one))
                good += 1
        print(f"{stem}: {good} fixes applied")
    return 0


def main(argv):
    if not argv or argv[0] not in ("init", "run", "fix"):
        print(__doc__)
        return 2
    if argv[0] == "init":
        return init()
    if argv[0] == "fix":
        return fix(argv[1:])
    jobs, spec, names = 3, "codex", []
    it = iter(argv[1:])
    for a in it:
        if a == "--jobs":
            jobs = int(next(it))
        elif a == "--spec":
            spec = next(it)
        else:
            names.append(a)
    names = names or todo()
    REPORTS.mkdir(parents=True, exist_ok=True)
    bad = 0
    with ThreadPoolExecutor(jobs) as pool:
        for stem, rc, out in pool.map(lambda s: review(s, spec), names):
            print(f"{stem}: {'ok' if rc == 0 else 'FAILED'} {out.splitlines()[-1] if out else ''}", flush=True)
            bad += rc != 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
