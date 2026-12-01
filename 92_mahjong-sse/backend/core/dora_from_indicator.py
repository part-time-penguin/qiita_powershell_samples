from __future__ import annotations

from typing import FrozenSet, Iterable

from core.MjHai import HAI


def dora_tile_value_from_indicator(indicator_value: int) -> int:
    if 0 <= indicator_value <= 8:
        return (indicator_value + 1) % 9
    if 9 <= indicator_value <= 17:
        return 9 + ((indicator_value - 9 + 1) % 9)
    if 18 <= indicator_value <= 26:
        return 18 + ((indicator_value - 18 + 1) % 9)
    if 27 <= indicator_value <= 30:
        return 27 + ((indicator_value - 27 + 1) % 4)
    if 31 <= indicator_value <= 33:
        return 31 + ((indicator_value - 31 + 1) % 3)
    return indicator_value


def actual_dora_tile_values(indicators: Iterable[HAI]) -> FrozenSet[int]:
    return frozenset(dora_tile_value_from_indicator(h.value) for h in indicators)
