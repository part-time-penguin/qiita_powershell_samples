from __future__ import annotations

from typing import List, Optional, Sequence, Set

from core.MjAgariChecker import AgariChecker
from core.MjHai import HAI, HAI_TYPE_NUM
from core.furo_meld import FuroMeld


def waiting_tile_values_from_concealed_13(tehai: List[HAI]) -> Set[int]:
    if len(tehai) != 13:
        return set()
    waits: Set[int] = set()
    for v in range(HAI_TYPE_NUM):
        hand_14 = list(tehai) + [HAI(v)]
        if AgariChecker(hand_14).is_agari():
            waits.add(v)
    return waits


def _meld_tiles_for_shape(melds: Sequence[FuroMeld]) -> List[HAI]:
    normalized: List[HAI] = []
    for meld in melds:
        tiles = list(meld.tiles)
        if len(tiles) >= 4:
            normalized.extend(tiles[:3])
        else:
            normalized.extend(tiles)
    return normalized


def waiting_tile_values_with_melds_for_riichi(
    tehai_after_discard: List[HAI], melds: Sequence[FuroMeld]
) -> Set[int]:
    waits: Set[int] = set()
    meld_shape_tiles = _meld_tiles_for_shape(melds)
    for v in range(HAI_TYPE_NUM):
        hand_with_win = list(tehai_after_discard) + [HAI(v)] + meld_shape_tiles
        if len(hand_with_win) != 14:
            continue
        if AgariChecker(hand_with_win).is_agari():
            waits.add(v)
    return waits


def waiting_tile_values_with_melds_for_ron(
    tehai_before_ron: List[HAI], melds: Sequence[FuroMeld]
) -> Set[int]:
    return waiting_tile_values_with_melds_for_riichi(tehai_before_ron, melds)


def _can_complete_with_tile(
    tehai_13: List[HAI],
    win_value: int,
    melds: Optional[Sequence[FuroMeld]] = None,
) -> bool:
    if melds:
        meld_shape_tiles = _meld_tiles_for_shape(melds)
        hand_with_win = list(tehai_13) + [HAI(win_value)] + meld_shape_tiles
        if len(hand_with_win) != 14:
            return False
    else:
        if len(tehai_13) != 13:
            return False
        hand_with_win = list(tehai_13) + [HAI(win_value)]
    return AgariChecker(hand_with_win).is_agari()


def kawa_tile_value_set(kawa: List[HAI]) -> Set[int]:
    return {t.value for t in kawa}


def is_sute_furiten_for_ron(
    waiting_values: Set[int], kawa: List[HAI], discard_tile_value: int
) -> bool:
    if discard_tile_value not in waiting_values:
        return False
    return discard_tile_value in kawa_tile_value_set(kawa)


def is_ron_pass_furiten(discard_tile_value: int, furiten_ron_pass_values: Set[int]) -> bool:
    return discard_tile_value in furiten_ron_pass_values


def is_ron_blocked_by_furiten(
    tehai_13: List[HAI],
    kawa: List[HAI],
    discard_tile_value: int,
    furiten_ron_pass_values: Set[int],
    melds: Optional[Sequence[FuroMeld]] = None,
) -> bool:
    if is_ron_pass_furiten(discard_tile_value, furiten_ron_pass_values):
        return True
    kawa_vals = kawa_tile_value_set(kawa)
    if discard_tile_value not in kawa_vals:
        return False
    return _can_complete_with_tile(tehai_13, discard_tile_value, melds)
