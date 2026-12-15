# Graphics text survey

**Verified on retail data.** Run `python -X utf8 tools/recon_art.py` with Pillow and ndspy.
Under `work/recon`, art01–30 cover every NCGR, map01–05 show 95 additional layouts with
candidate tile banks, linear01–02 show 18 NCBR files and a second cell layout, and
tex01–13 show 823 model texture samples after grouping identical
primary pixel streams. The corresponding .txt files give page, x, y and asset. Codex reviewed
these sheets in chunks through review_agent.py. The inventory below includes the uncertain
readings. Raw cross-check with `tiles.py sweep ROM --fmt gba4,gba8 --cols 32 --out work/sweep`
produced 3,854 banks. All 242 skipped entries were FF fill at or beyond 03C38000 in both formats.
Use the reconstructed sheets for review. The raw sweep lacks tile ordering and file boundaries.

**How to read the inventory.** The first column gives case-sensitive NitroFS globs without
extensions. Include every matching file, palette state, animation step and edition. BG means
NCGR tiles with NSCR maps, OBJ means sprite tiles with NCER cells and NANR animations.
These are source types. The actual display layer, shared bank pairings and runtime use of
alternate versions are **guesses** until the marker tour or a corruption test. A question mark
flags a candidate to check at full resolution. Rows marked “inspect” include art without a
clear reading to avoid silently dropping a variant. No redrawing is implied for blank art.

State **T** is `work/states/title.dst`, **N** is `newgame.dst`, **C** is `name2.dst` and
**I** is `intro-cold.dst`. The cold route in text.md also reproduces those screens at frames
1506, 2016, 2314 and 3174. A dash means static evidence only, pending a phase 2 warp.
There is no marker ROM yet. Reconcile the list against the marker tour in phase 5 and retain
every missed row for phase 6. Screens with just English or a picture in this dump are listed
where they could be confused with a Japanese text source.

