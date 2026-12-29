"""The game's texts in English, beside upstream's Chinese.

The Chinese stays in the code where upstream has it, and is the key here:
tr("过牌") is "Pass" in English and "过牌" in Chinese. The language is chosen
once, before the other modules are imported (guandan/terminal.py does that),
because many texts are looked up while a module loads. Without a choice it is
Chinese, so upstream's own tests and its other front ends stay as they were.

The English is Asciiverse's, not the author's. After a merge wrap new texts in
tr() and run asciiverse/test_english.py: it names what is missing.
"""
from __future__ import annotations

LANGUAGES = ("en", "zh")
current = "zh"


def use(language: str) -> None:
    global current
    assert language in LANGUAGES, language
    current = language


def english() -> bool:
    return current == "en"


def tr(text: str, place: str = "") -> str:
    """The text in the player's language. A place ("tile") asks for a wording of its own."""
    if current == "zh":
        return text
    return ENGLISH[f"{place}|{text}" if place else text]


GOLD = "[bold #ffd978]"
GOLD_END = "[/bold #ffd978]"

ENGLISH = {
    # the computer players. Upstream names the fifth after a real player, as a tribute
    "新手": "Beginner",
    "进阶": "Intermediate",
    "高手": "Advanced",
    "职业": "Professional",
    "戴长胜": "Grandmaster",
    "AI 档 {difficulty} ({get}) 不存在": "There is no level {difficulty} ({get})",
    "基础理牌与保留炸弹": "Plays simply",
    "规划剩余牌组与出牌手数": "Plans its hand ahead",
    "公开记牌与动态队友配合": "Counts cards, helps out",
    "全局面采样搜索 · 关键局面约 2 秒": "Looks ahead, 2 s a turn",
    "深度团队搜索 · 关键局面约 5 秒（致敬）": "Looks deep, 5 s a turn",
    # cards
    "小王": "Small Joker",
    "大王": "Big Joker",
    "tile|小王": "joker",
    "tile|大王": "JOKER",
    "红桃": "Hearts ",
    "方块": "Diamonds ",
    "黑桃": "Spades ",
    "梅花": "Clubs ",
    "红": "",
    "方": "",
    "黑": "",
    "梅": "",
    "大": "",
    "小": "",
    "{body}配": "{body}",
    # seats and teams
    "东": "East",
    "南": "South",
    "西": "West",
    "北": "North",
    "东西": "East-West",
    "南北": "North-South",
    "{seat}家": "{seat}",
    "你": "you",
    "队友": "partner",
    "对手": "opponent",
    # combinations
    "单张": "Single",
    "对子": "Pair",
    "三张": "Triple",
    "三带二": "Full house",
    "顺子": "Straight",
    "连对": "Tube",
    "钢板": "Plate",
    "炸弹": "Bomb",
    "同花顺": "Straight flush",
    "四王炸": "Joker bomb",
    "对{card}": "Pair {card}",
    "{base_rank}(级牌)": "{base_rank} (level card)",
    "{kind} · 主牌 {rank_text} · 张数 {n_cards} · [{cards}]": "{kind} [{cards}]",
    "不能压过桌面：你选 [{cards}]，识别为 {summary}；桌面最大为 {summary2}；当前级牌 {rank} 会参与单/对/三/三带二/炸弹点数比较":
        "That doesn't beat the table. Yours: {summary}. To beat: {summary2}.",
    "不能压过桌面：你选 [{cards}]，识别为 {summary}；桌面最大为 {summary2}；当前级牌 {rank} 参与单/对/三/三带二/炸弹点数比较":
        "That doesn't beat the table. Yours: {summary}. To beat: {summary2}.",
    # the main menu
    "掼蛋": "Guandan",
    "本地四人牌局": "Four players, two teams",
    "座位": "The table",
    "        西\n\n南              北\n\n        东": "West\n\nSouth         North\n\nEast",
    "你默认坐东，队友在西": "You are East,\nWest is your partner",
    "逆时针行牌 · 双副牌 · 逢人配": "Two decks, 27 cards each,\nbombs and wild cards",
    "牌局大厅": "Welcome",
    "⚠ 玩家数据异常：{notice}": "⚠ Your statistics: {notice}",
    "1  开始新局": "1  New game",
    "2  继续上次的牌局": "2  Continue",
    "3  历史战绩": "3  Past rounds",
    "4  规则说明": "4  How to play",
    "5  退出": "5  Quit",
    "选择后进入对应页面": "New to Guandan? Start with 4.",
    "开始新局": "New game",
    "继续上次的牌局": "Continue",
    "历史战绩": "Past rounds",
    "规则说明": "How to play",
    "退出": "Quit",
    "无法检查存档": "Can't check the saved game",
    "已有未完成存档": "You have a game in progress",
    "继续旧存档、覆盖并开始新局，或取消？": "Continue it, or give it up for a new one?",
    "继续旧存档": "Continue it",
    "覆盖并开始新局": "Give it up, start a new game",
    "取消": "Cancel",
    "无法覆盖存档": "Can't replace the saved game",
    "存档结果无效": "The saved game can't be used",
    # choosing the computer players
    "AI 难度": "The others",
    "选择本局对手强度": "How well should the\ncomputer players play?",
    "本局级牌": "Level",
    "难度越高，AI 越重视牌型结构、协作和残局搜索。": "This goes for your partner, too.",
    "选择档位": "Choose",
    "返回": "Back",
    "AI 档位未上线": "Not available",
    # the table
    "[X] AI\n27 张": "",
    " [bold #ffd978]行动中[/bold #ffd978]": f" {GOLD}to play{GOLD_END}",
    "[green]已出完[/green]": "[green]out of cards[/green]",
    "已出完": "out",
    "{hand_size:2d} 张": "{hand_size:2d} cards",
    "报单": "one card!",
    "报双": "two cards!",
    "报{hand_size}张": "{hand_size} left",
    "[bold #ffd978]{seat_name}家[/bold #ffd978] [dim]{ai_label}[/dim]{marker}\n{done}{claim}":
        f"{GOLD}{{seat_name}}{GOLD_END} [dim]{{ai_label}}[/dim]{{marker}}\n{{done}}{{claim}}",
    "[bold #ffd978]{seat_name}家[/bold #ffd978] [dim]你[/dim]{marker}\n{hand_size:2d} 张{claim_badge}":
        f"{GOLD}{{seat_name}}{GOLD_END} [dim]you[/dim]{{marker}}\n{{hand_size:2d}} cards{{claim_badge}}",
    "（空）": "",
    "[bold #d6b35a]当前轮[/bold #d6b35a]": "[bold #d6b35a]This trick[/bold #d6b35a]",
    " · [bold]最大 {seat}家[/bold]": " · [bold]{seat} is winning it[/bold]",
    "[dim]桌面空，等待先手出牌[/dim]": "[dim]nothing yet: whoever leads may play anything[/dim]",
    " [bold #ffd978]最大[/bold #ffd978]": f" {GOLD}highest{GOLD_END}",
    "  {seat}{marker} [dim]过牌[/dim]": "  {seat}{marker} [dim]passes[/dim]",
    "过牌": "Pass",
    "选牌": "Select",
    "出牌": "Play",
    "提示": "Hint",
    "理牌": "Sort",
    "默认": "Unsort",
    "整组": "Group",
    "锁牌": "Lock",
    "下一局": "Next",
    "重试": "Retry",
    "规则": "Help",
    "S  智能理牌": "S  Sort hand",
    "K  锁定牌型": "K  Lock group",
    "K  解除锁定": "K  Unlock group",
    "N  下一局": "N  Next round",
    "N  下一局 · 级牌 {rank}": "N  Next round, level {rank}",
    "返回大厅": "Leave",
    "已发牌": "Cards are dealt",
    "比赛已结束": "Game over",
    "无": "none",
    "贡还牌阶段": "tribute",
    "发牌中": "dealing",
    "比赛结束": "game over",
    "本局结束": "round over",
    "进行中": "in play",
    "本局开始": "new round",
    "[bold #ffd978]第 {round_index} 局 · {phase} · 本局级牌 {rank}[/bold #ffd978]   "
    "[bold #ffd978]逢人配[/bold #ffd978] {wild}   [bold #ffd978]当前[/bold #ffd978] {current}   "
    "[bold #ffd978]AI[/bold #ffd978] {name}\n"
    "先手 {leader}家 · 最大 {top_player}家 · 队伍级数 东西:{levels0} 南北:{levels1} · 名次 {finished}":
        f"{GOLD}Round {{round_index}}, {{phase}} · Level {{rank}}{GOLD_END}   {GOLD}Wild{GOLD_END} {{wild}}   "
        f"{GOLD}Turn{GOLD_END} {{current}}   {GOLD}AI{GOLD_END} {{name}}\n"
        "Levels: East-West {levels0}, North-South {levels1} · Out: {finished}",
    " · 比赛结束：{winner}方获胜": "",
    " · 下一局级牌 {rank}": " · next: {rank}",
    "新局手牌已发放 · 即将开始贡还牌": "New cards · the tribute comes next",
    "贡还牌阶段 · 请选择{verb}牌": "Tribute · choose a {verb} card",
    "比赛结束！本局级牌 {rank} · {winner}方获胜 · 名次：{order_str}": "Game over! {winner} wins",
    "比赛结束：{winner}方获胜": "{winner} wins the game!",
    " · {name}队未过 A {failures}/3": "",
    "{name}队未过 A {failures}/3": "{name} missed at A, {failures} of 3",
    "本局结束！本局级牌 {rank} · 名次：{order_str} · 下一局级牌 {rank2}{a_notice} · 按 N 继续":
        "Round over! Press N for the next one",
    "轮到你（{turn_name}）· {hand_size} 张": "Your turn ({turn_name}), {hand_size} cards",
    "等待 {turn_name} 出牌中...": "{turn_name} is thinking...",
    "[bold #d6b35a]对家剩余手牌 · {n_cards} 张[/bold #d6b35a]\n":
        "[bold #d6b35a]You're out! Your partner still has {n_cards}:[/bold #d6b35a]\n",
    "[bold #d6b35a]你的手牌[/bold #d6b35a]\n[dim]本局已结束，点击“下一局”继续。[/dim]":
        "[bold #d6b35a]Your hand is empty[/bold #d6b35a]\n[dim]When the round is over, press N for the next.[/dim]",
    " · 理牌 {status}": " · {status}",
    "←→光标 · 空格选牌 · G整组 · K锁牌 · S理牌 · 回车出牌":
        "Arrows: move · Space: select · T: hint · Enter: play · P: pass",
    "←→光标 · 空格选牌 · G整组选牌 · K锁/解锁 · S换理牌 · 回车出牌":
        "Arrows: move · Space: select · G: select the group · T: hint · Enter: play · P: pass",
    "[bold #d6b35a]你的手牌[/bold #d6b35a]  [#cdd7c8]光标 {cursor_pos}/{n_hand_cards} · 已选 {selected_count} 张"
    "{organize_status}[/#cdd7c8]\n[dim]{guide}[/dim]":
        "[bold #d6b35a]Your hand[/bold #d6b35a]  [#cdd7c8]{n_hand_cards} cards, {selected_count} selected"
        "{organize_status}[/#cdd7c8]\n[dim]{guide}[/dim]",
    "进度已另存": "Your game was saved under another name",
    "{error}\n可在“继续上次的牌局”中恢复副本。": "{error}\nYou can bring it back from the Continue page.",
    "保存失败": "Couldn't save",
    "保存失败：": "Couldn't save: ",
    "保存失败：{exc}": "Couldn't save: {exc}",
    "自动保存失败：{exc}": "Couldn't save: {exc}",
    "保存失败：{error}；按 R 重试或 Esc 返回": "Couldn't save: {error}. R tries again, Esc leaves.",
    "后台操作失败：{error}；按 R 重试或 Esc 返回": "Something went wrong: {error}. R tries again, Esc leaves.",
    "；": "; ",
    "、": " and ",
    # sorting the hand
    "牌型·综合": "best groups",
    "{kind}优先": "{kind} first",
    "点数理": "by rank",
    "花色理": "by suit",
    "张数理": "by count",
    "{groups} 组牌型 · {loose} 张散牌": "{groups} groups and {loose} loose",
    "{n_groups} 组": "{n_groups} groups",
    "散牌": "loose",
    "{n_group}张": "{n_group} of a kind",
    "{rank}点": "{rank}",
    "已锁 {n_locked} 组": "{n_locked} locked",
    # what just happened
    "准备开始": "Ready",
    "第 {round_index} 局开始：本局级牌 {rank}，{tribute_notice}；{seat}家先手":
        "Round {round_index}, level {rank}. {seat} leads. {tribute_notice}.",
    "第 {x} 局已发牌：本局级牌 {rank}，请查看手牌": "Round {x} is dealt, level {rank}. Have a look at your cards.",
    "本局已经结束": "The round is over.",
    "还没轮到你，当前是 {seat}家": "Not yet: it's {seat}'s turn.",
    "未选牌": "Select some cards first: Space selects, T gives a hint.",
    "这组牌不是合法牌型：你选 [{cards}]": "These cards don't make a combination: {cards}",
    "非法：{exc}": "You can't do that: {exc}",
    "你出牌：{kind} · {cards}": "You play: {kind} {cards}",
    "你选择过牌": "You pass.",
    "提示：建议过牌": "Hint: nothing you have beats this. Press P to pass.",
    "提示 {position}/{n_hint_candidates}：{kind} · {cards}": "Hint {position} of {n_hint_candidates}: {kind} {cards}",
    "轮到你行动": "It's your turn.",
    "AI 错误": "Computer player:",
    "AI 错误：{exc}": "Computer player: {exc}",
    "{seat} 出牌：{kind} · {cards}": "{seat} plays: {kind} {cards}",
    "{seat} 过牌": "{seat} passes",
    "本局尚未结束，不能开始下一局": "This round isn't over yet.",
    "比赛已经结束，不能开始下一局": "The game is over.",
    "请先准备下一局": "Press N for the next round first.",
    "下一局已经准备好": "The next round is ready.",
    "没有待确认的下一局": "There is no round waiting.",
    "已取消开始下一局": "Cancelled. Press N when you're ready.",
    "取消失败：{exc}": "Couldn't cancel: {exc}",
    "下一局已恢复，请完成贡还牌": "Welcome back. The tribute comes next.",
    # tribute
    "进贡": "tribute",
    "还贡": "return",
    "选择{verb}牌": "Choose a {verb} card",
    "请选择一张牌{verb}": "Choose a {verb} card.",
    "本局贡还牌 · 正在确认，开局前公布结果": "Tribute: about to be settled",
    "本局贡还牌 · 首局无需贡还牌": "No tribute in the first round",
    "本局贡还牌 · 本局没有贡还牌": "No tribute this round",
    "本局贡还牌 · {detail}；{participation}": "Tribute: {detail}",
    "本局贡还牌进行中 · {detail}；待确认最终结果": "Tribute so far: {detail}",
    "你参与了贡还牌": "",
    "你未参与贡还牌": "",
    "{seat}家→{seat2}家{verb} {card}": "{seat} → {seat2}: {verb} {card}",
    "{players}抗贡，本局没有换牌": "none, thanks to both Big Jokers with {players}",
    "贡还牌已经准备好": "The tribute is ready.",
    "所选牌不符合进贡规则": "The rules don't allow that card.",
    "进贡失败：{exc}": "The tribute failed: {exc}",
    # past rounds and replays
    "📊 历史战绩": "Past rounds",
    "查看回放": "Replay",
    "R  查看回放": "R  Replay",
    "关闭": "Close",
    "← 返回": "← Back",
    "历史结果无效": "The records can't be used",
    "暂无可查看的历史战绩。": "There is nothing to replay yet.",
    "请先选择一局历史战绩。": "Choose a round first.",
    "回放结果无效": "The replay can't be used",
    "这局历史记录无法读取。": "This record can't be read.",
    "读取历史记录中…": "Reading...",
    "无法读取回放": "Can't read the replay",
    "无法读取历史记录": "Can't read the records",
    "回放数据无效": "Can't show the replay",
    "回放打开失败：{exc}": "Can't open the replay: {exc}",
    "暂无对局记录": "Nothing here yet",
    "完成一局后记录将显示在这里": "Every round you finish is kept here, card by card.",
    "{match_count} 场比赛 · 最近 {n_history} 局记录": "Games: {match_count} · rounds shown: {n_history}",
    "时间": "Played",
    "名次": "You",
    "难度": "AI",
    "时长": "Time",
    "行动": "Turns",
    "标记": "Notes",
    "上游": "1st",
    "二游": "2nd",
    "三游": "3rd",
    "下游": "last",
    "过 A": "won at A",
    "抗贡": "no tribute",
    "历史统计不可用": "No statistics",
    "行动 {actions} · 出牌 {plays} · 过牌 {passes} · 报牌 {claims} · 进贡 {tributes} · 炸弹 东西 {bombs0} / 南北 {bombs1}":
        "Plays {plays}, passes {passes}, tributes {tributes} · Bombs: East-West {bombs0}, North-South {bombs1}",
    "🔁 对局回放": "Replay",
    "{played_at} · 第 {x} / {n_events} 个事件\n{history_statistics_text}":
        "{played_at} · step {x} of {n_events}\n{history_statistics_text}",
    "上一步": "Back",
    "下一步": "Next",
    "首步": "First",
    "末步": "Last",
    "自动播放": "Play",
    "暂停": "Pause",
    "返回战绩": "Leave",
    "← 返回战绩": "← Past rounds",
    "四家手牌\n": "",
    "{seat}家 {n_cards:2d} 张 | {card_text}": "{seat:<5} {n_cards:2d} | {card_text}",
    "等待先手": "nothing",
    "\n当前桌面 | {table_text}": "\nTable    | {table_text}",
    "{result} · 当前 {seat}家 · 桌面 {table} · 手牌 {hands} · 名次 {finish}":
        "{result} · turn: {seat} · out: {finish}",
    "本局进行中": "In play",
    "发牌 · 级牌 {rank} · {seat}家先手": "Cards are dealt, level {rank}, {seat} leads",
    "{seat}家出 {kind} · {cards}": "{seat} plays: {kind} {cards}",
    "{seat}家过牌": "{seat} passes",
    "{seat}家报 {count} 张": "{seat} has {count} left",
    "{seat}家进贡 {card} 给 {seat2}家": "{seat} pays {card} to {seat2}",
    "{seat}家还贡 {card} 给 {seat2}家": "{seat} returns {card} to {seat2}",
    "{seat}家抗贡": "{seat} has the Big Jokers: no tribute",
    "{seat}家漂牌": "{seat} drifts",
    "{team}方升级至 {rank}": "{team} goes up to {rank}",
    "{team}方退回 {rank}": "{team} falls back to {rank}",
    "{team}方级牌保持 {rank}": "{team} stays at {rank}",
    "本局结束 · {order}": "Round over: {order}",
    # the saved game
    "💾 断点续局": "Continue",
    "无法读取存档": "Can't read the saved game",
    "读取存档中…": "Reading...",
    "暂无存档": "There is no saved game",
    "退出未完成的对局时会自动保存": "When you leave a game it is saved here by itself.",
    "存档时间：{savegame_saved_at}": "Saved: {savegame_saved_at}",
    "级牌：{metadata_level} · 玩家：{seat}": "Level {metadata_level}, you are {seat}",
    "当前行动：{seat}": "To play: {seat}",
    "AI 难度：{difficulty_text}": "Computer players: {difficulty_text}",
    "已进行：{n_savegame_events} 步": "Steps so far: {n_savegame_events}",
    "手牌剩余：{hand_sizes_text}": "Cards left: {hand_sizes_text}",
    "继续游戏": "Continue",
    "删除存档": "Delete the saved game",
    "确定删除当前存档？此操作不会删除历史战绩。": "Delete the saved game? Your past rounds stay.",
    "确认删除": "Delete",
    "存档文件损坏": "The saved game is damaged",
    "可以删除损坏存档后重新开始": "Delete it to start afresh.",
    "删除损坏存档": "Delete the damaged game",
    "恢复副本 {recovery_saved_at}（保留当前存档）": "Bring back the copy of {recovery_saved_at}",
    "存档操作失败": "That didn't work",
    "存档已不存在或无法解析。": "The saved game is gone or can't be read.",
    "无法继续存档": "Can't continue",
    "删除失败": "Couldn't delete it",
    # trouble with files
    "存储正在被另一个掼蛋进程使用：{name}": "Another Guandan is using {name}",
    "本程序内其他线程正在写入 {name}（{names}）": "{name} is still being written ({names})",
    "{holder_hint}（等待 {lock_timeout_seconds:.0f} 秒后超时）": "{holder_hint} (gave up after {lock_timeout_seconds:.0f} s)",
    "存档已被其他会话更新，未覆盖。当前进度已另存至 {recovery_path}":
        "Another Guandan has saved a newer game, which was left alone. This one is saved as {recovery_path}",
    "统计字段异常，已修复": "damaged, and repaired",
    "无法备份异常统计，已停止写入": "The statistics are damaged and can't be backed up, so nothing was written",
    "{reason}；原文件已备份为 {name}": "{reason}. The old file was kept as {name}",
    "配置文件无法解析": "the file can't be read",
    "无法备份损坏配置，已停止写入": "The profile is damaged and can't be backed up, so nothing was written",
    "配置内容异常（{exc}）": "the file is damaged ({exc})",
    # the rules page
    "📜 掼蛋规则": "How to play Guandan",
}

