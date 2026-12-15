# Synopsis - Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen

Written for translators and story-pass reviewers, from a read of script/ plus series knowledge (Hayate the
Combat Butler). `tools/batches.py chapters` turns every `## ` heading below into a chapter, using the `scripts:` line
under it. Globs are relative to script/ and expand in sorted order, which is story order here (25 sorts before 25b).
Only chapters use `## `. Background sections use `###` so they don't become empty chapters.

### Premise

- **The player** is a nameless young **male** butler. The name is entered at the start and appears as `@p`; Hayate
  adds -san to it. Wataru jokes about "two guys at an amusement park". Each heroine addresses him in her own way:
  Nagi おまえ/お前, Maria/Hinagiku/Isumi/Saki あなた, Sakuya 自分 (Kansai "you"), Wataru オマエ, Ayumu/Izumi 君,
  Yukiji アンタ.
- **The guide.** Hayate Ayasaki introduces himself as the "former protagonist" of the manga. He is still a butler in
  the Sanzenin house and still 150 million yen in debt. He hands the lead role to the player (adv_op_00) and asks whose
  butler they want to be. He also hosts the tutorials and the Hayate Help Call tips.
- **The Ojousama Contest** (お嬢様コンテスト, Sakuya calls it おじょコン) is one of Hakuo Academy's many traditional
  events. The winner of the Final may make one wish to the **Legendary Tree** (伝説の樹), which grants any wish.
  Butlers enter their mistress, and it is a butler's status symbol to make his ojousama win.
- **"Producing"** means raising your chosen ojousama like an idol. Twelve training commands raise twelve parameters
  (Strength, Stamina, Smarts, Diligence, Expression, Imagination, Cuteness, Sweetness, Kindness, Freshness, Pride,
  Etiquette). These are grouped into physical, intellect and sensibility families. Each command has pink (safe), blue
  (risky, big gains) and green (middle) variants. The parameter balance sets her **type**: Graceful 可憐, Moe 萌え,
  Peppy 元気, Mystic 不思議, Cool クール or Tsundere ツンデレ (names proposed in work/tl/terms_proposal.md). You also
  set her outfit, items and **Special Video Appeals**, which are moves rented on tape from Wataru's video shop.
- **Contests** are one-on-one battles on Sundays. You nominate the rival. Fans of the six types flood into the hall,
  and the two ojousama fire appeals at the fan groups. Whoever holds more fans wins. A commentator, the
  **Voice of Heaven** (天の声, the series narrator), calls the action. A win brings fans and **Pathos** (パトス, the
  currency).
- **Calendar.** The run lasts about **three months**, roughly January to March: it is cold at the start, Valentine's
  Day falls mid-run and Hinagiku's 3 March birthday is near the end. A typical week:
  - Weekdays: produce, and talk to the ojousama.
  - **Saturday**: go out with her (town, shopping street, Loser Dog Park, arcade, the Tachibana video shop, minigames),
    or scout the rivals at Hakuo. Three actions are allowed per day.
  - **Sunday**: the contest. Contests are numbered (第%d回, voice files run 1-9), with special venues: alien Maya's
    spaceship, the church on 13 February, and the **Final** in the Hakuo Grand Auditorium.
- **New Game Plus.** On a second or later playthrough (arm9 `%d周目`), outfits, Pathos and fans carry over
  (adv_op_01). **Saki** is unlocked as a selectable ojousama later (arm9 prompt "Saki has been added").
- **Banner and extras.** The banner reads ハヤテのごとく！2 / おやしきへん. The extras mode has CGs, music, voices,
  the minigames and data exchange over wireless and passwords.

### Cast (sex, role, relationships)