| Assets | State / source | Screen and scope |
|---|---|---|
| `Bg/Copy_logo` `Bg/KONAMI_logo` | – BG | Boot copyright line including creator, publisher, committee and TV credit. Konami wordmark already Latin. |
| `Bg/title_obj_s` `Bg/title_bg_*` | T OBJ / BG | Both logo cells including series, slogan, game subtitle and Mansion/School tags. Background portraits have no labels. D5 applies to the logo. |
| `Bg/title_obj_m` `Bg/titile_obj_m` | T OBJ | Title Menu badge, New Game, Load Game, Network, Config, Extras and confirm. Normal, highlighted and disabled copies. Include the misspelled asset and linear twin. Help below is ARM9 text. |
| `Bg/name_bg*` `Bg/name_obj_*` `Bg/name_moji*` | N C BG / OBJ | Entry heading, name field, kana and Latin tabs, both kana grids, alphabet, numeral and punctuation pages, delete, space, back, confirm and yes/no. Preserve key-to-character correspondence with ARM9. |
| `Bg/kurausu` `Bg/miserare_bg_m` | N BG | Klaus portrait annotation and the censorship placard. Check portrait variant in game. |
| `Bg/chara_*` `Bg/charasel_*` `Bg/chname*` | – BG / OBJ | Character select badge, profile, age/height/weight and units, name, all 11 names, personality tags, navigation and confirmation. chname and portrait art use Latin names or no text. |
| `Bg/config_*` | – BG / OBJ | Configuration heading, audio and read-skip settings, restore defaults prompt and button, yes/no/back. Use config_s map. |
| `Bg/save_*` | – BG / OBJ | File panel, name, date and units, days to contest, fan total, names, appeal types, page navigation, finish/advance, confirm/back and yes/no. Check all save and load slot variants. |
| `Bg/error_*` `Bg/newchara_*` | – BG / OBJ | Error speech balloon, advance and confirmation, New Character subtitle. Long errors and unlock messages are ARM9 strings. |
| `Bg/adv_bg_*` `Bg/adv_obj_*` | I BG / OBJ | Location banners (residential area, Hakuo Academy, shops, legendary tree and other strips), selection prompt on adv_s, message controls. TOUCH is Latin. Speaker and dialogue are script fields. |
| `Bg/adv_eff_*` `Bg/eff_bg_*` | – OBJ / BG | adv_eff_012 placard, eff_bg_014 repeated rumble glyphs in several sizes. Inspect other manga marks, punctuation, animal and motion effects. |
| `Bg/adv_tut*` | – BG | Seven tutorial cards 0–6. Training, appeal setup, status, academy, rental, contest and town/preparation. Include headers, captions, map keys, screenshots and tiny example buttons. |
| `Bg/bg_*` | – BG | All 64 location plates. Academy gate 027, title interstitial 030, Tachibana storefront 031, prices and posters 032. Inspect calligraphy 004, room papers 005/008/049, books 007/009/033, stalls 014, classroom 022/023, dress poster 034, vending 037/062, street 038, certificates 050 and stage badges 044/045/054/055. |
| `Bg/cg_*` `bga/cg_*` | – BG | Both halves of every event still. Handwriting 022, manga cover 032. Inspect cake backdrop 013, cases 016, book spines 027/033. Notebook 001 and SAKI 026 appear Latin. |
| `Bg/today_*` `Bg/myroom_*` | – BG / OBJ | Day logo, dates, weekdays, remaining days and contest countdown. Room and Adventure headings, Jan–Mar calendars, names, mood levels, personality icons, room destinations, previous and contest buttons. |
| `Bg/map1_*` `Bg/map2_*` | – BG / OBJ | Town and academy map titles, remaining moves, every destination/detail button, school and rental signs, confirm, back, yes/no and next day. Inspect shopfronts, park pillar, arcade posters and blackboards in photo variants. Include linear twins. |
| `Bg/SLG_*` | – BG / OBJ | Produce heading, schedule and confirmation, execute/erase/back/advance, 12 training stats in all states, name/status, all names and personality badges, direction and results labels and command level-up banner. |
| `Bg/status_*` | – BG / OBJ | Both status pages. Name, mood, current fans and unit, six appeal types, 12 stats, clothing/details, names, moods and back. |
| `Bg/setup_*` `Bg/appeal_setup_*` | – BG / OBJ | Setup menu, appeal/coordinate/item, equipped appeals and list headers, personality buttons, back, accept and yes/no. |
| `Bg/coodinate_*` `Bg/item_*` | – BG / OBJ | Outfit heading, wearing, details, wear/back and types. Item menu, quantity, effect details and use prompt. See item_bg_s1/s2. |
| `Bg/shop_*` | – BG / OBJ | Dress and item shop subtitles, details, inventory, quantity prompt/counter, clothes/head/other/items, buy, confirmation and back. Inspect shop_win fragments. |
| `Bg/rentalshop_*` | – BG / OBJ | Shop logo, details, categories, rent prompt, rent/back/yes/no, stamps, six video covers m0a–f including vertical titles, chapter 1–8 cards in m1 and rental windows. |
| `Bg/contest_exp_*` | – BG / OBJ | Intro cards 00–09 (academy, dress, magic, space, idol, Valentine, generations, park, spring, finale), opponent choice 10 and confirmation 11. Stats, contestants, round counts, modes, all contest names, versus announcement, six badges, buttons and logos. |
| `Bg/contest_place_*` | – BG / OBJ | Venue heading, venue names, advance and selected states. Inspect stage signage 01, monitors 03, ribbons 04 and mirrored/shared maps. |
| `Bg/contest_audience_*` | – BG / OBJ | Fan counts on both sides, names, controls, emphasis tags and victory/congratulations banner. Inspect curved lettering. |
| `Bg/contest_main_*` `Bg/contest_vs_*` | – BG / OBJ | Versus panels, start, current fans, units, types, player names, strategy, auto, quit/back/yes/no. Inspect small logo s13, s0 strips and portrait brushwork. |
| `Bg/contest_res_*` | – BG / OBJ | Normal and versus results titles, categories, names, round/mode, fans gained and cumulative count, advance. |
| `Bg/vtr_0*` `Bg/vtr_all` | – OBJ | 63 move titles, phonetic captions and **all progressive reveals**, plus skip states, normal, finishing and unique tags. IDs below. |
| `Bg/network_bg_*` `Bg/network_obj_*` `Bg/network_pass_*` | – BG / OBJ | Wireless menu, battle, manage/get/send data, password heading and imperative, keypad, navigation and confirmation. |
| `Bg/network_dataget_*` `Bg/network_datamanagement_*` | – BG / OBJ | Receive, nearby spots/players, receive button, management, data list, battle data, send, selection questions, all stats/units, names, actions, tactics and confirm/back. |
| `Bg/network_fight_*` | – BG / OBJ | Control selection, manual/auto, confirm, characters, fan units. Inspect portrait marks as for contest. |
| `Bg/omake_*` | – BG / OBJ | Extras, minigames, sound and completion(?) headings, voice/CG galleries, main commands, minigame names, music/voice selection, music player controls, track count, touch and headphone tips. Include all omake_bg1/2_s maps and duplicate buttons. |
| `Bg/game[0-5]_*` | – BG / OBJ | Each of six rule screens, title, illustrations, directions, cost and back buttons. UFO, race (censorship sign), polar adventure, Road Fighter, archery and food catch (dojo sign). Inspect game1/2_obj and game3 title fragments. |
| `Bg/gameresult_*` | – BG / OBJ | Results and acquired-item headings, time, overtakes, counters and return. Check loss/game-over route too. |
| `Bg/end_bg1` `Bg/end_bg2` `Bg/end_obj` | – BG / OBJ | Ending curtain, repeated split おしまい across end_bg2_l/r. Inspect ending transitions and final sprites. |
| `Bg/end_bg3*` `Bg/end_obj2` | – BG / OBJ | Staff roll, both edition titles, original work, creator and magazine, cast, roles, names, staff, companies and ending song lyric cells. Include alternate maps a–w on both screens, even fragmented columns. |