# What the engine says in English when a move is not allowed, in words for players.
PLAIN = {
    "leader cannot pass": "you lead this trick, so play something.",
}


def plain(error: Exception) -> str:
    return PLAIN.get(str(error), str(error)) if english() else str(error)


# The rules page. Not a translation line by line: upstream's page reminds people
# who know the game, this one is for people who don't. The rules are the same.
# Names of combinations as in the English descriptions of Guandan.
RULES = """\
[bold #ffd978]The idea[/]
Four players, two teams: you and the player across the table against
the other two. Get rid of your 27 cards, and help your partner get rid
of theirs. The first one out wins the round for their team.

Every win moves a team up, from level 2 through 10, J, Q and K to A.
The first team to win at A wins the game. Guandan (gwan-dan, "throwing
eggs") comes from Huai'an in eastern China, and is played by millions.

[bold #ffd978]A trick[/]
- Whoever leads plays any combination from the list below.
- Then it goes round, East, North, West, South: play the SAME kind of
  combination, but higher, or pass. A bomb beats everything that isn't
  a bigger bomb.
- You may pass now and still play later in the same trick.
- When all the others pass, whoever played last leads the next trick.
- If that player has just run out of cards, their partner leads.

[bold #ffd978]Combinations[/]
  Single          one card              K
  Pair            two of a rank         9 9
  Triple          three of a rank       7 7 7
  Full house      triple and pair       7 7 7 4 4     the triple counts
  Straight        five in a row         5 6 7 8 9     always five
  Tube            three pairs in a row  4 4 5 5 6 6   always three
  Plate           two triples in a row  8 8 8 9 9 9   always two
An ace is high or low in a row: 10 J Q K A, or A 2 3 4 5. Nothing goes
round the corner: Q K A 2 3 is not a straight. Two Jokers are a pair
only if they are alike.

[bold #ffd978]Bombs, from small to big[/]
  four of a rank
  five of a rank
  straight flush: a straight in one suit
  six of a rank, then seven, eight, nine, ten
  Joker bomb: all four Jokers. Nothing beats it.
Of two bombs with the same number of cards the higher rank wins.

[bold #ffd978]Which card is higher?[/]
  2 3 4 5 6 7 8 9 10 J Q K A, the level card, joker, JOKER
Suits don't matter. "joker" is the Small Joker, "JOKER" the Big one.

[bold #ffd978]The level card[/]
Each round is played at a level: the level of the team that won the
round before. At level 5 all eight fives are level cards. They beat
aces, alone or in pairs, triples, full houses and bombs. In a
straight, tube or plate they are just fives.

[bold #ffd978]Wild cards[/]
The two level cards of hearts are wild, marked with a star: ★5♥. In a
combination they stand for any card you need, except a Joker. That's
how a bomb can have nine or ten cards. Alone, a wild card is a level
card. If your cards can be read in more ways than one, the game takes
the one that beats the table, or else the strongest.

[bold #ffd978]Going up[/]
The round ends when three players are out. Only the team that was out
first goes up:
  1st and 2nd     3 levels
  1st and 3rd     2 levels
  1st and last    1 level
So don't just run: a partner who comes in last costs two levels.
(Some people call the four places banker, follower, third, dweller.)

[bold #ffd978]Winning at A[/]
At A a team has to finish 1st and 2nd or 1st and 3rd to win the game.
Each round at A without that is a miss, and with the third miss the
team falls back to level 2.

[bold #ffd978]Tribute[/]
From the second round on, before play:
- The last player gives their highest card (not a wild one) to the
  first. If one team came in 3rd and last, both of them pay: the
  higher card goes to the first player, the other to the second. If
  the two are equal, the first player gets the one from their left.
- Whoever got a card gives one back: 10 or lower, no level card.
- Who paid the first player leads the first trick.
- If those who should pay hold both Big Jokers, there is no tribute,
  and the player who was first leads.

[bold #ffd978]Counting down[/]
From ten cards down, everybody sees how many you have left. When you
are out you see your partner's cards.

[bold #ffd978]Some advice[/]
- Your partner is winning the trick? Let them. Pass.
- Lead your low singles and pairs while you still have cards to get
  the lead back.
- Keep a bomb for the moment somebody else is down to a few cards.
- Lost? T shows what you could play, one idea after the other.
"""

CONTROLS = """\
[bold #ffd978]Keys[/]
  Arrows          move over your cards
  Space           select a card, or let go of it
  Enter           play what you selected
  P               pass
  T               hint; again for the next one
  S               sort: best groups, by rank, by suit, by count
  Shift+S         back to the plain order
  G               select the whole group under the cursor
  K               lock what you selected as a group, or unlock it
  N               next round
  R               try again after an error
  ?               this page
  Esc             leave; the game is saved
  Ctrl+Q          quit
You can also click on cards and buttons.
"""
