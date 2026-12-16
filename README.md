# Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen English translation

Unofficial English fan translation of **Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen**
(Nintendo DS, Konami, 2008): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, skills, system messages | Translated |
| Title screen, logos, graphics with text | Translated (redrawn in English; unreadable specks of decorative Japanese in event art are kept) |
| Name entry | Japanese kana keyboard (names can be typed in kana; the rest of the screen is English) |
| Songs, voiced lines, credits roll | Voices and songs are the original Japanese audio; the credits roll is translated |

Known issues: none known; see [Issues](../../issues). The wireless data-exchange screens were checked only up to the
local screens with empty slots (they need a second DS), and the versus-data detail views were not reached.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/hayate-no-gotoku-ojousama-produce-daisakusen-boku-iro-ni-somare-oyashiki-hen-en
cd hayate-no-gotoku-ojousama-produce-daisakusen-boku-iro-ni-somare-oyashiki-hen-en
# copy your dump to: rom/Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan).nds
#   (67,108,864 bytes, CRC32 FC0844C4, MD5 aff62c2b99ff8620511304f4b7c37e23,
#    SHA-1 3f222617354095be3c7423fc9963701ef18d7d6a; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/hayate_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Konami Digital Entertainment's and is
included only so the translation can be checked against it. Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni
Somare! Oyashiki Hen is (c) Konami Digital Entertainment; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
