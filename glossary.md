# Glossary - Hayate no Gotoku! Ojousama Produce Daisakusen: Boku Iro ni Somare! Oyashiki Hen

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`batches.py check` enforces every table row: where the JP form occurs, one of the EN forms (separated by `/`) must
appear in the English. Words with several natural renderings are under "Preferred renderings" instead (not enforced).

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Hayate-kun, Nagi-ojousama, Katsura-sensei, Hina-chan). Name order: Western.
- Romanisation source: official English (Viz / anime English release) where it exists, else Hepburn without macrons.
- Credits: English.
- Register / flavour: light JP flavour, the anime's comic voice; manzai terms in English ("straight man", "funny
  man"); otaku and Konami parodies kept recognisable. Sound effects in English, plain (no asterisks).
- Abbreviations: none to fit (D4); condense wording, then report LONG.
- お嬢様 (D10): always "ojousama": address "Ojousama", after a name "-ojousama", the role noun "ojousama" (plural
  "ojousama", no -s), titles "Ojousama Contest", "Ojousama Points (OP)". Never "milady" or "young lady".

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・/…… -> ..., ！？ -> ?!, ～ -> ~ only where it carries voice,
  ★ ♪ ♥ may stay (2 cells each).
- Voices and examples: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 綾崎ハヤテ | Hayate Ayasaki | | ハヤテ = Hayate | |
| 三千院ナギ | Nagi Sanzenin | | ナギ = Nagi | |
| マリア | Maria | | | |
| 桂ヒナギク | Hinagiku Katsura | | ヒナギク = Hinagiku; ヒナ = Hina | |
| 愛沢咲夜 | Sakuya Aizawa | | 咲夜 = Sakuya; サク = Saku (Nagi's nickname) | |
| 鷺ノ宮伊澄 | Isumi Saginomiya | | 伊澄 = Isumi | Izumi |
| 瀬川泉 | Izumi Segawa | | 泉 = Izumi | Isumi |
| 西沢歩 | Ayumu Nishizawa | | 歩 = Ayumu; Nagi calls her ハムスター "the Hamster" | |
| 橘ワタル | Wataru Tachibana | | ワタル = Wataru | |
| 貴嶋サキ | Saki Kijima | | サキ = Saki; she calls Wataru 若 "Young Master" | |
| 桂雪路 | Yukiji Katsura | | 雪路 = Yukiji; 桂先生 = Katsura-sensei | |
| ハーマイオニー | Hermione | | Hayate in disguise; 綾崎ハーマイオニー = Hermione Ayasaki | |
| クラウス | Klaus | | Sanzenin head butler | |
| タマ | Tama | | Nagi's white tiger | |
| シラヌイ | Shiranui | | Nagi's kitten | |
| ハムスター | Hamster | | Ayumu's nickname, capitalised | |
| 伝説の樹 | Legendary Tree | | talking wish tree | |
| 天の声 | Voice of Heaven / Narrator | | the narrator / contest announcer; "Narrator" only where a 29-cell gallery label can't hold "Voice of Heaven" | |
| セバスチャン | Sebastian | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 白皇学院 | Hakuo Academy | | 白皇 = Hakuo | |
| 三千院家 | Sanzenin | | "the Sanzenin family/household/mansion" | |
| 橘グループ | Tachibana Group | | | |
| ナギナギランド | NagiNagi Land | | | |
| 潮見高校 | Shiomi High | | | |
| 負け犬公園 | Loser Dog Park | | | |
| レンタルショップタチバナ | Rental Shop Tachibana | | | |
| アレクサンマルコ教会 | Alexan Marco Church | | | |
| 大講堂 | Grand Hall | | venue label "Hakuo Academy Grand Hall" (wraps to 2 lines in 22x3) | |
| 動画研究部 | Animation Research Club | | Nagi's club | |
| 生徒会長 | student council president / President | | Hinagiku's title | |
| 生徒会 | student council | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| お嬢様 | ojousama | | D10 | milady, young lady |
| コンテスト | contest | | | |
| 執事 | butler | | | |
| アピール | appeal | | contest move | |
| ファン | fan | | contest resource, "fans" | |
| 必殺Ｖアピール | Super V-Appeal | 16 | | |
| 必殺ビデオアピール | Super Video Appeal | | rented special move | |
| 固有アピール | Signature Appeal | 16 | also キャラ固有アピール | |
| 通常アピール | Normal Appeal | | | |
| お嬢様ポイント | Ojousama Points | | ＯＰ = OP | |
| 可憐系 | Graceful | | type 1; 可憐 in menus (可憐アピール) is Graceful too, in plain prose "lovely" | |
| 萌え | moe | | type 2 | |
| ツンデレ | tsundere | | type 6 | |
| 不思議系 | Mystic | | type 4 | |
| 元気系 | Peppy | | type 3 | |
| クール系 | Cool | | type 5 | |
| 無属性 | Neutral | | | |
| 体力系 | Physical | | | |
| 知性系 | Intellect | | | |
| 感性系 | Sensibility | | | |
| かしこさ | Smarts | | parameter | |
| まじめさ | Diligence | | parameter | |
| 表現力 | Expression | | parameter | |
| 想像力 | Imagination | | parameter | |
| かわいさ | Cuteness | | parameter | |
| やさしさ | Kindness | | parameter | |
| 爽やかさ | Freshness | | parameter | |
| 礼儀作法 | Etiquette | | parameter | |
| パトス | Pathos | | currency | |
| 執事真拳 | Butler Fist | | | |
| ハヤテヘルプコール | Hayate Help Call | | | |
| マジカル★デストロイ | Magical★Destroy | | Nagi's manga | |
| 破魔札 | Exorcism Charm | | | |
| 神通棒 | Divine Rod | | | |
| 主従の絆 | Master-Servant Bond | | | |
| 執事の呼び鈴 | Butler's Bell | | | |
| 賢者の石 | Philosopher's Stone | | | |
| マネーフラッシュ | Money Flash | | Nagi's move | |
| エンジェル・スマイル | Angel Smile | | Maria's move | |
| マッフィー | Muffy | | | |
| 八葉六式・撃破滅却 | Hachiyou Rokushiki: Gekiha Mekkyaku / Hachiyou Rokushiki Gekiha | | Isumi's technique, romanised; the short form only where 32 cells can't hold the full one | |
| マヤンビー | Mayanbee | | minigame | |
| ロードファイターハヤテ | Road Fighter Hayate | | minigame | |
| イー・アル・バトラー | Yie Ar Butler | | minigame | |
| けっきょく難局庭冒険 | Antarctic Garden Quest / Antarctic Quest | | minigame (Antarctic Adventure parody); "Antarctic Quest" only in the 29-cell voice/BGM gallery rows | Antarctic Garden Adventure |
| 漢の浪漫 | A Man's Dream | | voice-gallery series; a man's cherished dream, not "romance"; keeps ？ and the number | Manly Romance |
| 覇王・秒殺幽霊波 | Overlord: Instakill Ghost Wave / Overlord Instakill Ghost Wave | | move; same as the redrawn caption (gfx/moves.tsv); "Overlord Instakill Ghost Wave" (no colon) in the 29-cell voice gallery row | Supreme, One-Hit |
| 中華天津炸裂拳 | Tianjin Burst Fist | | move; same as the redrawn caption | Chinese Tenshin |
| めいれいさせろ | Let Me Give Orders | | move; same as the redrawn caption | Lemme |
| きらめき高校 | Kirameki High | | | |
| ひびきの高校 | Hibikino High | | | |
| はばたき学園 | Habataki Academy | | | |

## Preferred renderings (not enforced)
- ちから Strength, 体力 Stamina (parameter), あまえ Sweetness, プライド Pride; 信頼度 trust; 調子/絶好調 form / top form;
  機嫌 mood; 属性 type; 優勝 win; 対戦 versus/match; 偵察 scouting; 特訓 special training; 衣装 outfit; 借金 debt;
  若 Young Master (Saki); 相方 partner (Sakuya); ツッコミ straight man / retort; ボケ funny man; ドジっ娘 klutz;
  お屋敷 the mansion; 必殺技 special move; ファイナル the Final; 願い事 wish; 悪霊 evil spirit; 除霊 exorcism;
  庶民 commoner; メイド服 maid uniform; あったか～い "Warm~"; おじょコン Ojou-Con; ホーション Hotion; 力のシード Power
  Seed; 賢さのシード Smarts Seed; プライドの種 Pride Seed; ハーヤン Hayan.
- Signature moves (contest {3...} spans): 行け！タマ！！ Go, Tama!!; 唸れ私のＧペン！！ Roar, My G-Pen!!; 面・胴・小手・突き
  Men! Do! Kote! Tsuki!!; 有能シスター Capable Sister; 芸人ソウル！ Comedian Soul!; 姐さんのやさしさ Big Sis's Kindness;
  ツッコミストリーム Comeback Stream; 猫の飛翔！ Flight of the Cat!; ドジっ娘スキル２００％ Klutz Skill 200%; 眼鏡Ｂｅａｍ！
  Glasses Beam!; 魂で感じろ！！ Feel It With Your Soul!!; ツンデレカッコ良いぜ！ Tsundere Is Cool!; ハムスタークラーッシュ
  Hamster Crash!!; マジカルハーマイオニーパワ～！ Magical Hermione Power~!

## Decisions from earlier batches
Merged from translator NEW TERM reports (wave 1, b001-b115); not enforced, follow them in fixes and polish.
- People: ギルバート Gilbert (Sakuya's brother; 兄貴 "big bro"); 美希/理沙/虎鉄 Miki/Risa/Kotetsu (ミキちゃん Miki-chan,
  リサちん Risa-chin); 牧村先生 Makimura-sensei; 花菱さん/朝風さん Hanabishi-san/Asakaze-san; ピーコ Peeko; マッフィー Muffy;
  ヒナえもん Hina-emon; ヒナさん Hina-san; 桂ちゃん Katsura-chan; 橘君 Tachibana-kun; いいんちょ(さん) Class Rep; 師匠 master;
  生徒会長さん President-san; 会長 President; 執事さん "Mr. Butler" (not "butler-san"); 借金執事 Debt Butler; 若 Young Master.
- Moves and names: パッチワークの舞 Patchwork Dance; ダブルハンドソープ Double Hand Soap; フットソープ Foot Soap; 二人八葉十六式
  Futari Hachiyou Juurokushiki; 不都合滅却 Futsugou Mekkyaku; 虎の子ファイター Tiger Cub Fighter; カミナリサーブ Thunder Serve;
  元気一発！ Peppy Blast!; 投げキッちゅ Blown Kissy; 獅子座流星群 Leonid Meteor Shower; 生徒会長の号令！ The President's Command!
  (one form; b033-036 wrote "President's Orders!": align in polish); ○○通常 Graceful Basic ... Tsundere Basic.
- Places/things: 家庭菜園場 garden plot; 乙女ロード Otome Road; 執事カフェ butler cafe; ゲームセンター arcade; 講堂 auditorium
  (白皇学院 講堂 Hakuo Academy Auditorium); 中庭 courtyard; 正門 main gate; 時計塔 clock tower; 生徒会室 student council room;
  ハリセン paper fan (おおきにハリセン Much-Obliged Paper Fan); 竹刀 shinai; 学ラン gakuran; 私服 Casuals; 劇場版 Movie.
- Contest/system: 第%d回お嬢様コンテスト Ojousama Contest No. %d; 封印 seal(ing); 対戦用データ versus data; クリアデータ clear data;
  おまけ(モード/メニュー) Extras (Mode/Menu); カード (saves) Game Card; 【予備】 [Spare]; 第N章 Ch. N (8-cell field, flagged);
  レアビデオ自慢コンテスト Rare Video Bragging Contest; 執事/メイドコンテスト Butler/Maid Contest; banner "Hayate the Combat Butler! 2 / Mansion Edition"; title お嬢様プロデュース大作戦 ボク色にそまれっ！
  Ojousama Produce Operation: Be Dyed in My Colors! (logo art: "Ojousama Produce Operation", slogan "Be My Color!").
- Catchphrases: 信じるか信じないかは…あなた次第… "Whether you believe it or not... is up to you..."; もうかりまっか/ぼちぼちでんな
  "Makin' any money?"/"Gettin' by, gettin' by."; Sakuya's scouting line "D-don't get the wrong idea! It ain't like I came
  all this way to see yer moves!"
