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
Phase 8 viewer shots settled two: @j draws the selected character's given name ("Nagi"; English
`@j-ojousama`) and @l a per-character phrase ("At last,"). `{3...}` draws its text in red.
**Guesses** are digits contest
substitutions and @N an alternate or mistyped newline. Fourteen announcements have
`{3...}`, likely a style span with one selector and a closing brace. It is four literal
CP932 characters (`7B 33 ... 7D`), not a table control; keep it verbatim until those
screens are probed. The VM command opcodes above are separate from these in-band
sequences.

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

## Phase 4 extraction (verified 2026-12-15)

`python -X utf8 tools/check_extract.py` extracts the retail text into `script/` JSON and
verifies every round trip and coverage gate. `python -X utf8 tools/extract.py dump
[--force]` rewrites the files (without `--force` existing files are kept; with `--force`
existing `en`/`status` are preserved by id). Target format, all with `indent=1` and
`ensure_ascii=False`:

- `script/ika/<stem>.json`: 176 files with text, each entry `{id, role, off, bytes, jp,
  en}`. `id` is `<stem>#NNNN` in source order (stable when offsets move later); `role` is
  `dialogue`/`speaker`/`choice`/`contest`; `off` is the retail 5C tag offset in the scra
  file; `bytes` is the payload byte length. `jp` comes from `tbl/jp.tbl` length decoding
  (`{br}` for newline, `@` tokens unchanged).
- `script/arm9.json`: 1,854 entries `{id: "arm9#xxxxxx", role: "arm9", off, bytes, jp,
  en}`, where the id hex is the retail ARM9 file offset of the string's first byte.
- `script/banner.json`: one `banner#title` entry with `slots: [0..5]` and `jp` using the
  same `{br}` convention. All six 256-byte UTF-16LE banner slots at 0x16AE40 are identical
  and round-trip from `jp` via CP932 -> UTF-16LE with NUL padding.

Counts, all verified against the dump: IKA 30,491 fields in 176 files (`speaker` 14,805,
`dialogue` 15,070, `choice` 322, `contest` 294). The other 21 `scra/*.bin` files have no
field: 18 `cont_appeal*`, `slg_eff`, `slg_start`, `cpu_param`. Every field payload is
`encode(decode(bytes)) == bytes` through `tbl/jp.tbl` with no `[XX]` escapes. Coverage
walks every scra file with the IKA record iterator, marks every 5C field range, and scans
the remaining bytes for runs of two or more fullwidth Japanese characters: none. The only
double-byte-looking pairs outside fields are operand bytes `E0 FC` at
`cont_appeal_ch00:0xfb8` and `cont_appeal_ch09:0xbb3` (they decode as 珱, followed by an
operand byte, not text).

ARM9 coverage starts from every aligned u32 word pointing into ARM9, so accidental words
in code include false targets. In the five discovery windows there are 4,454 pointer
targets; 4,188 are valid NUL-terminated CP932 strings (266 target tables/code bytes that
do not decode as text). Of the 4,188 strings: 1,854 are display text (1,847 strings with
at least one double-byte CP932 character, 5 printf-style format templates `%s`/`%s%s`/
`%d%s`, and 2 already-English menu titles `ScrambleDays!?` and `BOY...READY LADY!!!`) and
2,334 are marked data: 10 name-entry key maps at 0F0D04-0F113C (functional tables), 5
pointer targets inside a longer string (false/suffix hits: 103001, 1100C7, 11BEB8,
1200B8, 1200D4), and 2,319 ASCII resource paths, asset/MID/VTR/adv IDs, single-byte false
hits (`(` `v` `d` `P` `6` `ﾛ` etc.), `IKA SEQ`, `CHILD`, `scra/slg_*.bin`. Japanese
display text is classified by its double-byte CP932 characters; all other ASCII strings in
the windows are paths/IDs, not display text. A scan of every window offset for
NUL-terminated CP932 strings with two or more consecutive fullwidth Japanese characters
outside the pointer-targeted strings finds nothing unexplained. ARM9 outside the five
windows has only 4 noise runs (binary), and ARM7 only 1; non-scra NitroFS files are
tile/model/audio data (graphics-text survey covers tile/3D lettering separately).

