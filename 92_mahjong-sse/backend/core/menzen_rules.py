from __future__ import annotations

from typing import Any, Iterable, List, Sequence

from core.MjHai import HAI
from core.furo_meld import FuroMeld


def is_menzen_for_riichi(melds: Sequence[FuroMeld]) -> bool:
    return not any(m.is_open for m in melds)


def has_open_furo(melds: Sequence[FuroMeld]) -> bool:
    return any(m.is_open for m in melds)


def meld_rows_as_hais(melds: Sequence[FuroMeld]) -> List[List[HAI]]:
    return [list(m.tiles) for m in melds]


def flatten_tiles(melds: Iterable[FuroMeld]) -> List[HAI]:
    return [t for m in melds for t in m.tiles]


def count_kan_melds(melds: Sequence[FuroMeld]) -> int:
    return sum(1 for m in melds if len(m.tiles) == 4)


def is_four_kan_suukan_ryuukyoku(players: Sequence[Any]) -> bool:
    counts = [count_kan_melds(p.melds) for p in players]
    total = sum(counts)
    if total != 4:
        return False
    return max(counts) < 4
