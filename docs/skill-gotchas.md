# Skill gotchas

- `SKILL.md` (Phases) — Windows harness checks can run under cmd.exe, which passes `$(python tools/skill.py)` literally. Use a Python entry point that imports `SCRIPTS` from `tools/skill.py` for checks in `docs/status.json`.
