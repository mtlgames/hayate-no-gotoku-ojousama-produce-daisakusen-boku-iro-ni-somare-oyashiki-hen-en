# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| Font/LC_H.NFTR, LC_V.NFTR, LC_VR.NFTR | Player's checked cartridge image | Original game assets | No font files distributed | Existing ASCII glyphs in the game, LC_H for pixel checks | None |
| fonts/LilitaOne-Regular.ttf | https://github.com/google/fonts/tree/main/ofl/lilitaone, Version 1.002 | SIL OFL 1.1 (`fonts/LilitaOne-OFL.txt`) | Yes (pixels drawn with it; the font file itself is not shipped) | `button` / `button-s` classes in `gfx/fonts.tsv`: title menu buttons (pilot `gfx/title_menu.tsv`) | None |
| fonts/TitanOne-Regular.ttf | https://github.com/google/fonts/tree/main/ofl/titanone, Version 1.001 | SIL OFL 1.1 (`fonts/TitanOne-OFL.txt`) | Yes | `display` class: chunky headings/logos | None |
| fonts/LiberationSans-Bold.ttf, fonts/LiberationSans-Regular.ttf | https://github.com/liberationfonts/liberation-fonts release 2.1.5 | SIL OFL 1.1 (`fonts/Liberation-LICENSE.txt`) | Yes | `plain` class: unoutlined bold labels | None |
| fonts/Silkscreen-Regular.ttf, fonts/Silkscreen-Bold.ttf | https://github.com/google/fonts/tree/main/ofl/silkscreen, Version 1.001 (native 8 px: 1000 upm / 125) | SIL OFL 1.1 (`fonts/Silkscreen-OFL.txt`) | Yes | `pixel` / `pixel-b` classes: tiny pixel text, 8 px or whole multiples only | None |
