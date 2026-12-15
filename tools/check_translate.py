"""Phase 6 gate. Exits 0 only when all of these hold:
  1. script batches check clean (batches.py check);
  2. every Critical/Important reviewer finding is applied or has a disposition (tools/review_audit.py);
  3. the story chapters regenerated from the current script into a temp dir equal work/qa/story/chapters, and every
     chapter has a current ok/fixed verdict (qa_gate.py check);
  4. every graphics-text survey glob and named item is redrawn or carries a recorded reason (tools/survey_audit.py);
  5. both importers run without error: tile art (gfx.py import, all groups) and 3D textures (gfx_textures.py import);
  6. the extras second pass changes no pixel outside its declared regions (gfx_extras.py check)."""
import filecmp
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = ROOT / "work/qa/story/chapters"


def run(label, cmd):
    print(f"== {label}: {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT)
    if r.returncode:
        print(f"FAIL {label} (exit {r.returncode})")
    return r.returncode == 0


def chapters_current():
    """Regenerate the chapter files into a temp dir and compare them with the reviewed ones, file for file."""
    print("== story chapters regenerated from script/ match work/qa/story/chapters", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters", "--out", tmp], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            print(r.stdout + r.stderr)
            print("FAIL chapters (batches.py chapters)")
            return False
        fresh = {p.name for p in Path(tmp).glob("*.txt")}
        saved = {p.name for p in CHAPTERS.glob("*.txt")}
        bad = sorted(fresh ^ saved) + sorted(n for n in fresh & saved
                                             if not filecmp.cmp(Path(tmp) / n, CHAPTERS / n, shallow=False))
    for n in bad:
        print(f"  stale or missing chapter: {n} (run tools/story.py init, then review it)")
    print(f"{len(fresh)} chapters, {len(bad)} differ")
    if bad:
        print("FAIL chapters")
    return not bad


def main():
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True,
                           check=True).stdout.strip()
    gate = Path(skill) / "scripts/qa_gate.py"
    ok = run("script batches", ["tools/batches.py", "check"])
    ok &= run("review findings", ["tools/review_audit.py"])
    ok &= chapters_current()
    ok &= run("story pass", [gate, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    ok &= run("graphics survey coverage", ["tools/survey_audit.py"])
    ok &= run("graphics import (dry run, all groups)", ["tools/gfx.py", "import"])
    ok &= run("3D texture import (dry run)", ["tools/gfx_textures.py", "import"])
    ok &= run("extras second-pass regions", ["tools/gfx_extras.py", "check"])
    print("phase 6 check:", "ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
