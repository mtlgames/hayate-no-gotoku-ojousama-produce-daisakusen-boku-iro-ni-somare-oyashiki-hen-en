# Playtester brief - Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen (NDS)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal. Optional `--sav` (a stage save; preferred) or `--state`
  (made on the same build) to start near the scene. When the first screens of a `--state` start look wrong (stale or
  garbled text), say so instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names. Standing non-bugs: `docs/visual-qa-brief.md` ("Standing non-bugs").
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again.

## The loop
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000
python -X utf8 $SKILL/scripts/play.py SESSION T128,96                       # tap (pixels off the 512x768 shot)
python -X utf8 $SKILL/scripts/play.py SESSION T128,96 T128,96 --gap 200 --every 60   # several pages, sheets
python -X utf8 $SKILL/scripts/play.py SESSION --back 2                      # undo 2 steps
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. `play.py --help` lists the buttons. Run from the repo root.
- The game is held sideways (book style) and is touch-driven. The shot is both screens stacked; the title needs a
  touch, not Start. Learn which taps advance a page (the speech box, the TOUCH icon) on the first scenes.
- One to four presses per call. On a new screen press once and look.
- Long dialogue: batch exactly as many taps as there are pages; extra taps run into the next menu and pick its default.
  Every page must be read in some shot; when one fell between shots, `--back 1` and replay with a smaller `--every`.
- Stuck (same screen 3 calls in a row after different inputs): try B, then `--back` and take another path.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word,
  a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.
- The kana keys on name entry stay Japanese on purpose.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Severity: blocker (freeze, can't
progress), text (Japanese, overflow, garbage, wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
