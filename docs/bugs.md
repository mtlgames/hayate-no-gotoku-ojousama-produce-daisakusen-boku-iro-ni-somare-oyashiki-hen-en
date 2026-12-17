# Playtest findings and rulings (Phase 9)

Reports: `work/playtest/*/report.md`, combined in `work/playtest/issues.md`. Every line there is either fixed
(see `docs/status.md`) or ruled below.

## Ruled, not changed

- Tutorial legends read "-1 ea". The Japanese shows "-1ひき", the same joke about counting enemies in the same
  place; kept as the original has it.
- "Be Dyed in My Colors!" (opening, credits) differs from the slogan "Be My Color!" in the title logo. The
  logo art and its slogan differ in the original too; see `glossary.md`.
- My Room and Produce icons sometimes ignore the first tap after a warp. The original ROM does the same.
- `work/playtest/starts/*.dst` states stall on both ROMs: a harness problem. Playtests use warp boots.

- Move title cards: letters follow each card's zigzag shape, as the Japanese lettering does. "Hopeless
  Sister" (vtr_084) keeps a slight gap ("Hop eless"): tighter layouts made the letters unreadable.
- Adventure pages that start with "-san" on a warp boot: the player name is empty there.

- "Warm~" (adv_04_02) reads oddly on its own, but it is a running gag from the vending-machine label that
  adv_00_02 and adv_03_02 quote; keep the three the same.
- The minigame logo reads "MayanBee" (glossary: "Mayanbee"). It is the Japanese release's own English art.
- The map button and place heading read "Academy" for Hakuo Academy: the label is short, and the info text under
  it gives the full name.

## Open, unverified

- Staff name 有泉 宙三彦 is credited as "Chusanhiko Arizumi". The reading of 宙三彦 is not confirmed by any
  source (one web search found none).
- "Next Day" did nothing once, after a training that changed the type to Moe on a warp start. Not reproduced on
  a normal boot.
