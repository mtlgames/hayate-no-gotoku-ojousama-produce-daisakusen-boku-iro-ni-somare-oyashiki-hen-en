# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (pending). Last build: verified identity build (2026-12-15).
- **Setup recheck:** `python -X utf8 tools/check_setup.py` passed under cmd.exe on 2026-12-15. It resolves the skill path in Python and runs the build, doctor with guard, and boot smoke test.
- **Done:** Phase 0: repo wired (hooks, rom.sha1, tools/skill.py, check.py), DeSmuME QA fork qa-3 and xdelta3 in tools/, selfcheck ok (touch input `t128,96`; the title is "Touch Start", Start does nothing), boot route reaches the title menu, doctor.py passes. `build.py` already rebuilds the ROM byte-identical through `tools/ndsrom.save` (tests/test_identity.py).
- **Phase 1 done:** `python -X utf8 tools/check_recon.py` passed on 2026-12-15. See [RE index](re/README.md) for the IKA walker (30,491 fields), ARM9 candidates, NFTR read trace, cartridge map, prior work and graphics survey. Static survey and opening tour only. Verify uncertain sources, later screens and shared maps during the warp and marker tours. Review agent is Codex (D9).
- **Phase 2 done:** `python -X utf8 tools/check_debug.py` passed on 2026-12-15. 270 cold boots with DST and PNG proofs in work/states, including 192 scripts checked byte-for-byte in RAM. The six-page viewer tour passed in work/qa/check-view. See [debug notes](re/debug.md) for usage, scope and the RAM map. No edited saves. Wireless checks stop at local screens. The viewer index still uses retail offsets and includes ARM9 candidates.
- **Phase 3 done:** `python -X utf8 build.py --identity` passed on 2026-12-15. All 67,108,864 bytes of `build/identity.nds` matched the SHA-1-checked dump. The default build also matched and reached the title menu in DeSmuME (`work/qa/smoke/final.png`). Keep translation edits out of identity mode.
- **Next:** Phase 4. Extract the text, verify byte-for-byte decode/encode round trips and full text-range coverage, and connect stable field IDs to the viewer before relocating text. Keep the phase 2 proof library local.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in tools/desmume not confirmed by a human (unattended run; headless input works).
