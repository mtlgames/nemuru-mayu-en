# Glossary - Nemuru Mayu

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Name-san, {hero}-sama). Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch (none found), else the natural
  Latin spelling of a foreign word, else Hepburn without macrons.
- Credits: English.
- Three names for one world, never swapped: the spirits say "the Makai" (魔界), Laurence and the fairies "the World of
  Souls" (魂の世界), its makers and guardians "Eden" (楽園). Dakuro points this out as a clue. The word printed in the line
  decides, also where a speaker breaks this habit (Fairy You says 魔界 in three lines).
- Two men are called Desiderio. Add no surname, "Lord", "brother" or "twin" that the Japanese line lacks.
- The player's sex is chosen at the start: never he/she/him/her/sir/lady/my boy/lad for {hero}.
- LP, IP, DC and WP stay as printed; write Life Points, Image Points, Dream Credits where the Japanese spells them out.
- Floors: 地下７階 is B7, tower floors are 7F.
- Enemy and object puns: the Japanese dresses plain words up as Italian (ウメボ, カーレッキ), so the English does too
  (Prunello, Deadwoodo).
- Abbreviations: none. Text that is too long for a one-line field is drawn in the narrow font by the build.

## Style rules
- Punctuation map: 『』 -> '...', 「」 -> "...", ・・・ and …… -> ... (always three dots), ！？ -> !?, 　 (gap) -> a new sentence.
- 『』 marks key words in almost every line. Keep the quotes only for titles, quoted words and first mentions; drop
  them on place names and terms in running text ('決闘界' -> the Duel Realm).
- Voices: docs/style-reference.md.

