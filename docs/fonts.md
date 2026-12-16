# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| Font/LC_H.NFTR, LC_V.NFTR, LC_VR.NFTR | Player's checked cartridge image | Original game assets | No font files distributed | Latin glyphs 20-7E and their CWDH entries replaced from `fonts/latin9.txt` (D14); the rest unchanged | Glyphs and widths rewritten by `tools/vwf.py` at build time |
| fonts/latin9.txt | Drawn for the sibling project (gakkou-hen), copied 2026-12-16 | Repository licence | Yes; written into the NFTR glyph data | In-game Latin text: dialogue, menus, speaker names (9 px cell, caps 7, x-height 5, descenders 2, proportional) | None; `tools/vwf.py` writes it with CWDH left 1, advance width + 1 into Font/LC_H, LC_V, LC_VR |
| fonts/LilitaOne-Regular.ttf | https://github.com/google/fonts/tree/main/ofl/lilitaone, Version 1.002 | SIL OFL 1.1 (`fonts/LilitaOne-OFL.txt`) | Yes (pixels drawn with it; the font file itself is not shipped) | `button` / `button-s` classes in `gfx/fonts.tsv`: title menu buttons (pilot `gfx/title_menu.tsv`) | None |
| fonts/TitanOne-Regular.ttf | https://github.com/google/fonts/tree/main/ofl/titanone, Version 1.001 | SIL OFL 1.1 (`fonts/TitanOne-OFL.txt`) | Yes | `display` class: chunky headings/logos | None |
| fonts/LiberationSans-Bold.ttf, fonts/LiberationSans-Regular.ttf | https://github.com/liberationfonts/liberation-fonts release 2.1.5 | SIL OFL 1.1 (`fonts/Liberation-LICENSE.txt`) | Yes | `plain` class: unoutlined bold labels | None |
| fonts/Silkscreen-Regular.ttf, fonts/Silkscreen-Bold.ttf | https://github.com/google/fonts/tree/main/ofl/silkscreen, Version 1.001 (native 8 px: 1000 upm / 125) | SIL OFL 1.1 (`fonts/Silkscreen-OFL.txt`) | Yes | `pixel` / `pixel-b` classes: tiny pixel text, 8 px or whole multiples only | None |
