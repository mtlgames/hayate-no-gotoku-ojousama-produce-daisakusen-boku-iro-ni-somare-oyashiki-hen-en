# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [research.md](research.md) | Prior translations, engine notes and name sources | Search scope and links |
| [layout.md](layout.md) | Header, NitroFS, compression, ARM9 layout and free-space candidate | Verified offsets, untested growth |
| [text.md](text.md) | IKA interpreter, CP932, fields, controls, pointers, ARM9 ranges, cold route, extraction | Verified record walk and intro, Phase 4 roundtrip/coverage, partial control semantics |
| [debug.md](debug.md) | Dispatcher, script loading, scene states, item and gallery flags, string viewer | Cold boots on the retail layout |
| [font.md](font.md) | NFTR, Latin widths, marker build and proof windows | Cold-boot markers and glyph comparisons |
| [graphics.md](graphics.md) | Screen and asset inventory, models, alternate maps and redraw scope | Static review and opening tour, later warps pending |

Recheck with `python -X utf8 tools/check_recon.py`. The probe uses the original image so
future translation builds do not invalidate the retail addresses.
