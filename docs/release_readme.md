# Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen: English patch v{VERSION}

Unofficial English fan translation (Nintendo DS, Konami, 2008). This zip holds only the patch; it contains no game
data. Do not share patched ROMs.

## Apply

You need your own dump of the Japanese game, exactly this one:

    {BASE}

(No-Intro name: "Hayate no Gotoku! - Ojousama Produce Daisakusen - Boku Iro ni Somare! - Oyashiki Hen (Japan)".)

Apply the `.xdelta` file with an xdelta3 front end (for example xdelta UI, or `xdelta3 -d -s original.nds patch.xdelta
patched.nds`). The result should be:

    {PATCHED}

## Notes

- Tested in a DeSmuME build (cold boot, touch screen). The game is held sideways (book style) and is touch-driven:
  touch the title screen to start, not Start.
- Translated: dialogue, menus, items, system messages, contest text, graphics with text, credits roll.
- Left as is: voices and songs (original Japanese audio) and the kana input keyboard on the name-entry screen.
- Known gaps: the wireless data-exchange screens were checked only up to the local screens with empty slots, and the
  versus-data detail views were not reached.
- Report problems at https://github.com/mtlgames/hayate-no-gotoku-ojousama-produce-daisakusen-boku-iro-ni-somare-oyashiki-hen-en/issues
  (a savestate helps most).

## Credits and disclosure

Translation, tools and graphics: the project at the address above, made with extensive AI assistance (Claude by
Anthropic). Original game (c) Konami Digital Entertainment; the Hayate no Gotoku! characters belong to Kenjiro Hata
and their rights holders. Not affiliated with them.
