from __future__ import annotations

from typing import Any, List, Optional

from core.MjHai import HAI

SEAT_WINDS = [HAI.WE, HAI.WS, HAI.WW, HAI.WN]

ROUND_WIND_HAIS = (HAI.WE, HAI.WS, HAI.WW, HAI.WN)


def round_wind_hai(current_round: int) -> HAI:
    if current_round < 1:
        return HAI.WE
    idx = (current_round - 1) // 4
    return ROUND_WIND_HAIS[idx % 4]


def dealer_relative_seat_hai(
    players: List[Any],
    oya_player: Optional[Any],
    player: Any,
) -> HAI:
    if not players:
        return SEAT_WINDS[0]
    oya = oya_player if oya_player is not None else players[0]
    pi = players.index(player)
    oi = players.index(oya)
    return SEAT_WINDS[(pi - oi) % len(SEAT_WINDS)]
