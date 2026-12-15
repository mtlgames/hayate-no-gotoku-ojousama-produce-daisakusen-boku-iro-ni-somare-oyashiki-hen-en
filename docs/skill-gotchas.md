# Skill gotchas

- `references/pipeline.md` — A shifted IKA address after an immediate 0025 can mimic a variable's repeated prefix. Validate the selector byte too. Locate exceptional table counts by label after relocation.
- `scripts/boxes.py` — Prefix the TSV header with #. An unprefixed header is counted as an extra group named group.
- `references/emulator-qa.md` — Autoload growth shifts dynamic DS addresses. Reuse the scheduler pointer for the warp and check glyph runs. A random announcer may select a different valid ID on each boot.

- `SKILL.md` (Phases) — Windows harness checks can run under cmd.exe, which passes `$(python tools/skill.py)` literally. Use a Python entry point that imports `SCRIPTS` from `tools/skill.py` for checks in `docs/status.json`.
- `references/platform-nds.md` — This ndspy texture renderer expects packed palette integers and initialized colour tables for TEXELED. Call ndspy.color.prepareLUTs() and pack ColorTuple entries before renderAsImage().
- `references/graphics.md` — Include NSCR maps without matching tile stems. Here the two halves of the ending caption share end_bg2.NCGR and are legible only with end_bg2_l/r.NSCR.
- `references/pipeline.md` — IKA labels can contain counted string sets where the declared count is short. Walk to the next pointer before declaring coverage (STAY_DAMAGE here).
- `references/emulator-qa.md` — DeSmuME qa-3 aligns Lua dword reads. Check unaligned IKA commands with four byte reads or a valid WAIT at an odd PC fails the scene gate.
- `references/platform-nds.md` — JIT exec probes at the script loader missed a confirmed load. A data watch on the filename table and frame reads of the active VM pointer were reliable here.
- `references/emulator-qa.md` — A mode ID alone can give a convincing false positive. On this cart the save error task needs the preceding logo task to initialize graphics, and the credits and final curtain share a mode but differ at child+F8.
- `references/emulator-qa.md` — A character-specific move can load its correct script with the default model. Set the performer before contest initialization and check the resulting screenshots.
- `references/emulator-qa.md` — Cold boots at the same frame can differ by an animation pose or a few frames of timing. Compare the active script, task flags and visible result instead of requiring identical PNG hashes.
- `scripts/tbl.py` / `references/pipeline.md` — `Table.encode` treated literal CP932 brace spans like `{3有能シスター}` in 14 IKA fields as unknown control tokens and raised. The repo copy now falls back to literal character encoding when a `{...}` span is not a known control; keep the spans verbatim until their screens are probed. Also extend `tbl/jp.tbl` with characters found only in ARM9/banner strings (ASCII letters/punctuation and fullwidth variants), or `decode` silently emits `[XX]` escapes.
