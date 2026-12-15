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