| Name | Sex | Role here | Relationships (text + series) |
|---|---|---|---|
| Player (`@p`) | M | new butler of the chosen heroine | becomes her partner; every route ends with her asking him to stay |
| Hayate Ayasaki | M | guide, tutorials, tips; also a rival contestant in drag as **Hermione** | Nagi's butler; in debt; Ayumu and (in the series) Hinagiku are in love with him |
| Hermione (ハーマイオニー, arm9 綾崎ハーマイオニー "Hermione Ayasaki") | M (Hayate cross-dressed) | rival contestant, speaker 332 lines | Nagi calls him "Hayate". He fears he'll be stuck in a dress forever if he doesn't win (adv_00_15), and protests "I'm a boy!" |
| Nagi Sanzenin | F, 13 | heroine 0 | heiress of the Sanzenin house; otaku and aspiring mangaka (draws *Magical★Destroy*); skipped grades into high school; hates sport, afraid of ghosts; Maria raised her; Sakuya's cousin and "little sister"; Isumi's best friend; Wataru's ex-fiancée; calls Ayumu "Hamster" and Sakuya "Saku"; owns the tiger Tama and the kitten Shiranui |
| Maria | F, 17 | heroine 1 | Sanzenin head maid, Nagi's surrogate mother/sister; calls Nagi "Nagi" without honorific; insists she's a maid, not an ojousama |
| Hinagiku Katsura | F, 16 | heroine 2 | Hakuo student council president, kendo, top student, gets mountains of chocolate from girls; afraid of heights; Yukiji's younger sister; Izumi calls her "Hina-chan" |
| Sakuya Aizawa | F, 13 | heroine 3 | Kansai comedy fanatic heiress; acts as Nagi's "big sister"; wants the player as her comedy partner (相方) and straight man |
| Isumi Saginomiya | F, 13 | heroine 4 | exorcist shrine-maiden heiress in kimono; no sense of direction ("her butler brings her by car navigation"); enters to exorcise the cursed prize; Wataru has a crush on her |
| Saki Kijima | F | heroine 5 (unlockable) | Wataru's clumsy maid with glasses; calls him 若 "young master"; has a muttered dark side |
| Wataru Tachibana | M, 13 | heroine 6, "ojousama?" | heir of the fallen Tachibana Group; runs Video Tachibana (Rental Shop Tachibana); anime and tape collector; short and sensitive about it; enters to wish for the Group's revival; the game writes お嬢様？ for him |
| Ayumu Nishizawa | F, 16 | rival only | ordinary girl from Shiomi High ("commoner"); Nagi's "Hamster"; in love with Hayate |
| Izumi Segawa | F, 16 | rival only | Hakuo student council airhead, Hinagiku's friend; `～♪`, にゃはは |
| Yukiji Katsura | F, 28 | rival only | Hakuo teacher, Hinagiku's sister; broke, drunk, money-mad; hijacked Maya's spaceship while drunk (adv_00_09) |
| Klaus | M | mentioned | Sanzenin head butler; hired the player in Nagi's route |
| Maya | F | mentioned | alien whose spaceship is a venue |
| Legendary Tree (伝説の樹) | it (gruff, archaic male-coded voice: そなた, さらばだ) | speaker 48 lines | the wish-granting tree awarded to the Final's winner. Small enough that Nagi calls it a bonsai; snarky, fourth-wall aware. A parody of Konami's *Tokimeki Memorial* tree, which Nagi points out (adv_00_26) |
| Voice of Heaven (天の声) | unvoiced in text | contest commentator (cont_mesage) | the series narrator |
| ？？？ | - | 12 lines | a known character before the reveal, named on the next line (e.g. Hinagiku in adv_00_10). Translate as "???" |

### Route file layout (same for every heroine X = 0..6)

| File | Content |
|---|---|
| adv_0X_02 | First meeting at a vending machine (the あったか～い "Warm~" gag) and recruitment for the contest |
| adv_0X_09 | Spaceship venue event (Maya's ship; Yukiji drove it) |
| adv_0X_10 | Church venue on 13 February, Valentine's Eve |
| adv_0X_11 | Morning of the Final |
| adv_0X_13/14/15 | Pre-contest greetings with each of the 10 rivals at the spaceship, church and Final venues |
| adv_0X_17/18/19 | Post-contest win and loss exchanges with each rival, in three sets |
| adv_0X_22/23/24 | Three bonding events with 3-way choices; 22 and 23 end with "Ojousama mastered {3<signature appeal>}!" |
| adv_0X_25 | Final won: the wish at the Legendary Tree |
| adv_0X_25b | Final lost: consolation ending |
| adv_0X_26 | Epilogue confession, "three months already": she asks the player to stay |
| adv_0X_28-32 | "Chat with Ojousama" small talk, about ten topics per file. Warmth rises from 28 (brush-off) to 32 (fond); probably affection tiers |
| sys_07_0X | Saturday scouting at Hakuo. She meets each of the 10 rivals, each in three moods (off, normal, on form) |
| sys_08_0X | Choice-driven conversations (what is an ojousama, what she wants, the wish, a reward) and Saturday dates (park, NagiNagi Land, school tour, video shop), with reactions by affection |

## Opening and tutorials
scripts: ika/adv_op_*.json ika/sys_tut_*.json ika/sys_map_*.json ika/sys_sp_00.json

- **adv_op_00.** Hayate greets the player by name (`@t、@n@pさん。`, where @t is the time-of-day greeting). He
  explains he's the former hero and jokes that the player has no 150-million-yen debt. Then he asks whose butler
  the player wants to be.
- **adv_op_01.** After the pick, Hayate gives a pep talk: enter the Ojousama Contest, because a winning mistress is a
  butler's status. One branch has him groan "I'd really hoped you wouldn't..." (likely the reaction to picking Wataru;
  unverified). A New Game Plus branch says outfits, Pathos and fans carry over.
