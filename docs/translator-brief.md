# Translator brief - Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen (NDS, 2008)

You translate part of the Japanese script of this Hayate the Combat Butler game into English for a fan patch. It is a
light comedy raising sim: the player (named by the player, `@p`) produces one of seven girls (and Wataru) of the
Sanzenin mansion circle for an ojousama contest, through daily talk, training, outings and contest rounds. Tone: the
anime's - quick banter, otaku and meta jokes, tsukkomi, warm moments.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut by an
output-trimming plugin.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - premise, routes, who is who. Keep early lines consistent with what comes later.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. speaker is the JP name of who says the line (empty: narration,
menu or a line whose speaker the script sets elsewhere). form is the window: dialogue, choice, contest (the
announcer), narration, or a menu window (item, item-detail, appeal, appeal-detail, dress, voice, prompt, ...).
limit is `CELLSxLINES`: cells per line and lines in that window. One ASCII character is one cell; a full-width
symbol such as ♪ is two; `@p` and other name placeholders count as 16.

**Line breaks.** `@n` in the Japanese is only where the Japanese wrapped. Do not copy it: write each entry as one
English paragraph. The build word-wraps it at the window width, and the check measures the wrapped result (dialogue:
30 cells x 3 lines, about 85 characters). Write `@n` (IKA script) or `{br}` (ids starting `arm9#`) only where a break
must fall: a list, a deliberate beat, a two-part menu label. Never `\n`.

Lines are in story order: use neighbours for context.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...` for ・・・ and …, `--` for a
dash, `~` for a drawn-out ～ when it carries voice. ♪ may stay (2 cells). No other non-ASCII characters.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line: `python -X utf8 tools/batches.py fit "text" --id <id>` (that entry's window and every check).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes). Otaku references and parody stay recognisable.
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish (see the
  voice table): Nagi's haughty, lazy otaku ojousama; Maria's polite, gently teasing maid; Hinagiku's firm student
  council president; Sakuya's Kansai-ben comedian banter; Isumi's slow, dreamy, very formal speech; Saki's flustered,
  apologetic polite maid; Wataru's brash boy. A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate to fit (decision D4). If a line can't fit the
  window without losing meaning, condense the wording (dialogue is tight: 85 characters), keep the meaning, and if it
  still won't fit, report it as `LONG: id`.
- Honorifics kept and hyphenated after names, Western name order (D1): ナギお嬢様 -> Nagi-ojousama, ハヤテ君 ->
  Hayate-kun, 咲夜さん -> Sakuya-san, `@p`さん -> `@p`-san. お嬢様 alone, as a form of address -> "milady" when a
  servant addresses his mistress, "young lady" / "ojousama" per the glossary row; the contest is the "Ojousama
  Contest". The check flags a missing honorific after a glossary name.
- Punctuation: 「」 -> "...", 『』 -> '...' (or italics-free quotes for titles), ・・・/… -> `...`, ！？ -> `?!`,
  ー/～ stretched vowels -> stretched English ("Sooo", "Hey~") only where it carries voice.
- Placeholders and control codes: copy every `@p @t @l @j @N @1`-`@6`, `{3` ... `}` and printf `%s %d %2d` exactly,
  same count and order. Singular-safe pronouns and no a/an right before a name placeholder; no suffix glued to one
  ("@1th" -> "No. @1").
- Choices (form choice, 24x2) are the player's options: short imperative or first-person lines.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
