# Font and orientation

**Verified** by NFTR headers, title RAM and tools/lua/recon.lua. Font/LC_H.NFTR,
LC_V.NFTR and LC_VR.NFTR each occupy 0x1A3AC bytes. They have FINF encoding 2
(Shift-JIS), 9×9 one-bit cells in 11 bytes (CGLP data from +3C), rotation/flags
00, 02 and 06 respectively at +3B. CWDH at +131CC spans glyphs 0–1BC6.
Width triples differ between variants. CMAP starts at +18534, including direct
ASCII 0020–007E. The subsequent banks include indexed mappings and gaps.
Do not assume an ASCII mapping alone makes half-width English display correctly.

The title menu reads Font/LC_V.NFTR. ARM9 contains its path at +FE930, referenced
from +28750. A dump after the menu loaded matched the glyph block at 0224D770+3C.
The 8340–84BE indexed CMAP at +18BF4 maps ゲ (8351, first character of the New Game
help string) to index 01D3. The cell starts at 0224D770 + 3C + 11 decimal × 01D3
= 0224EBBD. The cold trace shows reads within that exact 11-byte range at frame 966,
alongside reads of 02101BC8. Reported PCs include 02034C44 (draw loop calling
02034898) and 020349BC. The title buttons themselves are sprites.

## English spike

Use the stock ASCII glyphs and advances. No font replacement, saved-name recoding
or width hook. A printable ASCII glyph advances 5 pixels and a full-width CP932
character takes 10. The line pitch is 11 pixels for dialogue and 10 for the
contest announcer. The evidence is the on-screen ink, including the bearings of
each glyph, compared against all nine rows of the horizontal NFTR cells.
The native Latin glyphs are narrow. Proofs are easiest to read at 2× or 3×.

Run `python -X utf8 tools/check_marker.py` from the root. It runs the separate
marker build, DeSmuME cold boots, the skill's boxes.py and tools/marker_ink.py.
Run the same command with scene names to re-shoot just those scenes on the current
marker image. The full gate regenerates every proof. For example

~~~powershell
python -X utf8 build.py --marker
python -X utf8 tools/check_marker.py adv_01_02 choice appeal_list
python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" work/qa/marker/adv_01_02/final.png --crop 0,192,64,192 --rotate 270 --zoom 3 --out work/qa/dialogue.png
~~~

The first column of [boxes.tsv](../boxes.tsv) identifies a window. Columns three
and five give the safe ASCII cells per line and maximum lines. These are tested
budgets, sometimes conservative where fields are shared. Keep each field within
all of its variants. The builder exports [hex] tags and source IDs to
work/marker/text.tsv. Suffixes #2 and up are additional views of the same string.
The marker test does not write English into script/. Preserve controls and count
expanded values when fitting real text. In particular the ASCII proof uses a menu
window because @ is interpreted in scripts and % can be interpreted in format
strings. The 95 printable glyphs and adjacent spaces pass through the menu renderer.

### Measurements

Origins below use the upright 384×256 capture with the touch screen at x=192.
See the shot on each row of boxes.tsv for the exact window. The pixel check
matches complete lines, including their final punctuation. A hand can obscure a
selected list entry, so proofs also use lower rows or the purchase confirmation.

* Speech starts at (200,218). Three rows of 30 end before the touch prompt.
  A 31st letter wrapped without regard to words, making row four clip at the
  bottom. Insert @n at word boundaries. Speaker at (212,202) holds 18.
  sys_map_02b starts without a name. Choices start at (228,51) and break at
  24, two rows of 24 with no stored separator. Pad to the break when needed.
* Contest commentary starts at (61,190), 22 × 3 beside the portrait. The
  audience line is random. Verify the ID against cont_mesage and check its
  actual rows. The action and strategy label starts at (200,160), 16 cells.
* The title hint at (197,210), setup at (195,212), training at (200,213)
  and white room caption at (236,237) use different limits. Training assembles
  three separate single-line strings at fixed y positions (ARM9 0208A04C–0208A0A8),
  so each fragment is capped at 22 × 1. The map description starts at (12,176).
* Confirmation text at (224,72) fits 30. The five-line save notice, error
  and wireless messages start at (212,76). Set the first slot's RAM status at
  save+908 to 2 while opening Save to show the date. It starts at (282,55).
  A 24-letter test ran off screen. Use 15, e.g. MM/DD HH:MM after formatting.
* Shop labels start at (202,84). The divider and the buy dialog limit names
  to 20. Detail rows start at (202,196). Test the same names after purchase
  in inventory, wardrobe and status. The wardrobe mask has its own width.
* Appeal names break at 20 on the right, starting at (204,75), in ARM9 0208DD2C.
  The same string is one line of up to 30 at (11,184) on the left. The retail
  loop at 0208DD64–0208DE64 inserts `\n` blindly at byte 20 (which the marker
  stress test exercises); the English build replaces that loop in place with
  balanced two-line word wrapping (`tools/insert_text.py`, matching
  `textfit.appeal_list_lines`) while keeping the stored string single-line for
  the left title bar and contest `&v`/`&w`.
  In rental, reserve 8 of 22 cells on line two for the appended chapter. The
  chapter starts at (272,117) on row two of the list and (280,117) on confirm.
* Voice, BGM and CG rows start at x=202 with room for 32, but the hand cursor sits over cells 30-32
  of the selected row (phase 8 QA), so the script lint (`tools/batches.py` BOXES) caps them at 29;
  [boxes.tsv](../boxes.tsv) keeps the physical 32. The separate current
  BGM field starts at (202,66). Network help starts at (197,212).

**Scope.** The launcher banner is external to the game. The test reads the
UTF-16LE title back from the built image and displays it in the game's message
window. Its 28 × 3 budget is a compatibility target. DeSmuME direct boot does
not exercise DS firmware typography. Representative windows prove the font and
layout, not every branch or substitution. Tile art, including Japanese buttons,
remains a separate graphics task.