`tbl/jp.tbl` gained the 15 characters observed only in these strings (`! . ? B R e o r y`
and fullwidth `Ｒ Ｗ Ｘ ｂ ｉ ｎ`); every extracted `jp` has no `[XX]` escapes. The repo
copy of `tbl.py` also treats an unknown `{...}` span such as `{3...}` as literal text on
encode instead of raising as an unknown control.

The viewer now accepts stable extraction IDs (`adv_00_02#0001`, `arm9#101bc8`) as its
canonical keys and still accepts the phase-2 retail-offset keys (`adv_00_02:12e`,
`arm9:101bc8`) for the proof tour.

## Marker insertion

The QA image keeps the retail filenames and script order. `tools/marker_build.py`
replaces counted fields, including their length bytes, records cumulative byte
deltas and relocates each parsed label operand and FILETOPADDR. The walker checks
the resulting targets and reads back every field. For the contest table identify
the short count by its complete STAY_DAMAGE label. The address changes after
translation. Variable prefixes observed are 25 followed by L, G, /, P or D.
A relocated pointer after the literal 0025 can otherwise look like a variable.

The ARM9 module parameters at +B9C now point past the appended data to a new
three-record autoload table. Preserve the two TCM copies and append the UI block
for 0214F3E0. The main arena starts after it (literal +9D20, read at 02009CC0).
Keep the static BSS end unchanged. The marker arena starts at 021614A0. The
loaded adv_01_02 base was 0228B150. Retail addresses in debug/scenes.tsv are
build-specific. The marker tour uses the scheduler pointer and rendered text.
The FAT maximum is 03CC9050 on this image. The 113,632-byte sys_08_06 loads
and displays its first speaker and line. This does not certify arbitrary growth.

ARM9 window assignments use retail order and referencing tables. Item records
begin with name and detail pointers at F1A44/F1A48 (stride 10 hex), appeals
at F2434/F2438 (stride 1C hex). Treat the following ten extracted IDs as
functional data in phase 6, preserving the retail bytes. Keep the original
inventory for reproducible extraction.

* 1010E4 is the keyboard's full-width space appended at 0207C450.
* 10C034, 10C044, 10C054 and 10C068 are the four Sebastian input matches
  at table 0210BFF8. The name check compares pairs of bytes at 02091B30.
* 10C090, 11C12C, 11C134, 11D024 and 11D028 contain only printf substitutions.
  Their callers supply the display values. Do not add marker text to a format
  helper. Other strings containing conversions need their arguments restored
  when inserting English.

The six banner slots are rebuilt with a new banner CRC. The separate
work/marker/text.tsv uses 000–73D for ARM9 inventory indices, FFF for the
banner and 1000 onward for IKA. IDs are hexadecimal. See [font.md](font.md)
for limits, proofs and scope.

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

## English layout (phase 6)

English is stored in script/ as paragraphs. `tools/textfit.py` word-wraps each entry at
its window's cells per line (docs/boxes.tsv) and the English build must insert the
breaks the same way: `@n` in IKA fields, `{br}` (0A) in ARM9 text. Choices have no
stored separator, so the build pads the first line to 24 cells instead. Hard breaks the
translator wrote stay. `batches.py` measures the wrapped result with the same function;
one cell is a 5 px ASCII glyph, a full-width glyph is two, and placeholders count at
their widest (`textfit.EXPAND`). Window groups for ARM9 strings come from
`tbl/arm9_boxes.tsv` (`tools/arm9_boxes.py`, from `marker_build.arm_group`); its ten
"keep" rows stay retail bytes. Speaker fields come from `tools/speakers.py`.