- **Narration.** The contest is a Hakuo tradition, the winner wishes on the Legendary Tree, and a butler gives his
  all to guide his mistress.
- **Tutorials (sys_tut_00-06), all Hayate.**
  - 00: the 12 commands, the pink/blue/green risk icons and type changes.
  - 01: equipping up to 5 rented videos in slots.
  - 02: the status screen.
  - 03: Saturday scouting at Hakuo.
  - 04: the rental shop and the six video types.
  - 05: nominating your contest rival.
  - 06: Saturday outings, three actions a day.
- **sys_map_01a.** Hayate after the first rental.
- **sys_map_02b.** The shopping street. Sakuya keeps the item shop in Kansai shopkeeper patter (もうかりまっか？),
  Saki greets you at the dress shop and Ayumu says the shop farewells.
- **sys_sp_00.** A two-line release-day bonus: Hinagiku thanks the player for buying on launch day and for the White
  Day outfit.

## Nagi route events
scripts: ika/adv_00_*.json ika/sys_07_00.json

- **02. Meeting.** Nagi can't work a vending machine (she only has a card). The player buys her a "Warm~" drink and
  asks for nothing in return. A week later he turns out to be her new butler, and Klaus will fire him unless she
  enters the contest. She refuses until he goads her: Sakuya, Isumi, the Hamster, Wataru ("he's not even a girl!")
  and Katsura-sensei are all entering. She agrees "just once" as her thanks for the drink.
- **09-15. Contests.**
  - Space: Nagi plays it cool because the alien owner told her a "violent drunk" hijacked the ship. That's Yukiji.
  - Church: Nagi plans to give chocolate, panics that giving it in a church means marriage, and Hinagiku scares her
    with Isumi's tale of a monster under the church.
  - Final: Nagi tells Yukiji she learned about friends and trust in her butler.
  - Rival banter throughout: Hermione/Hayate begs "I'm a boy", and Nagi teases that she'd marry him.
- **22-24. Bonding.**
  - 22: Nagi's manga is stuck. The player advises, praises or criticises, and becomes her "Reader No. 1". She learns
    Money Flash!!
  - 23: Valentine's. She bakes cookies with chili, honey and seaweed, then is fed one "say aah". She learns Go,
    Tama!!
  - 24: She asks whether he prefers her heroine Britney or the rival Sexy Dynamites, and the subtext is "do you like
    grown-up women?"
- **25. Won.** Nagi mocks the "bonsai" Legendary Tree, then wishes to be made a grown-up woman. The tree answers
  "Impossible! It will come in time." She admits she wanted it because she thinks the player likes mature women.
- **25b. Lost.** "It's your fault," then a gruff thank-you, and she treats him to persimmons from the garden.
- **26. Epilogue.** "Three months..." She notes the tree isn't the confession tree "at that high school", then asks:
  "Will you go on being my butler?"
- **28-32. Small talk.** Manga, Tama vs. Shiranui, ghosts, sport, her signature moves (Roar, My G-Pen!!), growing
  up. At the top tier she asks him to stay by her when she's scared.
- **sys_07_00. Scouting.** Nagi "isn't scouting". Highlights: Sakuya reading her notes ("no contest"), the Dragon
  Ball "power level 5, trash" jab at Wataru, the Hamster jabs at Ayumu, and Yukiji selling info for Yukichi notes.

## Nagi daily and produce talk
scripts: ika/sys_08_00.json

- Nagi's choice conversations: what an ojousama is (someone to protect / a god / no idea), whether the contest was
  fun, and what to wish for (money / "love, surely?" / immortality).
- Dates: NagiNagi Land, her own amusement park, where she skips rides because of the height limit. A Hakuo tour.
  Returning a DVD to Wataru's shop ("a treasure trove").
