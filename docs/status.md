# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (pending). Last build: identity build (2026-12-15).
- **Setup recheck:** `python -X utf8 tools/check_setup.py` passed under cmd.exe on 2026-12-15. It resolves the skill path in Python and runs the build, doctor with guard, and boot smoke test.
- **Done:** Phase 0: repo wired (hooks, rom.sha1, tools/skill.py, check.py), DeSmuME QA fork qa-3 and xdelta3 in tools/, selfcheck ok (touch input `t128,96`; the title is "Touch Start", Start does nothing), boot route reaches the title menu, doctor.py passes. `build.py` already rebuilds the ROM byte-identical through `tools/ndsrom.save` (tests/test_identity.py).
- **Phase 1 done:** `python -X utf8 tools/check_recon.py` passed on 2026-12-15. See [RE index](re/README.md) for the IKA walker (30,491 fields), ARM9 candidates, NFTR read trace, cartridge map, prior work and graphics survey. Static survey and opening tour only. Verify uncertain sources, later screens and shared maps during the warp and marker tours. Review agent is Codex (D9).
- **Next:** Phase 2. Start with [the intro trace](re/text.md) and `tools/routes/intro.txt`. The VM loads adv_op_00 at 02279370 and reads its first call target via 0204D88C. Trace file selection, build cold-boot warps and a string viewer, populate tools/debug/scenes.tsv, then run the skill's scene_states.py regen through a Windows-safe check. No user save needed.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in tools/desmume not confirmed by a human (unattended run; headless input works).
