"""Shared history-list and replay metadata formatting."""
from __future__ import annotations

from typing import Any
from ..ai.strategy import difficulty_label
from ..lang import english, tr

HISTORY_COLUMNS = (tr("时间"), tr("名次"), tr("难度"), tr("时长"), tr("行动"), tr("炸弹"), tr("标记"))


def history_entry_cells(entry: dict[str, Any]) -> tuple[str, ...]:
    result = entry.get("result", {})
    rank_names = [tr("上游"), tr("二游"), tr("三游"), tr("下游")]
    player_rank = result.get("player_rank")
    rank = rank_names[player_rank - 1] if player_rank in range(1, 5) else "-"
    metadata = entry.get("metadata", {})
    ai_difficulties = metadata.get("ai_difficulties", [])
    ai_difficulty = next((item for item in ai_difficulties if item is not None), "-")
    duration = entry.get("duration_seconds", 0)
    duration = duration if isinstance(duration, int) and duration >= 0 else 0
    statistics = entry.get("statistics", {})
    actions = statistics.get("actions", "-")
    bombs = statistics.get("bombs", [])
    bomb_text = "/".join(str(item) for item in bombs) if len(bombs) == 2 else "-"
    marks = []
    if result.get("guo_a"):
        marks.append(tr("过 A"))
    if statistics.get("tribute_resisted"):
        marks.append(tr("抗贡"))
    return (
        str(entry.get("played_at", "-"))[:19].replace("T", " "),
        rank,
        difficulty_label(ai_difficulty) if english() else str(ai_difficulty),
        f"{duration // 60}:{duration % 60:02d}",
        str(actions),
        bomb_text,
        " / ".join(marks) or "-",
    )


def history_statistics_text(entry: dict[str, Any]) -> str:
    statistics = entry.get("statistics", {})
    if not statistics:
        return tr("历史统计不可用")
    raw_bombs = statistics.get("bombs", [0, 0])
    bombs = raw_bombs if isinstance(raw_bombs, (list, tuple)) and len(raw_bombs) >= 2 else [0, 0]
    return (
        tr("行动 {actions} · 出牌 {plays} · 过牌 {passes} · 报牌 {claims} · 进贡 {tributes} · 炸弹 东西 {bombs0} / 南北 {bombs1}").format(actions=statistics.get('actions', 0), plays=statistics.get('plays', 0), passes=statistics.get('passes', 0), claims=statistics.get('claims', 0), tributes=statistics.get('tributes', 0), bombs0=bombs[0], bombs1=bombs[1])
    )


__all__ = ["HISTORY_COLUMNS", "history_entry_cells", "history_statistics_text"]
