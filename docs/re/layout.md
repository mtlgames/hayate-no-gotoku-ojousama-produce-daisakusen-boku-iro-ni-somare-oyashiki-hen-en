# Cartridge map and space

**Verified** against rom.sha1 with ndspy, raw little-endian header fields and the FAT.
All ranges are hex, start inclusive and end exclusive. The 64 MiB image has internal
title HAYATE2YASIK, code YHBJ, maker A4, revision 0 and capacity byte 09. Header
CRC16 is 7067. This is the Mansion release.

| ROM range | Contents |
|---|---|
| 000000–004000 | Header / reserved region. Keep original padding. |
| 004000–133AB8 | ARM9 at 02000000, entry 02000800. Twelve-byte footer follows. |
| 133C00–15A9D8 | ARM7 at 02380000. Both overlay tables have size zero. |
| 15AA00–165730 | NitroFS name table. |
| 165800–16ABF8 | FAT, 2,687 pairs of u32 absolute ROM start and end. |
| 16AC00–16B440 | v1 icon/banner. Six identical 256-byte UTF-16LE title slots from 16AE40. Update banner CRC after translation. |
| 16B600–3C35500 | NitroFS data, including audio, models, motion, fonts, graphics and scripts. |
| 3C35500–4000000 | 0x3CAB00 bytes of trailing FF after FAT maximum and header used-size field. |

FAT order differs from physical order. Use ndspy filenames and the original FAT, never
infer one file's length from the next ID. Font assets span 17D5000–1823BAC including
padding, Bg spans 29D7A00–371E670, bga 371E800–3947624 and Cell 394D000–39CB069.
The 197 scra files span 3A06A00–3C35500 including gaps, with 2,239,680 payload bytes.

**Compression verified for the translation sources.** The ARM9 module parameters at
+0B9C have compressedStaticEnd zero. The resident image ends at 0212BDC0, static BSS
ends at 0214F3E0. Autoload records at +12FAA0 describe ITCM (01FF8000, 1BA0 bytes)
and DTCM (027E0000, 2140 bytes plus 20 BSS). The intro script matches its in-RAM copy.
Every scra file begins IKA, every font RTFN, and tiles, maps, palettes, cells and animation
start RGCN, RCSN, RLCN, RECN and RNAN respectively. No outer LZ10/11 or nested archive
to recompress on these paths. TEX0 includes GPU texture formats such as 4×4 compressed
blocks. Treat those separately from NitroFS compression. Audio internals were not tested.

**Free-space candidate only.** Grow NitroFS files through tools/ndsrom.save and check
the rebuilt FAT and used size before relying on the FF tail. No executable gap, arena,
or RAM slack has been certified free. Preserve alignment, footer and autoload data.
Do not put code in apparent zeros or FF runs without reference checks and a trap tour.
A larger script also needs its runtime allocation checked. The cartridge tail says
nothing about the size of the script buffer.
