# Text and script VM

**Verified** by `python -X utf8 tools/recon.py`, the cold trace below and the supported
dump. Script offsets are local to each scra/*.bin, little-endian, frequently unaligned.
Use the FAT bounds in layout.md. The corresponding tools/recon.py iterator returns the
offset of each 5C tag. Counts include repeated values and test scenes.

## IKA SEQ SYSTEM v3.1, HuneX 2007

The 32-byte ASCII signature precedes a directory at 20. Each 16-byte record is a u32
offset from file start, ASCII FILETOPADDR, and one byte repeating the record count.
The first offset is the directory end. There are four entries in 194 files, 15 in
slg_test and one each in cont_mesage and cpu_param. Duplicates are intentional.
A label is 23, one byte L, then L bytes including the trailing section number. Thus
`23 0E #BEGIN_SCRIPT 02` occupies 16 bytes. Allow zero alignment between sections.

Executable streams use `26 op 24 argc`. Most operands occupy two bytes. Variable tokens
are five bytes, e.g. `25 4C 00 25 4C`, with a matching pair on both sides of an index.
25 47 and 25 2F also occur. **Guess** L and G denote local and global, and slash is
an operator. Decode by operand type before looking for the next command. Some immediate
values also contain 26, 5C or 23. All 195 executable files walk to EOF this way.

| Opcode | Arguments | File-relative u32 label operand | Count |
|---|---:|---|---:|
| 0A | 1 | first, likely call (0B takes zero, likely return) | 5,280 |
| 0C | 1 | first, also used in contest index | 5,360 plus 87 |
| 0D | 4 | last, normally at +10 hex or +13 with variable | 7,783 |
| 14 | 3 | first | 441 |
| 16 | 2 | last | 13 |
| 98 | 3 | last | 357 |

All 19,234 executable references above land on parsed labels. Update directory offsets
and these operands when moving text. Also check for new operand forms in a changed
stream. In adv_00_02, the directory gives 60, 60, 70, 1360 and 0A at 96 points to
1399 (#FONT_RESET). In adv_op_00, 0A at 9E reads A9 04 00 00 at A2, pointing to
#FONT_RESET at 4A9. ARM9 0204D88C–0204D8B4 loads +2,+3,+1,+0, assembles a word and
reports four bytes consumed via r2. Read hook PCs are ahead of the load (pipeline).

## Fields and controls

A string operand is `5C size payload 00 00`. The unsigned byte size **includes** tag,
size and both trailing zero bytes. Consume exactly size, even at an odd address.
All 30,491 payloads round-trip via Python cp932 (Shift-JIS family). The direct mapping
in tbl/jp.tbl covers observed script and ARM9 characters, with 0A as {br}. Use length
mode on payloads alone. Keep the terminators and inline commands separate. For the
retail pattern keep size even and at most 254 until odd-length handling is proven.

| Opcode | Arguments | Role | Records |
|---|---|---|---:|
| 3E | one string | speaker, 14 distinct values | 14,805 |
| 3C | one string | speech or narration, often followed by 06 with no arguments | 15,070 |
| 9A | u16 index, string | choice, between 99 and 9B (both zero arguments) | 322 |
| separate table | string sequence | contest announcer | 294 |

In adv_00_02 at 12E, `5C 08 83 69 83 4D 00 00` is ナギ. In adv_00_22 at 5FC
the first choice is アドバイスをする. In adv_op_00 at 124 the opening 3C field
expands `@t、@n@pさん。` to the greeting, a line break and the entered name plus さん。
Read @ only at a character boundary (40 can be a Shift-JIS trail byte).

Each observed @ token consumes the following selector and **no trailing argument bytes**.
Preserve case and order. Counts across fields are @n 14,840 (newline), @p 3 (player),
@t 1 (greeting), @j 16, @l 2, @N 1 and @1 through @6 respectively 51, 44, 7, 4, 2, 1.
**Guesses** are @j announcement alignment, @l selected character, digits contest
substitutions and @N an alternate or mistyped newline. Fourteen announcements have
`{3...}`, likely a style span with one selector and a closing brace. Preserve verbatim
until those screens are probed. The VM command opcodes above are separate from these
in-band sequences.

cont_mesage (spelling as stored) has 87 eight-byte 0C records at 40–2F8 pointing
to labelled groups. After each label is a little-endian u16 count, then adjacent 5C
fields up to the next target. **Exception** STAY_DAMAGE at 18E5 declares five but stores
six. Preserve that count and the sixth field at 1A05. The last group ends at 3EE8
before eight padding bytes. cpu_param has a CPU_PARAM_TBL label and numeric data.
Do not translate its parameters or the VM labels.

## ARM9 and launcher

ARM9 file offsets below map to RAM by adding 02000000. The executable stores null-
terminated CP932, including literal 0A newlines and printf tokens like %s and %2d.
The aligned u32 pointers are absolute RAM addresses. The five title help pointers
at +101B2C are 02101BC8, 02101BE4, 02101C20, 02101C00 and 02101C48 in menu order.
The first text is ゲームを最初から followed by a newline and 始めます。 The name
confirmation at +101110 includes %s. Preserve format arguments.

| ARM9 offset window (end exclusive) | What to inspect |
|---|---|
| 0F0D04–0F113C | Ten name input key maps, including kana variants, fullwidth Latin and digits/symbols. Pointers at 100C84–100CAC. These are functional tables. |
| 0FF288–104C00 | Greetings, travel, setup, help, name prompts, title, appeal and item text. |
| 10C034–114500 | Names, pronouns, costume and accessory labels among resource paths. |
| 1198D8–122A00 | Clothing descriptions, saving, video titles, music and voice gallery labels. |
| 12AB1C–12BCD6 | Network, data, errors and unlock notices. |

These are discovery windows, **not** writable spans. The conservative pointer scan finds
1,841 targets in +0F0D04–12BDC0 containing kana or kanji. It can include non-display
data and misses computed references, unpointed arrays and symbol-only strings. Phase 4
must classify these and scan around the tables, including the gaps, before insertion.
The separate DS menu banner has six UTF-16LE copies (layout.md).

## Reproduce from the repository root

```powershell
python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/recon-cold --route tools/routes/intro.txt --frames 3174 --shots 900,1506,2016,2314,3174 --script tools/lua/recon.lua --state-out work/states/intro-cold.dst
```

Verified on the identity image, no input state or save. The display is rotated clockwise,
so rotate the capture 90° counterclockwise to read. Frame 966 reads the menu and glyph.
At 2521 the pointer reader touches 02279412–15. At 2989 the greeting is read at 0227949A
(PC 0204E2E8 among others). Frame 3174 shows Hayate greeting あさん. In a RAM dump
840 frames after name confirmation the entire 3,280-byte adv_op_00 matches at 02279370.
For phase 2, break on that load and find the script selection and entry dispatch.
Other files may use different buffers. The retail probe's absolute addresses are not
suitable for a relocated build.
