# Graphics brief - Hayate no Gotoku! Ojousama Produce Daisakusen (Oyashiki Hen, NDS)

You redraw Japanese text drawn as graphics (buttons, headings, banners, plates, cards, credits) in English for a fan
patch. Work only on the groups named in your dispatch, one at a time in the order given, each finished before the
next. Do all the drawing yourself; do not dispatch subagents. Read files over ~4 KB in parts (Read offset/limit):
an output-trimming plugin cuts whole reads of big files. The repo root is the working directory for every command.

## Read first
1. `work/gfx/<group>.txt` - your survey rows, globs, reference shots and the pilot to copy.
2. `docs/re/graphics.md` section "Graphics pipeline" - the recipe, TSV columns and limits (tile-full files, shared
   tiles, linear twins, `@` coordinates, keep/seal). The pilot `gfx/title_menu.tsv`, `gfx/fonts.tsv`, and
   `python -X utf8 tools/gfx.py --help`. Copy the pilot's approach; don't invent another one.
3. `glossary.md` (names and terms exactly; menu words: Graceful/Moe/Peppy/Mystic/Cool/Tsundere types, the 12
   parameters, Ojousama Contest, appeal, fans, outfit) and `docs/fonts.md` (only fonts under `fonts/`).
4. `$SKILL/references/graphics.md` §Edit and re-import and §Lettering (`python tools/skill.py` prints $SKILL).

## You may write only
- `gfx/<group>.tsv`, `gfx/out/<group>/`, scratch files under `work/gfx/<group>/`, and `tools/gfx_<group>.py` only if
  the shared generator can't do something. Don't edit `tools/gfx.py`, `build.py`, `glossary.md`, `script/` or
  another group's files; don't run `build.py` or an emulator, and don't commit. You may run `tools/gfx.py extract`,
  `render <group>` and `import --group <group>` (a dry run that writes nothing to the ROM). Describe any change you
  need in shared code in your report.

## Style
- Per label class, the pilot's fonts (gfx/fonts.tsv): `button`/`button-s` for lettered buttons, `display` for big
  headings, `plain` for small bold labels, `pixel`/`pixel-b` for tiny text at 8 px. Full words: condense (`xscale`
  down to about 0.75) or use a smaller class before abbreviating; if it still won't fit, use the shortest wording you
  accept and report it as `SHORT: id - JP - EN`.
- Match the original's colours (palette indices), outline, shadow and position; inpaint over artwork rather than
  clearing it to a flat colour. Draw every state (normal, selected, disabled, pressed) of a label alike.
- English in title case for buttons and headings unless the original is Latin all caps beside it.
- Kept Japanese only for: the series logo (D5, no official English logo), and kana keys that are characters the
  player types. Note each kept view in your report with the reason.

## Check every image, offline
- `python -X utf8 $SKILL/scripts/sheet.py EN.png --compare JP.png --zoom 3 --out work/gfx/<group>/cmp_<id>.png` and
  read it: every letter readable, nothing left of the Japanese.
- `python -X utf8 $SKILL/scripts/rectcover.py JP.png x,y,w,h.. --new EN.png` exits 0 (rects cover the Japanese, no
  pixel changed outside them).
- `python -X utf8 tools/gfx.py import --group <group>` reports no error (moved/new tiles are fine; say how many).

## Report (your final message)
Per group: views redrawn, views with no text, views kept Japanese and why, views not done and why, the import line,
new terms (`JP<TAB>EN`), SHORT lines, shared-code changes you need.
