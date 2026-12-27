# Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py` -> build/hayate_en.nds (checks the dump against `rom.sha1` first)
- Identity: `python -X utf8 build.py --identity` -> build/identity.nds (no edits, compares every byte with the checked dump)
- Markers:  `python -X utf8 tools/check_marker.py` builds build/marker.nds, tours the boxes and checks Latin glyphs. See `docs/re/font.md`.
- Check:    `python -X utf8 tools/check.py` (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='adv_00_02'" --frames 900 --sheet` (use the scene name and frames in `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- States:   `python -X utf8 tools/check_debug.py` (cold `scene_states.py regen` and viewer check). Viewer: `python -X utf8 tools/debug/view.py adv_00_02:12e adv_00_22:5fc`. See `docs/re/debug.md`.
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (release qa-3, https://github.com/mtlgames/desmume/releases/download/qa-3/desmume-qa-09e6f3ec-win64.zip; gitignored; `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" desmume`). xdelta3 in `tools/xdelta3/`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The game is held sideways (book style) and is touch-driven: title needs a touch (`t128,96` in routes), not Start.
- Build with `tools/ndsrom.save(rom, orig)`, never `rom.save()` (ndspy is not byte-exact).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
