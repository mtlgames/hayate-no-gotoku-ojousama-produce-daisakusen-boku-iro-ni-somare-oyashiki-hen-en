# Visual-QA reviewer brief - Hayate the Combat Butler! Ojousama Produce Operation (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- The game is held sideways (book style): every frame is shown rotated upright, top screen on the left or top
  half of a tile pair as the shot gives it. A black or mostly empty screen half is the game's own layout.
- `view/view_NNNN` sheets come from the string viewer: every field of the script (dialogue, speaker names,
  choices, contest lines and executable menu strings) is drawn on its own in the ordinary speech box, one crop
  per field, labelled with its id. Speaker names, menu labels, item names and single words are therefore shown
  alone in a speech box: that is the viewer, not a bug. Raw placeholders such as `%d`, `%s`, `%2d`, `&v`, `&0`,
  `@1` or `{...}` are filled in at run time and are expected in viewer crops; judge only the glyphs, line breaks,
  overflow past the box and collisions with the TOUCH icon. A crop with `#2`-style suffixes in its label is a
  second view of the same id. Viewer sheets have no Japanese twin.
- `view/viewx_NNNN` sheets hold choices and executable (menu, item, appeal, voice, music) strings, whose real
  boxes are narrower or wider than the speech box. A string that does not fit the 30x3 speech box as stored
  (a 32-cell line, a 4-line prompt) is shown re-wrapped at word boundaries, with ` / ` where its own box
  breaks the line; a 2-line choice is shown as its two panel lines. So line breaks and ` / ` on these sheets
  are not the real layout, which is checked on their own screens (`scenes/`, `choices/`). Judge viewx sheets
  for Japanese, wrong or garbled glyphs, spelling, glossary names, and any word still split across lines.
- Viewer crops are in script order, one page per crop: a sentence that continues in the next crop is the
  script's own page break (the original breaks its pages at the same place), not a page ending mid-sentence.
- A last line holding one long word or name ("household...", "Saginomiya-san.", "Congratulations.") is the
  balanced wrap of a line just over the 30-cell width. Flag a break only when it splits a word, leaves a
  one- or two-letter orphan, or a line runs past the box or into the TOUCH icon.
- `@j` draws the selected character's given name, so `Nagi-ojousama` is correct and `NagiOjousama`
  (no hyphen) is a bug. `{3...}` text is drawn in red on purpose.
- Romanized Japanese the glossary keeps (Ojousama, Ojou-sama, Hayate-kun, OJOUSAMA in captions, attack names in
  capital romaji such as MEIREI SASERO) is intended.
- The kana input keys of the name and password keyboards stay Japanese (they type Japanese names).
- The game's own art and layout, as in the original: the RIVAL / OJYOSAMA label on the audience screen; the white
  dithered romaji strip (TSUNDERE, PEPPY...) under the type badge; stat-change arrows that cover stat labels on the
  produce/training screens; the rental hand cursor covering the first row's 1WEEK tag; choice text left-aligned in
  its panel; the minigame title "Sanzenin ★※□●" (a gag name, symbols and all).
- The large ハヤテのごとく! series logo (title screen, title menu, logo art) is kept by ruling D5; the English
  subtitle lines around it ("Ojousama Produce Operation", "Be My Color!", "Mansion") are the translation.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
