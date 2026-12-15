"""Run the Phase 0 build and setup checks without shell command substitution."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]


def main():
    python = [sys.executable, "-X", "utf8"]
    result = subprocess.run([*python, "build.py"], cwd=ROOT)
    if result.returncode:
        return result.returncode

    # doctor runs the smoke command through a shell, including Git sh on Windows.
    scripts = Path(SCRIPTS).resolve()
    smoke = (
        f'"{Path(sys.executable).as_posix()}" -X utf8 "{scripts.as_posix()}/emu.py" '
        "build/hayate_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke"
    )
    return subprocess.run(
        [*python, scripts / "doctor.py", ".", "--guard", "--smoke", smoke], cwd=ROOT
    ).returncode


if __name__ == "__main__":
    sys.exit(main())