Model lettering uses TEX0 in .nsbmd, outside that tile list. Include the following in the
redraw queue and inspect each matching material in motion.

| Assets | State / source | Screen and scope |
|---|---|---|
| `1Body/b_039_*` | – 3D | Eleven name textures 00–10 on costume badges, including two-line Hermione. |
| `1Body/b_032` `1Body/b_044` `1Body/b_047` `1Body/b_075` | – 3D | Inspect geometric mark, red shirt insignia, tiny crest and subtitle under Hayate logo. |
| `Model/eff_obj_022` `Model/eff_obj_034` `Model/eff_obj_039` | – 3D | Talisman inscription, magic-circle characters and bottle label. |
| `Model/eff_obj_015` `Model/eff_obj_020` | – 3D | Inspect trading-card microprint and ring markings. |

Move IDs in decimal, with leading zeros in filenames, are 002, 004, 005, 007, 009, 010,
015–018, 021–024, 027–029, 031, 034, 035, 037–040, 043, 046, 047, 049, 051, 052 and 055–087.

**Coverage.** `gfx/survey.tsv` records each asset above that has no redrawn picture (Latin, art
only, a byte-identical twin) and each named item, with the reason; `tools/survey_audit.py`
fails on any glob or item that is neither redrawn nor recorded (part of `tools/check_translate.py`).
Phase 6 review fixes: CG 022 right half (hiragana practice sheets, lettered abc / def / mno;
the left half's sheet has only illegible specks), the charm `eff_obj_022` (御 / 悪霊退散 ->
BEGONE, stacked), the numeral ring `eff_obj_034` (old-style numerals -> 1-9, upright, clockwise
from the top) and the bottle `eff_obj_039` (酒 -> SAKE). The textures are stored as the DS draws
them; upright is the texture turned 90° counter-clockwise, like the tile art. Redraws in
`tools/gfx_cg.py` and `tools/gfx_textures.py draw`.

**Short name forms kept (D12).** Full names are used wherever they fit at 9 px or more and read
cleanly at 4x zoom (status, character select, save, my room, produce, network screens, contest
results, audience and versus). Given names stay where the full name does not fit legibly: Ayumu in
every 48 px slot (status, character select, save, my room, produce, network data, network fight,
contest results small, audience and versus; the 64×24 results slot fits Ayumu Nishizawa); Yukiji in
the two-ring 48 px network slots; Wataru, Izumi, Yukiji and Ayumu on the contest-intro plates
(Lilita with two outline rings; full names at 9-10 px blur); and the 18 px contestant callouts
`sp_43`-`sp_59` (given names for all eleven, as the retail callout style; Nagi, Saki and Isumi do
not fit at a readable size). Widening these OBJ cells is engine work for phase 7 if wanted.

## Limits and import notes

- 312 tiled 4bpp, 272 tiled 8bpp and 18 linear twins (14 8bpp, four 4bpp) in RGCN.
  CHAR starts at 0x10. At 0x1C format 3/4 selects depth, 0x24 bit 0 selects linear,
  0x28 gives byte count and 0x2C gives offset relative to 0x18. Reordering each of the 15
  linear BGs into 8×8 tiles reproduced the corresponding NCGR pixel bytes. Apply the
  same NSCR maps. For OBJ, read rows within each sprite. map1_obj_m.NCBR is 44,080
  bytes vs 41,136 for NCGR. Preserve the extra material and check the next-day button.
  Shared palettes and transparency make the survey colours approximate.
