# Cold boots and text viewing

Run from the repo root with the project's qa-3 DeSmuME and a current build.
The Lua code runs only in the emulator. Nothing in the patch enables these warps.

```powershell
python -X utf8 tools/check_debug.py
python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='strategy'" --frames 565 --smoke
python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" work/qa/warp/final.png --rotate 270 --div 1 --out work/qa/warp/upright.png
```

The check calls `scene_states.py regen tools/debug/scenes.tsv` with six jobs, then
exercises the viewer. For each scene it writes `work/states/<name>.dst` and a PNG
beside it. Look in `work/states/_run/<name>/log.txt` for the actual entry and wait.
After a failure use that run's final.png. An older proof can still exist one level up.
Use separate output directories for concurrent experiments.

For a single warp use column one of [the list](../../tools/debug/scenes.tsv)
and the frame count in column three. Timed screens can change completely after
that frame. With `--shot-every 60` and extra frames you can follow a transition.
Story entries pause for a tap. The gate stops early after the interpreter
has waited 250 frames. Standalone runs without SCENE_FLAG keep going.
Use a fresh boot after changes to code, layout, fonts or graphics.

## Coverage and proof

The retail manifest has 174 story and system scripts, 18 contest appeal scripts and
78 other stops. The seven routes each have 21 adv files. The opening, tutorial, map,
fortune and encounter scripts have separate entries. The two filenames ending in
25 and 25b are distinct. The game contains more labels and branches within scripts
than there are script files. These are entry states, not every branch of each script.

The check compares the complete loaded script with the matching NitroFS file in
each of the 192 script states. The qa-3 DST has a 32-byte header and a zlib stream.
Five IKA files have other uses. `cont_mesage` is a table, `cpu_param` contains
parameters, and `slg_start`, `slg_eff` and `slg_test` run under simulation control.
Use `training_results` for a training sequence and the viewer for individual fields.

Other stops include the name and password keyboards, title options, character profile,
save and load, three errors, room setup, wardrobe, items, shops and confirmations,
production, contest selection, strategy, audience and results, six minigames and their
rule screens, galleries, music, wireless menus, staff roll and curtain. `saved` reaches
the game's completion message. No external battery file is loaded or edited. The
wireless entries cover local interfaces up to waiting for data. They cannot prove a
two-console transfer. The gallery, roster and inventory are seeded only in working RAM.
Scene proofs do not establish layout quality, translation coverage or asset usage.
For the graphics tour, capture successive frames of each move and the rolling credits.

## Dispatcher and VM

All addresses and structure offsets here are hex. The verified path on the identity
build came from the intro route with `tools/debug/modes.lua` and a read watch on
0211B5E8 with `tools/debug/trace.lua`. The call stack reaches 0202DFDC through
02092F70 and 020935F4. The QA fork can miss execution hooks under JIT.

* 02140450 points to the main task at 02213D58, vtable 020FD368. The scheduler
  calls a task's virtual method at +08 and copies the requested mode at +14
  into +04 on change, resetting the age at +08. Dispatch starts at 02023428.
  Wait for that vtable, age zero and no child at +20. This happens at frame 10 on
  retail. Writing both mode words here enters the normal task constructor.
* The main child on this layout starts at 0224D4EC. Proof bytes in the TSV are
  game fields. For example, training has three selections at +48, the credit roll
  and curtain have +F8 values 1 and 2, and the contest menu task at 0224DFCC
  has +20 values 09 and 0B for the action and strategy screens.
* Mode 0B copies the script ID at main+28 into child+28. 02093ED8 looks it up
  in 283 pointers at 0211B5DC, builds scra/<name>.bin and loads it at child+2C.
  Some names are absent from this edition. Match case-insensitively. The VM
  at [021495C4] stores base, length and PC at +00, +10 and +54. A story proof
  checks both full IDs, base, signature and a consumed `26 06 24 00` WAIT.
  The low byte at 02213D80 alone aliases IDs above FF.
* Mode 1D starts the contest. Child+20 reaches 09 before it spawns the audience.
  From there stage 03 opens the action menu, 06 loads an appeal, 0C runs the
  win sequence and 11 goes to results. The TSV uses decimal stages. 020630D8
  sends one of +E8 and +EC to global 8. 020A23D4 extracts the high byte to
  index 0211C6F0. Move families 00–05 each take a low-byte variant, 06 is normal
  and 07–11 are character-specific. Set the performer at child+80 and live data+76
  during initialization. Changing it at stage 09 leaves Nagi's model on stage.
  Use the `move=` field in hex. The library
  exercises each family once. It does not enumerate every variant or timing.
* [0214045C] is the live game data. +76 is the selected character and +78
  the entered name. +C28 holds character unlocks and +C34 holds gallery bits
  (02043E00 and 02043F98). Reapply through initialization. Buying the first dress
  changes +75B to 03. Buying the third item changes +7A3 to 01. Renting the first
  video sets +FC to 01 and +5AC..+5AE to 00 00 01. The error task reads +190C
  and +191E. These offsets are in RAM and should not be used as file offsets.

## Viewer and probes

```powershell
python -X utf8 tools/debug/view.py --list adv_00_02
python -X utf8 tools/debug/view.py adv_00_02#0001 arm9#101bc8 cont_mesage#0001
python -X utf8 tools/debug/view.py adv_op_00 --out work/qa/intro-fields
python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/probe --script tools/debug/modes.lua --var MODE=11 --var ARG=5 --var VM=1 --frames 350
```

Stable extraction IDs from `script/` (`adv_00_02#0001`, `arm9#0ff288`; see
`tools/extract.py`) are the canonical keys and survive relocation. A bare file stem lists
stable IDs; `--list adv_00_02` prints them. A `stem#NNNN` is the source-order field number,
an `arm9#xxxxxx` is the retail ARM9 offset. For the phase-2 proof tour the legacy
retail-offset keys still work: `adv_00_02:12e` points at the 5C tag, `arm9:101bc8` at the
first byte; the viewer's legacy index has 30,491 IKA fields and 1,841 ARM9 candidates from
[recon](text.md).
The viewer waits for the first opening pause, writes a counted 3C and a WAIT at
script+300, redirects the interpreter PC and taps to advance. It checks for the
expected new PC before each shot. The resulting state is disposable.
Each run writes its own pages.tsv, strings.tsv and log with TEXT codes for
textcover and VIEW lines mapping IDs to fNNNNNN.png. Use a fresh --out for
each block. Increase --hold for long pages. The viewer uses the ordinary speech
box for all fields. Choices, speaker labels, contest variables and printf strings
still need their original screens to prove formatting and substitutions.

For more probes, modes.lua logs changes to the dispatcher and child. TAPS maps
absolute frame numbers to touch strings. DIFF and UNTIL compare child memory
at two frames. SAVE=1 compares the live game data instead. trace.lua accepts
a TRACE array of addresses and READ=1 or WRITE=1 for data watches. With neither,
use --debugger for execution hooks. DUMP selects a frame for a main RAM dump.