Tables below are enforced by `tools/batches.py check`. `/` separates alternate forms.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| イズィム | Izimu | | official, in-game credits | Izim, Izum |
| ダクロ | Dakuro | | official | Dacro |
| シリコ | Cirico | | official | Shiriko, Silico |
| カソア | Kasoa | | official | Casoa |
| マシウル | Mashiuru | | official | Masiuru |
| ヨウ | You | | official; fairy, write "Fairy You" or 'You' where it could read as a pronoun | |
| イン | In | | official; fairy, write "Fairy In" where unclear | |
| 封印王 | Sealing King | | "the Sealing King" | Seal King |
| ブレイブハート | Braveheart | | title of the lord Desiderio Tigre | |
| デジデリオ | Desiderio | | two men | |
| ティグレ | Tigre | | | |
| ドラゴーネ | Dragone | | | |
| ロレンス | Laurence | | as Friar Laurence, next to Romeo | Lawrence, Lorenzo |
| ロミオ | Romeo | | | |
| ジュリア | Giulia | | | Julia |
| ルブルム | Rubrum | | | |
| ヴァイス | Weiss | | | |
| アスール | Azul | | | Asul |
| メラン | Melan | | | |
| イグニス | Ignis | | | |
| ローレライ | Lorelei | | | |
| アンジェロ | Angelo | | | |
| ノスフェラトゥ | Nosferatu | | | |
| 幻の女 | Phantom Woman / phantom woman | | Mashiuru, unnamed at first | |
| 妖猫シット | Demon Cat Envy | | シット is 嫉妬; never romanise it | Shit, Shitto |
| ジェラシードア | Envy Door | | same word as the cat | |
| パパーヴル | Papaver | | | |
| ロドン | Rhodon | | | |
| クリノン | Krinon | | | |
| グルナード | Grenade | | | |
| アイスーマ | Ai Suma | | | |
| テッレブルーネ | Terre Brune | | | |
| マッセート | Masseto | | | |
| ヴァッラミスタ | Varramista | | | |
| メッソリオ | Messorio | | | |
| モンテヴェトラーノ | Montevetrano | | | |
| サッシカイア | Sassicaia | | | |
| ブッシャドール | Bussiador | | | |
| パレオ | Paleo | | | |
| スクリオ | Scrio | | | |
| ソレンゴ | Solengo | | | |
| サルヴァレンサ | Salvarenza | | | |
| ダルフォルロマーノ | Dal Forno Romano | | | |
| ヴァロータ | Vallota | | | |
| ティンブレ | Timbre | | | |
| ロニモル | Lonimol | | | |
| アイゼン | Eisen | | | |
| バリック | Barrique | | | |
| マセラシオン | Maceration | | | |
| アッサンブラージュ | Assemblage | | | |
| テロワール | Terroir | | | |
| ソウルストーカー | Soul Stalker | | | Soulstalker |
| ソウル・ストーカー | Soul Stalker | | | |
| ストーカー・ドール | Stalker Doll | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔界 | Makai | | "the Makai" | Demon World |
| 魂の世界 | World of Souls | | | |
| 楽園 | Eden | | | Paradise |
| 結界 | Sanctuary / barrier | | the hub is "the Sanctuary" | |
| 迷宮 | labyrinth | | | |
| 夢の塔 | Tower of Dreams / Tower | | "Tower 3F" in menu choices, the full name in speech | |
| 封印界 | Realm of Seals | | B1 | |
| 人花界 | Human Flower Realm | | B2 | |
| 魔転界 | Rotating Realm | | B3 | |
| 獣王界 | Beast King Realm | | B4 | |
| 守護界 | Guardian Realm | | B5, B10, B15, B19 | |
| 豪剣界 | Mighty Sword Realm | | B6 Izimu | |
| 聖珠界 | Sacred Orb Realm | | B6 Cirico | |
| 宝鎖界 | Jeweled Chain Realm | | B6 Dakuro | |
| 魔爪界 | Demon Claw Realm | | B6 Kasoa | |
| 炎寺院界 | Fire Temple Realm / Fire Priest | | B7; the second form is for enemy names only | |
| 光寺院界 | Light Temple Realm / Light Priest | | | |
| 氷寺院界 | Ice Temple Realm / Ice Priest | | | |
| 闇寺院界 | Dark Temple Realm / Dark Priest | | | |
| 虹王界 | Rainbow King Realm | | B8 | |
| 幻霧界 | Phantom Mist Realm | | B9 | |
| 虚無界 | Void Realm | | B12 | |
| 剣王界 | Sword King Realm | | B14 | |
| 宝物界 | Treasure Realm | | B16 | |
| 決闘界 | Duel Realm | | B17 | |
| 誘導界 | Guiding Realm | | B18 | |
| 御剣界 | Holy Sword Realm | | Tower 1F | |
| 花園界 | Flower Garden Realm | | Tower 2F | |
| 守護騎士界 | Guardian Knight Realm | | Tower 3F, 5F, 7F | |
| 幽冥界 | Nether Realm | | Tower 4F | |
| 月光寺院界 | Moonlight Temple Realm | | Tower 6F | |
| 陽光寺院界 | Sunlight Temple Realm | | Tower 8F | |
| 妖術人形界 | Sorcery Doll Realm | | Tower 9F | |
| 過去界 | Realm of the Past | | Tower 10F | |
| 修羅界 | Asura Realm | | Tower 11F | |
| 赤花屋敷 | Red Flower Manor / Red Manor | | B11; 赤花屋敷界 Red Flower Manor Realm | |
| 白花屋敷 | White Flower Manor / White Manor | | | |
| 青花屋敷 | Blue Flower Manor / Blue Manor | | | |
| 黒花屋敷 | Black Flower Manor / Black Manor | | | |
| 花屋敷 | Flower Manor | | | |
| 鏡の間 | Hall of Mirrors | | | |
| 展望台 | Observation Deck | | | |
| 迷宮入口 | Labyrinth Gate | | | |
| 塔への通路 | Tower Passage | | | |
| トスカーナ | Tuscany | | | |

## Terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 眠ル繭 | Nemuru Mayu / Mayu Gift / Mayu | | title of the book; 繭 alone is "cocoon". "Mayu" only as the save's title in the console's card manager, which holds 4 letters (D32) | |
| 繭 | cocoon / Cocoon / Mayu | | "Mayu" only inside the title | |
| 魔書 | grimoire | | First, Second, Third Grimoire | |
| 魔書事件 | Grimoire Incident | | | |
| 大精霊 | Great Spirit | | | |
| 魔精霊 | Demon Spirit | | | |
| 楽園守護者 | Eden Warden | | Primo, Secondo, Terzo, Quarto, Quinto | Guardian of Eden |
| 楽園守護騎士 | Eden Knight | | | |
| 四天王 | Four Heavenly Kings / Heavenly King | | | |
| 連なる者 | Linked One / Linked King | | "linked to whom?" is asked later; Linked King is a player title | |
| 転生 | reborn / rebirth / Reborn / Rebirth | | children don't know the word | reincarnation, reincarnated |
| 転生の烙印 | Brand of Rebirth | | | |
| 魂のかけら | Soul Fragment | | | |
| 魂の器 | vessel | | "vessel of souls" | |
| 妖術士 | sorcerer / Sorcerer | | You and In | |
| 錬金術師 | alchemist / Alchemist | | also 錬金術士 | |
| 錬金術工房 | Alchemy Workshop | | Dragone Alchemy Workshop | |
| 暁天騎士団 | Dawn Knights | | | |
| 天恩騎士団 | Knights of Grace | | | |
| 黄昏騎士団 | Dusk Knights | | | Twilight Knights |
| 夜想騎士団 | Nocturne Knights | | | |
| 白き騎士 | White Knight | | | |
| 青き騎士 | Blue Knight / blue knight | | | |
| 闘神人形 | War God Doll | | the monster | |
| 闘神のドール | War God's Doll | | the hero's doll of that spirit; likewise "Sage's Doll" and the others | |
| 法皇人形 | Pontiff Doll | | | |
| 賢者人形 | Sage Doll | | | |
| 魔王人形 | Demon King Doll | | | |
| 水晶人形 | Crystal Doll | | | |
| 封印人形 | Sealing Doll | | | |
| 妖術人形 | Sorcery Doll | | | |
| 魔鏡 | Demon Mirror / demon mirror | | | |
| 魔剣 | Demon Sword / demon sword | | | |
| 霸王の剣 | Overlord Sword | | credits print HAO no KEN | Sword of the Overlord |
| 覇王の剣 | Overlord Sword | | | |
| 御剣 | Holy Sword | | same sword as the Overlord Sword | |
| 決闘 | duel | | | |
| コネクト | connect / Connect | | | |
| コーディング | coding / Coding | | the timed input that casts magic | |
| コード | code / Code / coding | | | |
| コードトレーニング | Code Training | | | |
| ウェポントレーニング | Weapon Training | | | |
| ソウルキャッチ | Soul Catch | | | |
| イメージトレーニング | Image Training | | | |
| キースペル | keyspell / Keyspell | | assembled from numbered lines | |
| リターン | Return | | send a spell back | |
| クラッシュ | Clash | | two spells collide | Crash |
| ブランクタイム | Blank Time | | | |
| デスマッチ | Death Match | | | |
| ドリームクレジット | Dream Credit | | DC | |
| イメージポイント | Image Point | | IP | |
| ライフポイント | Life Point | | LP | |
| 特殊能力 | special ability / special abilities / Special Ability / ability / abilities | | | |
| インジェクションルーム | Injection Room | | | |
| ジャンプポイント | Jump Point | | | |
| アジト | Hideout | | | |
| パワーストーン | Power Stone | | | |
| ドリンクアイテム | drink item / Drink Item | | | |
| 未解析アイテム | unidentified item / Unidentified Item | | 解析 is "identify" | unanalyzed |
| 隠しクエスト | hidden quest | | | |
| 追求の儀 | Rite of Pursuit | | | |
| ダークゾーン | Dark Zone | | | |
| 魔法甲冑 | Magic Armor / Magic | | | Armour |
| 青き巨兵 | Blue Colossus / Blue Colossi | | | Giant |
| 赤き巨兵 | Red Colossus / Red Colossi | | | |
| 白き巨兵 | White Colossus / White Colossi | | | |
| 黒き巨兵 | Black Colossus / Black Colossi | | | |
| 虹王 | Rainbow King | | | |
| 虹人 | Rainbow Folk | | | |
| 根付 | netsuke / Netsuke | | | |
| 干支の腕輪 | Zodiac Bracelet | | | |
| 獣の腕輪 | Beast Bracelet | | | |
| 黒死病 | Black Death | | | |
| ラッ教 | Luck Cult | | ラッキー + 教 | |
| 理解力 | Logic | | stat names, one word each | |
| 記憶力 | Memory | | | |
| 認識力 | Sense | | | |
| 応用力 | Wits | | | |
| 想像力 | Vision / imagination | | | |
| 集中力 | Focus / concentration | | | |
| 器用力 | Craft | | | |
| 素早さ | Speed / speed | | | |
| 適応力 | Adapt | | | |
| 炎地 | Fire Ground | | attack magic that runs along the ground | |
| 炎空 | Fire Air | | attack magic that flies | |
| 光地 | Light Ground | | | |
| 光空 | Light Air | | | |
| 氷地 | Ice Ground | | | |
| 氷空 | Ice Air | | | |
| 闇地 | Dark Ground | | | |
| 闇空 | Dark Air | | | |
| 雷地 | Bolt Ground | | | Thunder Ground |
| 雷空 | Bolt Air | | | Thunder Air |
| 雑念 | Noise | | status names match the spells | |
| 禁飾 | Lost Accessory / Ring Ban / Accessory Shield | | Ring Ban is the short status name | |
| 禁武 | Lost Weapon / Weapon Ban / Weapon Shield Ring | | Weapon Ban is the short status name | |
| ウェポンシール / アクセサリーシール / リングシール | Weapon Seal / Accessory Seal / Ring Seal | | the ailments; the same for Drug, Skill, Move, Code and Protect Seal | |
| 敏感 | Sensitive / Sensi- tive | | | |
| 押戻 | Push Back | | | |
| 消球 | Delete Ball | | | |
| 精霊魔法 | Spirit Magic / spirit magic / Spirit Magics / spirit magics | | | |
| 補助魔法 | Support Magic / support magic / Support Magics | | | |
| 万能魔法 | Almighty Magic / almighty magic / Almighty Magics | | | |
| 陽光魔法 | Sunlight Magic / sunlight magic | | | |
| 月光魔法 | Moonlight Magic / moonlight magic | | | |