- Of 447 maps, 330 have exact tile stems. For the remaining 117 the helper attempts 95
  pairings. The 22 unpaired layouts are contest_main_bg_s11/12 and end_bg3 l–w variants
  without corresponding tile files. Treat these as unresolved reuse, and check both screens
  through the full credits. Two of 194 cell banks lack namesake tiles (config_obj_m and
  old_map1_obj_m). Do not assume either is live.
- Texture palettes are paired by index for reconnaissance. Other combinations, unreferenced
  tiles, tiny background marks and animation-only composites can still hide lettering.
  Check the credits, loss, unlocks, chapter cards, venue transitions, wireless errors and
  any continuation banner with warps. No distinct continuation or game-over tile bank
  was identified. Confirm source by poisoning a copy before editing. The banner title in
  the DS launcher is UTF-16LE, separate from these images.

## Graphics pipeline

`tools/gfx.py` (run `--help`) does all three steps. `build.py` calls `gfx.apply(rom)` in the English build
only, after the other edits. `--identity` and `--marker` builds never touch graphics. Tests are in
`tests/test_gfx.py`. The pilot is `gfx/title_menu.tsv`, rendered to `gfx/out/title_menu/`.

**Views and PNGs.** A view is one picture drawn from a tile family. A family is the NCGR plus its NCBR
twin when the twin has the same pixel count, plus any byte-identical copy (`Bg/titile_obj_m.NCGR` =
`Bg/title_obj_m.NCGR`). View ids look like `Bg/title_obj_m:c05`, where `cNN` is a cell of
`Cell/<stem>.NCER`. `m` is the asset's own NSCR, `m=Bg/other` is a borrowed map (the alias rules from
recon_art), and `t` is the bare tile sheet. The PNG name is the view id with `/` written as `__` and `:`
as `.`. PNGs are mode P, shown upright (the stored art rotated 90 degrees), with the NCLR as the palette.
A pixel value is palette*16+colour for 4bpp art (the OBJ attr2 or map-entry palette) and the colour
itself for 8bpp. Colour 0 is transparent. `extract ASSET` writes every distinct view to
`work/gfx/src/<stem>/`, plus `views.txt`. Each line there gives the upright size and the OAM origin, and
for each OBJ its upright rect `x,y,w,h`, the same rect relative to the origin (`@x,y`), its palette and its
first tile. OBJ order is drawing priority, first on top.

**render GROUP** reads `gfx/GROUP.tsv` (UTF-8, tab-separated, `#` in `id` comments a row out). It starts
from the retail view, applies the rows for each `src` in order, and writes `gfx/out/GROUP/`. Stale PNGs
there are deleted. Columns:

