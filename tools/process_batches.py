"""Merge, review and fix finished translation batches in one go.

    python -X utf8 tools/process_batches.py b013 b014 .. [--jobs 3]

Per batch: `batches.py check` must pass (else skipped and reported), then `merge`, Codex review (tools/review.py),
tools/apply_review.py (Critical/Important -> fix rows, Minor -> docs/polish.md) and `batches.py fix` of the rows.
A fix row that fails the check is reported and left out (the batch's merged English stays). Batches already merged
(work/review/<batch>.done) are skipped. Exit 1 if any batch was skipped or failed.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def run(*args):
    r = subprocess.run([*PY, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, (r.stdout + r.stderr).strip()


def main(argv):
    jobs = "3"
    if "--jobs" in argv:
        jobs = argv[argv.index("--jobs") + 1]
        argv = [a for a in argv if a not in ("--jobs", jobs)]
    ready, bad = [], 0
    for b in argv:
        if (ROOT / f"work/review/{b}.done").exists():
            continue
        rc, out = run("tools/batches.py", "check", b)
        if rc or not (ROOT / f"work/tl/{b}.out.tsv").exists():
            print(f"{b}: not ready: {out.splitlines()[0] if out else 'no output'}")
            bad += 1
            continue
        rc, out = run("tools/batches.py", "merge", b, "--overwrite")
        print(f"{b}: {out.splitlines()[-1]}")
        ready.append(b)
    if not ready:
        return 1 if bad else 0
    rc, out = run("tools/review.py", *ready, "--jobs", jobs)
    print(out)
    for b in ready:
        if not (ROOT / f"work/review/{b}.md").exists():
            bad += 1
            continue
        _, out = run("tools/apply_review.py", b)
        print(out)
        fix = ROOT / f"work/review/{b}.fix.tsv"
        rows = [r for r in fix.read_text(encoding="utf-8").splitlines() if r]
        good = []
        for r in rows:
            single = ROOT / f"work/review/{b}.one.tsv"
            single.write_text(r + "\n", encoding="utf-8", newline="\n")
            rc, out = run("tools/batches.py", "fix", str(single), "--dry")
            if rc:
                print(f"{b}: fix rejected: {out.splitlines()[-1] if out else ''} :: {r}")
                with (ROOT / "work/review/rejected.tsv").open("a", encoding="utf-8", newline="\n") as f:
                    f.write(f"{r}\t{out.splitlines()[-1] if out else ''}\n")  # redo by hand: id, suggestion, why
            else:
                good.append(r)
        fix.write_text("".join(r + "\n" for r in good), encoding="utf-8", newline="\n")
        if good:
            rc, out = run("tools/batches.py", "fix", str(fix))
            print(f"{b}: {out.splitlines()[-1]}")
        (ROOT / f"work/review/{b}.done").write_text("", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