## Recurring story and system words
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 呪われし者 | Cursed One | 10 | default hero name in the save slot | |
| 剣王 | Sword King / Sword Queen / King / Queen | | the steel-floor rulers are women: Sword Queen | |
| 決闘空間 | Duel Space | | | |
| 降臨攻撃 | Advent Attack | | | |
| 降臨守護 | Advent Guard | | | |
| 老錬金術師 | old alchemist | | | |
| ローブの男 | man in the robe / Man in the Robe / man in a robe | | | |
| 青バラ | blue rose | | | |
| キジバト | turtle dove | | | |
| カットアップダンジョン | Cut-Up Dungeon | | | |
| 禁呪 | forbidden spell | | | |
| ギフトアイテム | Gift Item | | | |
| 根付の腕輪 | Netsuke Bracelet | | | |
| 忌まわしき迷信 | abominable superstition | | | |
| 天の蛇 | Heavenly Serpent | | the rainbow | |
| 忘れられた繭 | forgotten cocoon | | | |
| 選ばれし繭 | chosen cocoon / Chosen cocoon | | | |
| 霸王 | Overlord | | | |
| 封印兵 | Seal Soldier | | | |
| 虹の塊 | Rainbow Shard / rainbow shard | | four | |
| マジックリターン | Magic Return | | | |
| マジッククラッシュ | Magic Clash | | | |
| 魔物探知ゲージ | monster gauge / Monster Gauge | | | |
| 回復の祭壇 | Altar of Recovery | | | |
| 回復の広間 | Hall of Recovery | | | |
| 導きの道 | Path of Guidance | | | |
| 古の精霊 | Ancient Spirit | | | |
| 凍りついた魂 | frozen soul | | | |
| 暗く沈んだ魂 | dark, sunken soul | | | |
| 怪しげな魂 | strange soul | | the souls of You and In | |
| 花の王族 | flower royals / flower royalty | | | |
| 夢の樹 | dream tree / Dream Tree | | | |
| 楽園の糧 | food for Eden / Eden's food | | | |

