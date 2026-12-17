# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-13 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer for one-shot runs. |
| D2 | 2026-12-13 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist (e.g. the anime's English release), else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-13 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-13 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-13 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if no official English version exists. |
| D6 | 2026-12-13 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-13 | Existing saves / savestates | user supplies, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-13 | Review agent | claude, codex, opencode | `claude` (harness setting). Replaced by D9. |
| D9 | 2026-12-15 | Review agent | claude, codex, opencode | `codex` via the skill's review_agent.py, as specified by the current harness. |
| D10 | 2026-12-15 | お嬢様 as address, role and title | "ojousama" everywhere; "young lady"/"milady" in prose | "ojousama" everywhere (Ojousama Contest, Ojousama Points, Nagi-ojousama). Controller default under the pre-approved run: keeps the title terms and D1's honorific consistent. |
| D11 | 2026-12-15 | Contest type names | Graceful/Moe/Peppy/Mystic/Cool/Tsundere; Genki, Mysterious, Pretty | Graceful, Moe, Peppy, Mystic, Cool, Tsundere: fit the 8-16 cell labels, read as English. Controller default. |
| D12 | 2026-12-15 | Names in small graphics slots (phase 6 review) | full names everywhere (smaller type); given names where they don't fit; widen the OBJ cells | Full names wherever they fit at 9 px or more and read cleanly; given names kept in the 44-48 px slots and the 18 px contest callouts, listed in docs/re/graphics.md (Short name forms). Controller default under the pre-approved run (D4 asks for full forms, readability wins); cell widening left to phase 7. |
| D13 | 2026-12-15 | Decorative Japanese in event art and effects (phase 6 review) | redraw in English (D5); keep as decoration | Redrawn under D5: CG 022 practice sheets as abc/def/mno, the charm as BEGONE, the numeral ring as 1-9, the bottle as SAKE. Unreadable specks and microprint are kept and recorded in gfx/survey.tsv. Controller default. |
| D14 | 2026-12-16 | In-game Latin font and text renderer | keep the retail 5 px monospaced glyphs; use the sibling project (gakkou-hen) font and variable-width renderer | Owner: use the same font and text render method as hayate-no-gotoku-ojousama-produce-daisakusen-boku-iro-ni-somare-gakkou-hen-en. `fonts/latin9.txt` replaces glyphs 20-7E in LC_H/LC_V/LC_VR with proportional CWDH advances; `tools/vwf.py` hooks the ADV typewriter pen steps (0204FA3C/0204FAC8), the contest pair renderer (020BE1F8/020BE27C) and the speaker-name centring (0204E7FC) with code in a 0x100 region appended to the ARM9 string block. Same engine as the sibling: library addresses match, data addresses are minus 0x40, the contest renderer moved by -0x156A4. `textfit` measures pixels / 5 against the unchanged cell budgets; choice, contest and appeal windows must also fit by character count. Graphics text keeps its TTF-drawn art. |
| D15 | 2026-12-16 | Status and Produce stat labels and fan-type plates (85% Liberation Bold broke letters) | B Liberation Bold 10 px unsqueezed; F in-game latin9; G latin9 faux-bold | Owner: F. Those labels use font `latin9` in gfx/status.tsv and gfx/produce.tsv (`tools/gfx.py` reads fonts/latin9.txt; `track` -1 closes gaps between letters that do not touch, for Graceful). Fan plates stay inside their own tiles, so they sit left like the Japanese. |
| D16 | 2026-12-16 | Faint English watermark (POWER, PHYSICAL STRENGTH, ...) behind the small Produce stat cells, half erased with the Japanese | erase it fully; keep the retail art and repaint only the Japanese strokes | Keep it (controller default): it is original English art, and the partial erase left stripes. `tools/gfx_produce.py` mode `strokes`. |
| D17 | 2026-12-17 | Release version and where to publish | publish publicly (skill default); release on the private repo | Owner: release 1.0 and keep the repo private. Do not switch the repo to public without a new ruling. |
