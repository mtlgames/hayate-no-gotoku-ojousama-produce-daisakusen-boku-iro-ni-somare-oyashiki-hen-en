# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (pending). Last build: identity build (2026-12-15).
- **Setup recheck:** `python -X utf8 tools/check_setup.py` passed under cmd.exe on 2026-12-15. It resolves the skill path in Python and runs the build, doctor with guard, and boot smoke test.
- **Done:** Phase 0: repo wired (hooks, rom.sha1, tools/skill.py, check.py), DeSmuME QA fork qa-3 and xdelta3 in tools/, selfcheck ok (touch input `t128,96`; the title is "Touch Start", Start does nothing), boot route reaches the title menu, doctor.py passes. `build.py` already rebuilds the ROM byte-identical through `tools/ndsrom.save` (tests/test_identity.py).
- **Next:** Phase 1 recon: NitroFS layout, text containers and encoding, pointer formats, font (NFTR?), compression, graphics-text survey (title menu buttons are Japanese graphics), earlier patches, official English names.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in tools/desmume not confirmed by a human (unattended run; headless input works).