## Speaker labels
Printed by the build from `tbl/speakers.tsv`; use the same spelling when a line mentions the person. Robed monks, altar
helpers and flower children are a stem plus an English number (イゾレー Isoltwo, デゼルイト Desereight), because clues
point at the number. A label names one speaker: 楽園守護騎士・四天王 is "Eden Knight, Heavenly King", never the Four.
`tests/test_layout.py` checks every label against this file.

## Item, magic and enemy names
Binding list in `docs/names.tsv` (from the game's own tables). `tools/batches.py` checks it like the rows above.
| 魔人 | fiend / Fiend / Flamefiend / Icefiend | | Moonlight Fiend, Sunlight Fiend; never "demon", which is 悪魔 and 魔- compounds | |
| 宝石王国 | Kingdom of Gems | | | |
| 雷鳴騎士 | Thunder Knight | | Romeo | |
| 封印虫 | Seal Bug | | | |
| 悪魔のサソリ | demon scorpion | | | |
| ステータス異常 | status ailment / status / ailments | | | |
| 装身具 | accessory / accessories / trinket / ornament | | trinket only where accessory does not fit | |
| 素体 | base | | weapon base, doll base | |
| 守護精霊 | Guardian Spirit | | | |
| 攻撃精霊 | Attack Spirit | | | |
| 不吉なる双子 | ill-omened twins | | | |
| 復活の儀 | rite of revival / Rite of Revival | | | |
| 降臨 | Advent / advent / descend / descent / come down / comes down / came down / descended | | | |
| 深き炎寺院界 | Deep Fire Temple Realm / Deep Fire Priest | | B13 | |
| 深き光寺院界 | Deep Light Temple Realm / Deep Light Priest | | | |
| 深き氷寺院界 | Deep Ice Temple Realm / Deep Ice Priest | | | |
| 深き闇寺院界 | Deep Dark Temple Realm / Deep Dark Priest | | | |
| 赤花屋敷界 | Red Flower Manor Realm / Red Manor Realm | | | |
| 白花屋敷界 | White Flower Manor Realm / White Manor Realm | | | |
| 青花屋敷界 | Blue Flower Manor Realm / Blue Manor Realm | | | |
| 黒花屋敷界 | Black Flower Manor Realm / Black Manor Realm | | | |
| 宝石の剣王 | Sword King of Gems | | | |
| 鋼鉄の剣王 | Sword Queen of Steel | | | |
| 岩石の剣王 | Sword King of Stone | | | |
| 岩石の王 / 樹木の王 / 宝石の王 / 鋼鉄の女王 | King of Stone / King of Trees / King of Gems / Queen of Steel | | monsters of their own, not the Sword Kings | |
| 樹木の剣王 | Sword King of Trees | | | |
| 赤き花の王 | King of Red Flowers | | | |
| 白き花の王 | King of White Flowers | | | |
| 青き花の王 | King of Blue Flowers | | | |
| 黒き花の王 | King of Black Flowers | | | |
| 樹木王国 | Kingdom of Trees | | | |
| 鋼鉄王国 | Kingdom of Steel | | | |
| 岩石王国 | Kingdom of Stone | | | |
