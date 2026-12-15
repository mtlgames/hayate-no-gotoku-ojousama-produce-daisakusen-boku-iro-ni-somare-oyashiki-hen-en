# Skill gotchas

- `SKILL.md` (Phases) — Windows harness checks can run under cmd.exe, which passes `$(python tools/skill.py)` literally. Use a Python entry point that imports `SCRIPTS` from `tools/skill.py` for checks in `docs/status.json`.
- `references/platform-nds.md` — This ndspy texture renderer expects packed palette integers and initialized colour tables for TEXELED. Call ndspy.color.prepareLUTs() and pack ColorTuple entries before renderAsImage().
- `references/graphics.md` — Include NSCR maps without matching tile stems. Here the two halves of the ending caption share end_bg2.NCGR and are legible only with end_bg2_l/r.NSCR.
- `references/pipeline.md` — IKA labels can contain counted string sets where the declared count is short. Walk to the next pointer before declaring coverage (STAY_DAMAGE here).
