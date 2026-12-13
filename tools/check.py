"""check.py: the one-command check (pre-commit hook runs it): every test in tests/, then batches.py check once
script batches exist. Exit non-zero on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd):
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main():
    rc = run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"])
    if rc:
        return rc
    if (ROOT / "work" / "tl").is_dir() or (ROOT / "script").is_dir():
        rc = run([sys.executable, "-X", "utf8", "tools/batches.py", "check"])
    return rc


if __name__ == "__main__":
    sys.exit(main())
