"""Phase 6 gate: the script batches check clean, every story chapter has a current ok/fixed verdict, and every
graphics group (gfx/*.tsv plus the second-pass scripts) imports into the retail files without an error."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label, cmd):
    print(f"== {label}: {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT)
    if r.returncode:
        print(f"FAIL {label} (exit {r.returncode})")
    return r.returncode == 0


def main():
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True,
                           check=True).stdout.strip()
    gate = Path(skill) / "scripts/qa_gate.py"
    ok = run("script batches", ["tools/batches.py", "check"])
    ok &= run("story pass", [gate, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    ok &= run("graphics import (dry run, all groups)", ["tools/gfx.py", "import"])
    print("phase 6 check:", "ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
