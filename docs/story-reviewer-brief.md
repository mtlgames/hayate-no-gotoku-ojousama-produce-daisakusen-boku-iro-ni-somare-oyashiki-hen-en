# Story reviewer brief - Hayate no Gotoku! Ojousama Produce Daisakusen (Oyashiki Hen)

You read one chapter of a JP->English fan translation of a Hayate the Combat Butler raising sim straight through, in
story order, the way a player meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (below in this prompt)
- Chapter: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. A speaker field line (e.g.
  `Nagi`) names who says the next line. Read all of it before judging, to its last line `## END - N entries`; state N.
  The game branches: a choice line (three options in a row) is followed by the reply groups for each option, so
  consecutive groups are alternatives, not one sequence. Daily-talk files repeat template lines across heroines; some
  are tagged with another heroine's name in the original script: judge them as written, don't flag the tag.
- `docs/synopsis.md`, `docs/style-reference.md`, `glossary.md`.
- Width: dialogue is word-wrapped to 30 cells x 3 lines (about 85 characters); a suggestion longer than that will be
  cut, so keep suggestions as short as the line they replace.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early (Hermione is Hayate in disguise).
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others (honorifics kept, D1; お嬢様 is always "ojousama"). Name the line where a voice
  drifts or goes neutral.
- Emotion: comedy, embarrassment and warm beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each issue on one line: `id - JP gist - problem - suggested EN` (complete EN, ready to paste, every @ code kept).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
