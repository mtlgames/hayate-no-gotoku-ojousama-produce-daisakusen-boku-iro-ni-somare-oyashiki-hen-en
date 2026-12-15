"""Build and cold-boot the English marker ROM and check its box inventory."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import ndspy.rom

from check_rom import ROOT
from marker_ink import NAME, PROOF, STRESS, torture, verify
from skill import SCRIPTS

ROM = ROOT/"build/marker.nds"
QA = ROOT/"work/qa/marker"
PY = [sys.executable, "-X", "utf8"]
SCENES = {p[0]: int(p[2]) for line in (ROOT/"tools/debug/scenes.tsv").read_text().splitlines()
          if line and not line.startswith("#") for p in [line.split()]}


def boot(key):
    out = QA/key
    scene = key
    args = []
    if key == "stress":
        scene = "adv_00_02"
        code = bytearray()
        for op, text in ((0x3e, NAME), (0x3c, "@n".join(STRESS))):
            code.extend(bytes([38, op, 36, 1, 92, 4+len(text)]) + text.encode("ascii") + b"\0\0")
        code.extend(bytes([38, 6, 36, 0]))
        args += ["--var", "STRESS=string.char("+",".join(map(str, code))+")"]
    if key == "room_help":
        scene = "room"
        args += ["--var", "HELP=true"]
    if key == "date":
        scene = "save"
        args += ["--var", "SLOT=true"]
    if key == "saving":
        scene = "saved"
    if key in ("ascii", "banner"):
        scene = "save_error"
        rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
        if key == "ascii":
            sample = torture()
        else:
            sample = rom.iconBanner[0x240:0x340].decode("utf-16le").rstrip("\0")
        pos = rom.arm9.index(b"[73B]") - 0x12faa0 + 0x0214f3e0
        ref = rom.arm9.index(pos.to_bytes(4, "little"))
        args += ["--var", f"PROBE={ref+0x02000000}", "--var",
                 "SAMPLE=string.char("+",".join(str(ord(x)) for x in sample)+")"]
    if key == "choice":
        scene = "adv_00_22"
        script = ndspy.rom.NintendoDSRom.fromFile(str(ROM)).getFileByName("scra/adv_00_22.bin")
        args.extend(["--var", f"CHOICE={script.index(bytes((38, 153, 36, 0)))}"])
    if key == "boot":
        args += ["--route", "tools/routes/boot.txt"]
    else:
        times = {"choice": 1150, "stress": 1250, "saving": 240, "room_help": 520,
                 "adv_01_02": 900, "adv_00_02": 800, "sys_map_02b": 650, "sys_08_06": 800}
        args += ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
                 "--frames", str(times.get(key, SCENES[scene]))]
    proc = subprocess.run([*PY, str(Path(SCRIPTS)/"emu.py"), str(ROM), "--out", str(out),
                           "--smoke", *args], cwd=ROOT, capture_output=True, encoding="utf8")
    if proc.returncode:
        raise RuntimeError(f"{key}: {proc.stdout} {proc.stderr}")
    if key != "boot":
        assert "WARP "+scene+" " in (out/"log.txt").read_text()
    print(key, "smoke OK", flush=True)


def main():
    scenes = sys.argv[1:]
    if not scenes:
        subprocess.run([*PY, "build.py", "--marker"], check=True)
        scenes = list(PROOF)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(boot, scenes))
    if len(sys.argv) == 1:
        subprocess.run([*PY, str(Path(SCRIPTS)/"boxes.py"), "work/marker/text.tsv",
                        "docs/boxes.tsv"], check=True)
        verify(ndspy.rom.NintendoDSRom.fromFile(str(ROM)), QA, ROOT/"work/marker/text.tsv",
               ROOT/"docs/boxes.tsv")


if __name__ == "__main__":
    main()
