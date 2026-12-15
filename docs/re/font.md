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

**Open for the spike.** Check which variants other screens use, whether the renderer
honours advances, and how much the dialogue engine moves after one glyph. Measure in
book orientation (192 wide per screen). Check the string parser's byte stride before
choosing ASCII, paired cells or a width hook. Keep saved names compatible.
