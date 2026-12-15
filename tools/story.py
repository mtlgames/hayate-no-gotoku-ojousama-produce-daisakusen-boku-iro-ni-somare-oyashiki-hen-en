"""Story pass: one read-only review per chapter by the review agent (D9: codex), verdicts through qa_gate.

    python -X utf8 tools/story.py init                 regenerate chapter files and the story manifest
    python -X utf8 tools/story.py run [CH ..] [--jobs 3] [--spec codex]   review chapters lacking a current verdict
    python -X utf8 tools/story.py fix CH ..            apply a chapter's Critical/Important suggestions (batches.py fix)
    python -X utf8 tools/story.py recheck [CH ..]      after fix + init: the review agent confirms each finding is gone
                                                       in the regenerated chapter; all gone -> verdicts/CH.recheck.tsv
                                                       "fixed" (default: chapters whose verdict is issue)

init runs `batches.py chapters` and `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob *.txt`.
run builds a prompt (docs/story-reviewer-brief.md, synopsis, style reference, glossary, the chapter), writes the report
to work/qa/story/reports/<chapter>.md and records it with `qa_gate.py verdict ... --polish docs/polish.md`.
fix turns the report's Critical/Important lines into rows checked one by one; rejected rows go to
work/review/rejected.tsv. After fixes run init again: a changed chapter loses its verdict and is reviewed again.
"""
import re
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


def findings(stem, sections=("Critical", "Important")):
    """[(id, note, suggestion)] with grouped ids (`a, #b, #c - ...`) expanded; unparsed lines raise."""
    found = parse((REPORTS / f"{stem}.md").read_text(encoding="utf-8"))
    out = []
    for sec in sections:
        for f in found[sec]:
            if not f["ids"]:
                raise SystemExit(f"{stem}.md:{f['line']}: cannot parse finding, handle it by hand: {f['raw']}")
            out += [(i, f["note"], f["suggestion"]) for i in f["ids"]]
    return out


def fix(stems):
    for stem in stems:
        good = 0
        for sec in ("Critical", "Important"):
            for i, note, sug in findings(stem, (sec,)):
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


RECHECK = """You re-check fixes in a JP->English fan translation of a Hayate the Combat Butler game. Read-only: no edits.
A story reviewer read the chapter and raised the Critical/Important findings below; the lines were then edited.
For each finding, read the current lines (with the lines around them, `>> id | speaker | JP` then the English) and
judge only whether the problem the finding names is now gone in the current English (a different good wording is
fine; the suggested EN need not be used verbatim). Do not raise new findings.

Reply with one line per finding, `id<TAB>fixed|open<TAB>reason`, then a last line `VERDICT<TAB>fixed` if every
finding is fixed, else `VERDICT<TAB>open`.
"""


def blocks(stem):
    """{id: [lines of its entry]} and the id order, from the current chapter file."""
    order, body, cur = [], {}, None
    for line in (CHAPTERS / f"{stem}.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith(">> "):
            cur = line[3:].split(" | ", 1)[0].strip()
            order.append(cur)
            body[cur] = [line]
        elif cur and not line.startswith("## "):
            body[cur].append(line)
    return order, body


def recheck(stem, spec):
    """Independent check that the last report's Critical/Important findings are fixed in the current chapter file;
    when they all are, records verdicts/<stem>.recheck.tsv as fixed (qa_gate reads the newest line per id)."""
    items = findings(stem)
    order, body = blocks(stem)
    pos = {i: n for n, i in enumerate(order)}
    parts = [RECHECK, "# Findings\n"]
    for i, note, _ in items:
        parts.append(f"- {i} - {note}")
    parts.append("\n# Current lines\n")
    shown = set()
    for i, _, _ in items:
        n = pos.get(i)
        if n is None:
            continue
        for k in order[max(0, n - 3): n + 4]:
            if k not in shown:
                shown.add(k)
                parts += body[k]
        parts.append("----")
    out = REPORTS / f"{stem}.recheck.md"
    rc, msg = run(str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(out), input="\n".join(parts))
    if rc:
        return stem, rc, msg[-300:]
    text = out.read_text(encoding="utf-8")
    m = re.search(r"VERDICT\s+(fixed|open)", text)
    still = [line for line in text.splitlines() if re.match(r"\S+#\S+\s+open\b", line)]
    if m and m[1] == "fixed" and not still:
        ids_note = ", ".join(i for i, _, _ in items[:5])
        (VERDICTS / f"{stem}.recheck.tsv").write_text(
            f"{stem}\tfixed\t{len(items)} story findings fixed and re-checked ({ids_note})\n",
            encoding="utf-8", newline="\n")
        return stem, 0, f"fixed ({len(items)} findings)"
    return stem, 0, "open: " + "; ".join(s.split("\t")[0] for s in still)[:250]


def main(argv):
    if not argv or argv[0] not in ("init", "run", "fix", "recheck"):
        print(__doc__)
        return 2
    if argv[0] == "init":
        return init()
    if argv[0] == "fix":
        return fix(argv[1:])
    if argv[0] == "recheck":
        names = argv[1:] or [p.stem for p in sorted(CHAPTERS.glob("*.txt"))
                             if (VERDICTS / f"{p.stem}.tsv").exists()
                             and "\tissue\t" in (VERDICTS / f"{p.stem}.tsv").read_text(encoding="utf-8")]
        with ThreadPoolExecutor(5) as pool:
            for stem, rc, out in pool.map(lambda s: recheck(s, "codex"), names):
                print(f"{stem}: {out}", flush=True)
        return 0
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
