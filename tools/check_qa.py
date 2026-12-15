"""Phase 8 gate: emulator QA of build/hayate_en.nds. Exit 0 only when all of these hold:

1. the build boots (emu.py --smoke on the boot route);
2. qa_gate.py check: every sheet in work/qa/manifest.tsv (scene tour, string-viewer crops, choice panels,
   stress cases) has a current ok/fixed verdict, and every sheet ran on this exact build;
3. every string-viewer block (tools/qa_view.py run) is current: it ran with this build's engine (the ROM
   minus scra/ scripts) and its ids' present payloads; and textcover.py finds every stable ID shown
   (tools/qa_view.py cover);
4. tools/check_choices.py passed every choice set on this build (work/qa/choices/results.tsv).

It re-runs nothing heavy: rebuild, re-tour (`qa_gate.py scope`), re-review, then run this again.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rom import ROOT  # noqa: E402
from skill import SCRIPTS  # noqa: E402

ROM = ROOT / "build/hayate_en.nds"
PY = [sys.executable, "-X", "utf8"]


def step(label, cmd):
    print(f"== {label}", flush=True)
    code = subprocess.run(cmd, cwd=ROOT).returncode
    if code:
        sys.exit(f"FAIL {label} (exit {code})")


def main():
    sha = hashlib.sha1(ROM.read_bytes()).hexdigest()
    print(f"build {sha}")
    step("smoke", [*PY, str(Path(SCRIPTS) / "emu.py"), str(ROM), "--out", "work/qa/smoke",
                   "--route", "tools/routes/boot.txt", "--smoke"])
    step("visual QA verdicts", [*PY, str(Path(SCRIPTS) / "qa_gate.py"), "check", "work/qa/manifest.tsv",
                                "work/qa/verdicts"])
    import qa_view
    keys = qa_view.current_keys()
    stale = [name for name, key in keys.items()
             if not (qa_view.OUT / name / "done").exists()
             or (qa_view.OUT / name / "done").read_text().strip() != key]
    if stale:
        sys.exit(f"FAIL viewer: {len(stale)} of {len(keys)} blocks not current (engine or payload changed): "
                 f"{' '.join(stale[:10])}; run tools/qa_view.py run, then sheets")
    print(f"== viewer: {len(keys)} blocks current for this build's engine and payloads")
    step("text coverage", [*PY, "tools/qa_view.py", "cover"])
    results = (ROOT / "work/qa/choices/results.tsv").read_text(encoding="utf8").splitlines()
    if results[0] != f"#build\t{sha}":
        sys.exit("FAIL choices: results.tsv is from another build; run tools/check_choices.py")
    bad = [line for line in results[1:] if not line.endswith("\tok")]
    if bad or len(results) < 2:
        sys.exit("FAIL choices:\n" + "\n".join(bad))
    print(f"== choices: {len(results) - 1} sets ok")
    print("Phase 8 QA gate passed.")


if __name__ == "__main__":
    main()
