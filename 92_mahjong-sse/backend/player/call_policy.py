from typing import Any, Dict, List, Optional

from core.MjHai import HAI, HAIColor
from core.furo_meld import FuroMeld

from player.table_public_info import TablePublicInfo


def _hai_is_yakuhai_pon_tile(hai: HAI, round_wind: HAI, seat_wind: HAI) -> bool:
    if hai.color() == HAIColor.DORAGON:
        return True
    if hai.color() != HAIColor.WIND:
        return False
    return hai == round_wind or hai == seat_wind


def _meld_is_yakuhai(
    meld: List[HAI], round_wind: HAI, seat_wind: HAI
) -> bool:
    if not meld:
        return False
    if all(t == meld[0] for t in meld):
        return _hai_is_yakuhai_pon_tile(meld[0], round_wind, seat_wind)
    return False


def has_yakuhai_meld(
    melds: Optional[List[FuroMeld]],
    round_wind: HAI,
    seat_wind: HAI,
) -> bool:
    if not melds:
        return False
    return any(_meld_is_yakuhai(list(m.tiles), round_wind, seat_wind) for m in melds)


def select_yakuhai_aware_call_with_winds(
    possible_calls: List[Dict[str, Any]],
    melds: Optional[List[FuroMeld]],
    round_wind: HAI,
    seat_wind: HAI,
) -> Optional[Dict[str, Any]]:
    yakuhai_ok = has_yakuhai_meld(melds, round_wind, seat_wind)

    for call in possible_calls:
        ctype = call.get("type")
        if ctype == "大明槓":
            continue
        if ctype == "ポン":
            tile = call.get("tile")
            if tile is not None and _hai_is_yakuhai_pon_tile(
                tile, round_wind, seat_wind
            ):
                return call
        elif ctype == "チー" and yakuhai_ok:
            return call
    return None


def select_yakuhai_aware_call(
    possible_calls: List[Dict[str, Any]],
    melds: Optional[List[FuroMeld]],
    table: TablePublicInfo,
) -> Optional[Dict[str, Any]]:
    return select_yakuhai_aware_call_with_winds(
        possible_calls,
        melds,
        table.round_wind,
        table.seat_wind,
    )
