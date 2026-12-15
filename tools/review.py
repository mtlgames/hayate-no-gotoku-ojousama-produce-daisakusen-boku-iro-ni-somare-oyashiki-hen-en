"""Independent translation review of batches by the review agent (docs/decisions.md D9: codex).

    python -X utf8 tools/review.py b013 [b014 ..] [--spec codex] [--jobs 3]

One review per batch: builds work/review/<batch>.pairs.txt with batches.py pairs, puts docs/reviewer-brief.md,
glossary.md, docs/style-reference.md and the pairs into one prompt, runs the skill's review_agent.py and writes the
report to work/review/<batch>.md. Exit 1 if any review failed. Reviews already written are skipped unless --force.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

OUT = ROOT / "work/review"


def review(batch, spec, force):
    report = OUT / f"{batch}.md"
    if report.exists() and report.stat().st_size and not force:
        return batch, 0, "kept"
    pairs = OUT / f"{batch}.pairs.txt"
    rc = subprocess.call([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", batch, "--out", str(pairs)],
                         cwd=ROOT, stdout=subprocess.DEVNULL)
    if rc:
        return batch, rc, "pairs failed"
    parts = [(ROOT / "docs/reviewer-brief.md").read_text(encoding="utf-8"),
             "# glossary.md\n\n" + (ROOT / "glossary.md").read_text(encoding="utf-8"),
             "# docs/style-reference.md\n\n" + (ROOT / "docs/style-reference.md").read_text(encoding="utf-8"),
             f"# Pairs for batch {batch}\n\n" + pairs.read_text(encoding="utf-8")]
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec,
                          "--out", str(report)], cwd=ROOT, input="\n\n".join(parts), text=True, encoding="utf-8",
                         capture_output=True)
    return batch, run.returncode, (run.stderr or run.stdout).strip()[-300:]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("batches", nargs="+")
    p.add_argument("--spec", default="codex")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    failed = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for batch, rc, note in pool.map(lambda b: review(b, a.spec, a.force), a.batches):
            print(f"{batch}: {'ok' if rc == 0 else 'FAILED'} {note if rc else ''}", flush=True)
            failed += rc != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