| Column | Meaning |
|---|---|
| `id`, `jp`, `en` | Row name, the Japanese, the English (empty `en` means clear only) |
| `src` | View id |
| `clear` | `x,y,w,h;...` upright rects. A leading `@` makes one rect relative to the cell's OAM origin, so states drawn at different canvas offsets line up |
| `paper` | What a cleared pixel becomes. A palette index (`0` is transparent), or `under:N`: the cell drawn without its first N OBJs. Use `under:N` when the text OBJs sit over a separate button OBJ |
| `keep` | Indices a clear leaves alone |
| `box` | Text box `x,y,w,h` (or `@`). The text is centred, or set by `align` `l`/`c`/`r`, with the cap height centred vertically; `dy` nudges it |
| `font` | A class from `gfx/fonts.tsv` (`button` is Lilita One 20, `display`, `plain`, `pixel`) or `File.ttf@size` from `fonts/`. Glyphs are drawn without antialiasing |
| `xscale`, `track` | Horizontal condense (4x supersample, then threshold) and extra letter spacing |
| `ink`, `top` | Fill index. `top` lists the indices for the 1st, 2nd and later pixel rows from the top of every stroke (the game's highlight) |
| `rings` | 1-px outlines, inside out (`5:1,5:e` = white, then dark orange) |
| `shadow`, `shoff` | Drop shadow index and offset `dx,dy` (default `0,2`). It is the outermost ring shape, drawn first |
| `seal`, `sealshadow` | After a clear, regrow rings (and a shadow) from the art left outside, inside the clear rects only. This closes letters the clear cut open (the badge's MENU after its katakana was removed) |

Indices are written `pal:colour`, with the colour in hex (`5:d` = 93), or as plain numbers. Each state of
a label uses its own palette's indices but the same colour numbers. Because the tiles are shared, this
keeps them in place.

**import** (dry run: `python -X utf8 tools/gfx.py import [--group G]`). Every map entry and every OBJ of
every view of an edited family is a consumer. It demands pixels: from the PNG if one exists, from the
original picture otherwise. For OBJ, each changed pixel goes to the OBJ beneath that already holds that
colour (used for revealing a button), else to the visible OBJ, else to the topmost OBJ in the PNG
pixel's palette. A transparent pixel clears every OBJ there. Compatible demands are written in place. A
consumer whose demand clashes on a shared tile gets a fresh copy at the end of the file:

- a BG map entry first reuses an identical existing tile;
- an OBJ gets a fresh run aligned to the NCER mapping.

Its NSCR entry or attr2 tile number is then repointed, with flips and palette kept. Both twins get the
same edit (the NCBR row-major per OBJ for OBJ sheets, per bitmap row for BG). Afterwards it re-decodes
every view through every file of the family. Edited views must equal their PNGs and the rest must not
change, or the build fails. Unchanged PNGs re-import byte-identically: `roundtrip ASSET` passed for all
584 tile files in the ROM.

**Limits found.**
- `Bg/title_obj_m` is 1018 of 1024 OBJ tiles (1D 32K mapping). Redrawing one state of a label without
  the other states that share its tiles needs about 56 new tiles, and the import refuses. Draw every state
  (selected c05-09, disabled c10-14 share tiles; normal c15-19 have their own). Each file's ceiling is
  `1024 << mapping` 32-byte units, and the BG tile index stops at 1024.
- New tiles make a file longer. For BG, the extra bytes could overrun whatever VRAM follows the char
  block, so check the screen in the emulator whenever the import reports `new tiles`. A family with a
  linear BG twin pads to a full row of tiles. The pilot needed no new tiles.
- The game loads the OBJ linear twins (`title_obj_m`, `map1_obj_m`, `map2_obj_m` `.NCBR`; ARM9 names
  only those three NCBRs) and the BG NCGRs, but both files are written anyway. `Bg/map1_obj_m.NCGR` (1284
  tiles) is stale against its 1376-tile NCBR, so it is left alone.
- Cells and maps whose bank has no namesake (`Cell/config_obj_m`, `old_map1_obj_m`, the 22 unpaired
  maps) are not views. If one is live, its tiles may be shared and the import can't see it: check the
  screen.
- Text OBJs cover only part of a cell. Drawing outside them is an error. Read `views.txt` and keep the box
  inside the OBJs of the text layer (`EXTRAS` has 72 px, hence `xscale 0.9`).

**Recipe for a group agent** (writes only `gfx/<group>.tsv` and `gfx/out/<group>/`):
1. `python -X utf8 tools/gfx.py extract Bg/<asset>` for each asset in the group. Read the PNGs zoomed
   (`sheet.py PNG --zoom 4`) and read `views.txt`. Find every state that shares tiles: same `t` numbers
   with another palette.
2. Pick the indices from the PNG palette for fill, highlight, outlines and shadow (dump the indices
   used by the Japanese). Choose one font class and size per label class and fit the longest label first.
3. Write one row per view and label. Use `@` boxes and rects so all states of a label line up. Use `paper`
   `0` for floating text, `under:N` over a separate button OBJ, or `keep`/`seal` for art drawn into the
   same tiles.
4. Run `python -X utf8 tools/gfx.py render <group>`, then
   `python -X utf8 tools/gfx.py import --group <group>`. It must report 0 moved, or only moves the tile
   budget allows, and no error. Compare each PNG with its original (`sheet.py --compare`). If a row needs
   it, run `rectcover.py ORIG.png RECTS --new EN.png`.
5. Report the rows, the import line and any terms the main thread should add to the glossary. The main
   thread builds, warps to the screen (`tools/debug/scenes.tsv`), and checks a 3x zoom of
   `sheet.py final.png --rotate 270 --crop 0,192,256,192` (bottom screen) or `--crop 0,0,256,192` (top).
