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