- Tone: haughty brush-offs at low affection, flustered and fond at high affection.

## Maria route events
scripts: ika/adv_01_*.json ika/sys_07_01.json

- **02. Meeting.** Maria is searching for Nagi. The player mistook Maria for the Sanzenin heiress and has entered
  her, and the entry can't be cancelled. "I'm a maid, not an ojousama!" He promises to do all her housework, and
  Nagi and Klaus approved it for fun. She gives in: "Let's try it."
- **09-11.** Space with a panicking Saki. The church (Maria thinks Valentine's Eve is a cruel date for a contest).
  At the Final, Sakuya, and Maria says "Three months went by so fast", calling the player `@p`-san (adv_01_11#0004).
- **22-24. Bonding.**
  - 22: Maria is bored because he does all her work. She challenges him to chess with her housework as the stake and
    wins: "Checkmate!" She learns Go, Muffy!!
  - 23: Valentine's role reversal. He gives her chocolate (rose cream / mint / orange peel), then she gives hers. She
    learns Angel Smile.
  - 24: A revealing new "mansion uniform" embarrasses her, then she finds him dozing from double duty.
- **25. Won.** Maria has no wish. Her ordinary days are her happiness. "Thank you... I'm glad I met you."
- **25b. Lost.** Relieved to be just a maid again, she offers to make tea for him.
- **26. Epilogue.** "My time as your own ojousama is over... it's your fault I feel lonely. Will you work at the
  mansion with me?"
- **sys_07_01.** Maria scouting rivals; gently teasing, motherly.

## Maria daily and produce talk
scripts: ika/sys_08_01.json

- Maria's conversations: what an ojousama means to you, what she'd like done, how she'd win a maid contest, gifts.
- Dates include NagiNagi Land, "a deserted amusement park inside Nagi's house". Teasing older-sister warmth.

## Hinagiku route events
scripts: ika/adv_02_*.json ika/sys_07_02.json

- **02. Meeting.** Hinagiku buys hot cocoa ("cacao polyphenols are healthy!"). The player is a jobless butler and
  faints from hunger. He grovels and she agrees: "If I do it, I'm going all out. I hate losing."
- **09-11.** On the spaceship, afraid of heights, she refuses to look out ("space has no bottom!"), with Izumi. At the
  church she's buried in chocolate from girls and wishes she had someone to give chocolate to herself (to Maria). At
  the Final, Izumi.
- **22-24. Bonding.**
  - 22: Training runs. He collapses and wakes on her lap: "The lap pillow was because you fainted! The reward is the
    juice!" She learns Men! Do! Kote! Tsuki!!
  - 23: Valentine's. Girls keep giving her chocolate; he gives her his. She learns Capable Sister.
  - 24: Her birthday, 3 March (he jokes it's "Ear Day"). A present, a song and cake; she wishes to be this happy next
    year too.
- **25. Won.** The tree offers to make her flat chest distinguishable from her back. She threatens it and it flees:
  "You're fine as you are!" The player agrees, and she says "Thank you."
- **25b. Lost.** "Did I get a little more girly?" She promises they'll win next time.
- **26. Epilogue.** "We're not butler and ojousama any more... I want a reason to stay together. I... you..."
- **sys_07_02.** Hinagiku's sharp, competitive scouting banter.

## Hinagiku daily and produce talk
scripts: ika/sys_08_02.json

- Hinagiku's conversations on butlers, rewards and confidence.
- Brisk "-よ/-わね/-かしら" big-sister register. Flustered at compliments.

## Sakuya route events
scripts: ika/adv_03_*.json ika/sys_07_03.json

- **02. Meeting.** Sakuya does a full manzai routine on the meaning of the "~" in "Warm~", then self-tsukkomi. She's
  in a comedy slump, so the player pitches "hijack the contest with comedy". She declares herself his partner and
  master and vows to make him a real comedian.
- **09-11.** On the spaceship she teases a gloomy Wataru ("you're extra tiny"). At the church, Saki. At the Final,
  Isumi; she's proud she never gave up.
- **22-24. Bonding.**
  - 22: An all-night "50 Years of Japanese Comedy" marathon. She falls asleep murmuring "us... a married comedy
    duo..." and orders him to erase the memory. She learns Comedian Soul!
  - 23: Valentine's "chocolate fortune": pink super-sweet, blue super-bitter or yellow super-hot. The fortune was for
    her future, which is "a ballad" (she meant rose-coloured). She learns Big Sis's Kindness.
  - 24: Her homemade bento (choices joke about stomach medicine).
- **25. Won.** She lectures the tree on timing until it asks to leave, forgets her wish, then wishes for the perfect
  comedy partner. The tree says "Ask the one beside you," which is `@p` (adv_03_25#0050).
- **25b. Lost.** "No breaking up the act till we win!"
- **26. Epilogue.** She thanks him and catches herself on a "death flag". Then: "Keep bein' my partner!"
- **sys_07_03.** Sakuya's loud Kansai scouting banter.

## Sakuya daily and produce talk
scripts: ika/sys_08_03.json

- Sakuya's conversations: what you want from her, your special skill, which rides you like ("today we're going to
  NagiNagi Land!"), a spy-movie night.
- Constant boke/tsukkomi.

## Isumi route events
scripts: ika/adv_04_*.json ika/sys_07_04.json

- **02. Meeting.** Isumi tries to buy a drink with an exorcism charm. She explains that the contest's prize is
  cursed and must be exorcised, and a butler is needed to enter. She mimes a spell she calls "hand soap".
- **09-11.** Space with Nagi. At the church she senses something under the floor (with Wataru). At the Final, Saki.
- **22-24. Bonding.**
  - 22: Night exorcism (the "evil spirit" was a cat), and holding hands. She learns Hachiyou Rokushiki: Gekiha
    Mekkyaku.
  - 23: She gives chocolate, mistakes his stunned silence for refusal and shuts herself behind the shoji. In the end:
    "I do know about Valentine's... I'm a girl too." She learns Flight of the Cat!
  - 24: A spirit sends a challenge letter by post. The player is hurt shielding her; she bandages him into a mummy
    and asks to keep relying on him.
- **25. Won.** Her wish is "safety for the household", so he won't get hurt again.
- **25b. Lost.** "Now... which way is the mansion?"
- **26. Epilogue.** "Not only for work... please stay by my side."
- **sys_07_04.** Scouting; Isumi turns up behind people and gets lost.

## Isumi daily and produce talk
scripts: ika/sys_08_04.json

- Isumi's conversations: butlers must be strong, a butler or maid contest, her wish, rewards, butlers' special moves.
- NagiNagi Land date ("I've been many times..."). Slow, polite, many silences.

## Saki route events
scripts: ika/adv_05_*.json ika/sys_07_05.json

- **02. Meeting.** The player overhears Saki muttering darkly at a vending machine and uses it to pressure her into
  the contest. She refuses as "a maid". He grovels, then plays a "last resort", and she can't escape: "Don't expect
  much."
- **09-11.** On the spaceship she panics about drifting forever (with Sakuya). At the church, Isumi. At the Final,
  Maria; she vows three months' effort won't be wasted.
- **22-24. Bonding.**
  - 22: She sews chick buttons on his butler suit, then makes him a hanten coat. She learns Klutz Skill 200%.
  - 23: Valentine's chocolate, then she trips and loses her glasses: "I'm not a klutz!" She learns Glasses Beam!
  - 24: Ojousama practice. Her "selfish request" is "Selfish @ Ojousama Saki, pon!"; then she orders Uji tea and
    sweets.
- **25. Won.** The tree teases her, then grants her wish to serve the player as a maid, "in tonight's dream".
- **25b. Lost.** Back to being a maid for "some master".
- **26. Epilogue.** Hiccups from nerves, then "Let me take care of you now."
- **sys_07_05.** Scouting; Saki trips while saying she's on form.

## Saki daily and produce talk
scripts: ika/sys_08_05.json

- Saki's conversations: "I'm not really an ojousama", what she'd do in a maid contest, asking for "the right to hang
  the laundry".
- Polite -です/-ますわ register.

## Wataru route events
scripts: ika/adv_06_*.json ika/sys_07_06.json

- **02. Meeting.** "Isn't there a butler lying around somewhere?" Wataru helps up a collapsed butler and hires him.
  He'll wish on the Legendary Tree to revive the Tachibana Group, which needs a contest entry. "I'm a real guy! They
  say guys enter these days. Guess that's the setup."
- **09-11.** Space with Ayumu. At the church, Sakuya. At the Final, Ayumu ("a guy as ojousama is worse than me as
  one!"); he still wonders what's on Isumi's mind.
- **22-24. Bonding.**
  - 22: Ping-pong ("I'll crush you... at ping-pong!", the Thunder Serve). He learns Feel It With Your Soul!!
  - 23: Valentine's. Wataru is swamped with chocolate. The player gives him a rare anime TV recording "with original
    commercials", and he runs off to show his own collection. He learns Tsundere Is Cool!
  - 24: He doubts the revival plan. The player either praises him or jokes about his height. Then the player makes
    him wear a frilly costume and photographs him.
- **25. Won.** He wishes for nothing; he'll rebuild the Group himself. The tree: "Admirable... shorty."
- **25b. Lost.** "Never rely on others for dreams and money."
- **26. Epilogue.** "We make a good combo. Be my secretary at Tachibana Group... pay comes way later."
- **sys_07_06.** Rough-boy scouting banter.

## Wataru daily and produce talk
scripts: ika/sys_08_06.json

- Wataru's conversations: your ideal ojousama, what he wants, butlers serving their master, a "rare video bragging
  contest".
- NagiNagi Land with "two guys". Rough オマエ/～ねー speech.

## Training reactions
scripts: ika/slg_test.json

- After each training command, every one of the 11 contestants (the 7 heroines plus Ayumu, Izumi, Yukiji and
  Hermione) has 144 one-liners.
- The lines run from failure through "so-so" to excellent results: excuses, sulking and thanks to the player.
- Many are short and generic, but each keeps the speaker's voice: Nagi's proverbs (弘法も筆の誤り, "even Kobo slips with the brush"), Yukiji
  blaming hangovers and begging for Yukichi notes, Hermione blaming the scoring machine.

## Contest announcer
scripts: ika/cont_mesage.json

- The Voice of Heaven's commentary, 294 lines: the rules (fan colours to types), crowd entrances, which fan types
  dominate, appeals hitting or missing, sealing effects, stolen Ojousama Points, outfit combos, and the winner of
  the Final.
- Substitutions to keep: `@1`-`@6` contestant names, `%1/%2` butler names, `&0`-`&k` and `&a/&b/&h/&i` type names,
  `&v/&w` appeal names, `%a` venue, `%m/%n` outfit, `%d` contest number.
- Gags: "Is @3 a monster?!" (Gundam), "Hamster side", "No hidden extras for leaving it idle!"

## Hayate Help Call (sys_uranai, filed as fortune telling)
scripts: ika/sys_uranai.json

- This file is not fortune telling. It is the **Hayate Help Call** (ハヤテヘルプコール, line #0214): 234 random tips
  and quips from Hayate under a single speaker entry.
- Content:
  - gameplay hints: rentals, types, contest tactics, and the minigames Mayanbee, Sanzenin ★※□●, Kekkyoku Nankyoku
    Niwa Bouken, Road Fighter Hayate, Hayan and Yie Ar Butler (Konami parodies);
  - butler life advice and jokes ("Pets are nice. Except tigers.");
  - series in-jokes (Klaus and Tama acting shady, one of Izumi's butlers sneaking around, Miki and Risa coming to cheer,
  Makimura-sensei's boyfriend).
- The arm9 string 占い in CG captions belongs to Sakuya's chocolate fortune, not this file.

## System text
scripts: arm9.json banner.json

- **arm9 (1854 strings; box per id in tbl/arm9_boxes.tsv, widths in docs/boxes.tsv):**
  - Menus and commands: room menu, setup, training labels "Ojousama's 'Strength'".
  - Shops: item, dress and appeal names and details (attack/defence types).
  - Map: Hakuo locations, map prompts, the town.
  - Contest labels and venue names (Maya's Spaceship, Hakuo Auditorium, NagiNagi Land, Event Stage, Hakuo Grand
    Auditorium, Alexan Marco Church).
  - Extras lists: 945 voice-test labels, music titles, CG captions, which quote route lines.
  - Save, wireless and network messages, and the name entry ("First, tell me your name.").
  - Speaker-name and pronoun tables used for substitution.
- **banner:** title, subtitle, publisher (ハヤテのごとく！2 / おやしきへん / Konami Digital Entertainment).

### Coverage check

A Python check of script/**/*.json against the `scripts:` globs above found 178 files: 176 ika/*.json plus
arm9.json and banner.json. Each file is in exactly one of the 19 chapters, with none uncovered and none
duplicated. `tools/batches.py chapters` also builds all 19 chapters without reporting lost entries.
