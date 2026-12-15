# Style reference - voices and worked examples

This file is binding for translators and reviewers, alongside glossary.md (spellings) and docs/decisions.md (D1
keeps honorifics and uses Western name order). Counts are occurrences in the dialogue entries of script/ika/*.json,
attributed to the preceding speaker entry. Proposed term spellings are in work/tl/terms_proposal.md until the
controller moves them to the glossary.

## House rules that shape every line

- **Honorifics stay** (D1), with a hyphen: Nagi-ojousama, Hayate-kun, Katsura-sensei, Hina-chan, Wataru-kun,
  Hayate-sama (Isumi). Bare names stay bare: Maria says "Nagi". Nicknames are translated: ハムスター "the Hamster",
  サク "Saku", 若 "Young Master".
- **お嬢様** keeps its romanised form as an address and as a title: "Ojousama" alone as a vocative, "-ojousama" as a
  suffix, and "Ojousama Contest" (see the terms proposal, UNSURE).
- **The player.** `@p` is the player's name. Keep it exactly once where the JP has it, plus the speaker's honorific
  (`@p-san` for Hayate and Maria). Don't wrap `@p` in quotes or bold, and don't rely on its length: an 8-character
  name fills most of a line.
- **Control codes are copied as they are:**
  - `@t`: time-of-day greeting, from arm9 おはようございます/こんにちは/こんばんは.
  - `@j`, `@l`: alignment and selected character.
  - `{3...}`: highlight span. The closing brace stays.
  - Contest substitutions: `@1`-`@6`, `%1 %2 %d %a %m %n`, `&0`-`&k`, `&a &b &h &i &v &w`.
  - Drop the JP `@n` breaks in self-wrapping boxes (dialogue, choice, contest); the engine wraps English.
- **Box widths** (docs/boxes.tsv):

  | Box | Size |
  |---|---|
  | dialogue | 30 cells x 3 lines, about 85 characters |
  | choice | 24 x 2 |
  | contest commentary | 22 x 3 |
  | speaker | 18 |
  | command | 16 |
  | item / dress / appeal name | 20 |

  Check every long line with `python -X utf8 tools/batches.py fit "text" --box dialogue` (or `--id ID`). JP choice
  strings pad with full-width spaces to force a break, as in `いつものメイド服の方が　良いですよ！ええ！！`. Ignore
  the padding; write one English phrase and let it wrap.
- **Punctuation:**
  - 「」 becomes "..." and 『』 becomes '...'.
  - …… and ………… become "..." (one ellipsis however long the JP run). A line that is only `…………。` stays `...`.
  - ！！ becomes "!!", ！？ becomes "?!", and ～ at a line end becomes "~" only for sing-song speakers (Izumi, Sakuya
    teasing) and is dropped elsewhere.
  - Stutters: "Y-you", "I-I'm".
- **Register.** This is a light comedy dating sim for series fans. Keep the jokes funny in English first. Explain a
  JP reference only if the English line still works as a joke without the reference (Yukichi becomes 10,000-yen
  notes). Parody titles are kept (Gundam, Dragon Ball, Tokimeki Memorial, Konami arcade games).

## Voice table

| Speaker (lines) | JP markers seen | English devices |
|---|---|---|
| **Nagi** ナギ (1967) | 私 331; おまえ 106 / お前 137 to the player; だな 132, のだ 68, だぞ 49; バカ/バカもの 33 ("このバカがっ！", "バカモノッ！！"); ハムスター for Ayumu; は？/へ？ double-takes; otaku refs (ネーム, Gペン, Gundam, Dragon Ball "戦闘力５か、ゴミめ"); flustered stammer when fond (す、すす、スキ…なのか？) | Imperious little heiress: clipped declaratives, "I", "you fool!", "Idiot!", "Hmph."; addresses the player as "you", never by name; flustered dashes and stammers; keep geek references in recognisable English form ("Power level five? Trash."). Never cutesy. |
| **Maria** マリア (2068) | 私 252, あなた 129; polite ですよ 195, ですね 249; ふふっ 114, あらあら 23, うふふ 8; ですわ/ますわ 26; calls Nagi plain ナギ; teasing ～ (どうしましょうね～) | Warm, poised, gently teasing older sister: complete sentences, "Oh my", "Ara ara" only as "My, my"; a soft laugh as "Hehe" or *giggle* sparingly; mock-stern scolding ("That won't do."); slips into flustered short sentences when embarrassed. |
| **Hinagiku** ヒナギク (1818) | 私 210, あなた 120; わね 128, わよ 121, かしら 91 (feminine but brisk); もお！ 17; バカ！ 10; Hayate 君 9 | Confident, competitive, big-sister brisk: "Come on!", "Honestly!", "...Idiot." (when flustered), tag questions ("won't you?", "right?"); short exclamations for embarrassment; no "Ojou" fluff. |
| **Sakuya** 咲夜 (1840) | ウチ 335 / うち 51 (I); 自分 232 = "you" (Kansai); へん 153, ねん 102, やで 66, やん 43, ちゃう 36, あかん 32, ほんま 52, ほな 45, せや 40, アホ 24, なんでやねん 3, さかい 6; manzai boke/tsukkomi, self-tsukkomi (どないやっちゅーねん！), 相方, おじょコン | Breezy Kansai comic: "ya", "yer", "ain't", dropped g's in moderation ("buyin'"), "Seriously?!", "Whaddaya mean...", "Nope!", "Idiot!" for アホ (affectionate), "c'mon", "sure" as a filler; a straight-man retort for every gag ("Why would you do that?!"). Calls the player "you" or "partner". Keep it readable: at most two dialect markers per line. |
| **Isumi** 伊澄 (1697) | 私 136, あなた 69; ………… 82, … everywhere (2814 ellipsis chars); quiet polite ですよ/ます; まぁ、それはそれは; deadpan non-sequiturs (ネコでした。 カーナビで。); ハヤテ様; exorcism jargon (除霊, 悪霊, 八葉六式) | Soft, formal, slow: short clauses broken by "..."; no contractions in formal moments; deadpan punchlines delivered as flat statements ("It was a cat."); "Oh my." for まぁ. |
| **Saki** サキ (1812) | 私 333, あなた 189; ですよ 129, ですね 177, ですわ/ますわ 34; 若 36 (Wataru); ドジ 19; stammer わ、私; へ？; "dark" mutter then panic; ナギお嬢様 29 | Earnest, polite maid: full sentences, "Um!", "Eep!", "Wh-what?!"; apologises a lot; flips between prim formality and flustered babble; "Young Master" for 若; "I'm not a klutz!" |
| **Wataru** ワタル (2081) | オレ 341, オマエ 256 (rough "you"); ねー 249, ねぇ 135, じゃねー 81, だぜ 26, ぜ！ 47; うるせー 10, ちくしょー 3, バカヤロウ; tsundere boy bluster | Rough, cocky boy: "ain't" sparingly, "gonna", "yeah?", "Shut up!", "Dammit!", "Heh."; hotheaded caps ("...at PING-PONG!!"); embarrassed denials ("It's not like--!"). Sex: male, always he/him; the game writes お嬢様？ for him, rendered as "Ojousama?" |
| **Ayumu** 歩 (365) | 私 91, 君 38 to the player; かな 145 (soft "...I guess?"); わよ 17; がーん！; ナギちゃん, ワタル君; commoner self-deprecation, hamster jokes | Upbeat ordinary girl: chatty, "Ehh?!", "Right?", "Oh, come on!", "Waaah!"; question-softeners ("...maybe?"); "Nagi-chan". |
| **Izumi** 泉 (335) | 私 24, 君 11; ～♪ 59, ほえ？ 9, にゃはは 7, えへへ 4; childish なのだ 18; ヒナちゃん 21, ナギちゃん | Airhead sunshine: "~♪" kept, "Huh?", "Nyahaha!", "Ehehe"; childish emphatic "...is what I'm saying!" for のだ; "Hina-chan". |
| **Yukiji** 雪路 (342) | 私 81, アンタ 12 to the player; わよ 20, わね 13; お金 12, お酒, 諭吉さん 3; なんだとーー！; デストローイ; shameless bribery | Loud, broke, shameless adult: "Hey, you!", "WHAT?!", "Cash!", booze jokes; Yukichi becomes "10,000-yen notes" or "a few big bills". Students call her "Katsura-sensei". |
| **Hermione** ハーマイオニー (332) | 僕 68 (boyish "I", the giveaway), polite ですよ 32 / ですね 51; お嬢様 20 to Nagi; 僕は男なんですよー！ | Hayate's polite butler voice from someone in a dress: courteous ("Ojousama!", "Please don't...!"), increasingly desperate; "I'm a boy, you know!" Use he/him in narration. |
| **Hayate** ハヤテ (87 lines + the 234 Help Call tips) | 僕; full keigo, あなた, ですよ！; お嬢様 33; self-deprecating debt jokes; meta humour (元主人公, "this game") | Cheerful, courteous host: "you", "Please", "Leave it to me!", wry asides about debt; tips read like friendly one-liners. |
| **Legendary Tree** 伝説の樹 (48) | grand archaic opener (さぁ…願い事を言うがよい, そなた 3, さらばだ 6) that collapses into rude casual (とっとと願い事を言えよ、おい！ / 盆栽いうな / 帰っていいですか？), (ピキッ) anger marks | Mock-oracular "Speak thy wish..." / "Farewell!" undercut by deadpan modern sass ("Can I go home now?", "Don't call me a bonsai."); render (ピキッ) as "(twitch)". Use "it" in narration. |
| **???** (12) | an unnamed known character before the reveal | "???"; voice of whoever it turns out to be. |
| **Narration** (no speaker, about 30 lines outside sys_uranai) | opening scroll, mastery lines `@jお嬢様は{3…}をマスターした！`, map prompts | Neutral, slightly epic in the opening scroll ("You must walk the path of hardship!"), terse game-system tone for mastery lines. |
| **Voice of Heaven** (cont_mesage, 294) | sports commentator: さぁ, おおっと, でたー！, ！？, crowd-surge hyperbole, Gundam quote (ええい！…化け物か！？) | Hype-man play-by-play: "And here we go!", "Whoa!", "There it is!", "Unbelievable!"; present tense; puns welcome; must fit 22 x 3. |

The player never speaks in a speaker box. His words appear only as choices and as reported speech in the
heroine's next line ("え？　屋敷の仕事は全部あなたがやるって？"). Render that as her echo ("Huh? You'll do *all*
the housework?"). Don't invent his dialogue.

## Paired examples

Every English line below was checked with `tools/batches.py fit` against the box named.

| # | ID (box) | JP | English | Note |
|---|---|---|---|---|
| 1 | adv_op_00#0002 (dialogue) | @t、@n@pさん。 | @t, @p-san. | `@t` expands to the greeting; keep -san. |
| 2 | adv_op_00#0020 (dialogue) | なんといっても、@n僕と違って１億５千万の借金は@nありませんからね！ | After all, unlike me, you don't have a 150-million-yen debt hanging over you! | Hayate's running debt joke. |
| 3 | adv_00_02#0080 (dialogue) | バカものっ！！@n誰がハムスターに負けるかっ！！ | You fool!! As if I'd ever lose to the Hamster!! | Nagi's haughty voice; Hamster = Ayumu. |
| 4 | adv_00_02#0082 (dialogue) | ワタルに関しては@n女ですらないのだぞっ！？ | And Wataru isn't even a GIRL, for crying out loud! | Joke: a boy entered in a girls' contest. |
| 5 | adv_01_02#0040 (dialogue) | 無理です！@nというか、私お嬢様じゃなくて@nメイドなんですよ！？ | Absolutely not! Besides, I'm not an ojousama. I'm a maid! | Maria, polite but firm. |
| 6 | adv_02_02#0044 (dialogue) | でも@nやるからには本気で行くわよ？@n私は負けるのは大キライだから。 | But if I'm doing this, I'm going all out, got it? I can't stand losing. | Hinagiku's brisk わよ. |
| 7 | adv_03_02#0024 (dialogue) | って、納得してるやん、ウチ。@nどないやっちゅーねん！ | Hey, now I'm buyin' it myself! Whose side am I even on?! | Sakuya's self-tsukkomi; light dialect. |
| 8 | adv_03_25#0050 (dialogue) | 隣やて？　隣には@n@pが@nおるだけやん……。 | Next to me? Ain't nobody next to me but @p... | How `@p` reads mid-line: bare name, no quotes. |
| 9 | adv_04_02#0034 (dialogue) | お嬢様コンテストの@n賞品は、呪われています。 | The prize of the Ojousama Contest... is cursed. | Isumi's deadpan, pause carried by "...". |
| 10 | adv_05_02#0016 (dialogue) | いや！　あの！@n別に黒いわけじゃなくてですね！@nちょっと疲れてたといいますか！ | No! Um! It's not like I've got a dark side! I was just a little tired, is all! | 黒い = two-faced. Saki's panic babble. |
| 11 | adv_06_02#0032 (dialogue) | バ、バカヤロウ！@nオレは正真正銘の男だ！ | Y-you idiot! I'm a guy, one hundred percent! | Wataru's rough オレ. |
| 12 | adv_00_17#0122 (dialogue) | つ、次こそは、@n窮鼠猫を噛むって事を@n教えてあげるからねっ！ | N-next time, I'll show you that a cornered hamster can bite the cat! | Proverb bent to her "Hamster" nickname. |
| 13 | sys_07_00#0226 (dialogue) | なぜなら…@n何もやってないからなのだ！！ | Because... I haven't done a single thing!! | Izumi's punchline to "there's nothing to see!"; のだ as childish emphasis. |
| 14 | sys_07_00#0256 (dialogue) | でも諭吉さんに説得されたら@nさすがの私も有ること無いこと@n色々と話しちゃうかもだけどっ！ | Then again, flash a few 10,000-yen notes and I might spill all sorts, true or not! | Yukiji. Yukichi is on the 10,000-yen note; that is the joke. |
| 15 | adv_00_15#0100 (dialogue) | 僕が優勝出来なかったら、@n一生、この格好のままに@nなってしまうんでしょうか…？ | If I don't win... will I be stuck dressed like this for the rest of my life...? | Hermione = Hayate in drag. |
| 16 | adv_00_25#0048 (dialogue) | 盆栽いうな。 | Stop calling me a bonsai. | Legendary Tree dropping the oracle act. |
| 17 | sys_uranai#0050 (dialogue) | ペットっていいですよね。@nトラ以外なら。@n癒やされますよね、トラ以外は。 | Pets are great, aren't they? Except tigers. So soothing. Except tigers. | Help Call quip (Tama is a tiger). Keep the repetition. |
| 18 | adv_00_22#0027-0029 (choice) | アドバイスをする / 褒めちぎる / 批判する | Give advice / Shower with praise / Criticize it | Choices are short verb phrases in the player's voice. |
| 19 | adv_01_24#0039 (choice) | いつものメイド服の方が　良いですよ！ええ！！ | Your usual maid uniform is way better! Really!! | Ignore the full-width padding; 2 lines of 24. |
| 20 | cont_mesage#0216 (contest) | ええい！@n@3は@n化け物か！？ | Blast it! Is @3 some kind of monster?! | Char's Gundam line ("Is it a monster?!"); 22 x 3. |
| 21 | cont_mesage#0029 (contest) | さぁ始まりました。@n第%d回@nお嬢様コンテスト！ | And so it begins! Ojousama Contest No. %d! | Keep `%d`. |
| 22 | adv_00_22#0088 (dialogue) | @jお嬢様は@n{3マネーフラッシュ！！}@nをマスターした！ | @jOjousama learned {3Money Flash!!}! | Keep `@j` first and the `{3...}` span intact; Wataru's version says "Ojousama?". |
