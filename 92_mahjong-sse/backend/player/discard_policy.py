from __future__ import annotations

from collections import Counter
from typing import List, Optional, Tuple

from core.dora_from_indicator import actual_dora_tile_values
from core.furo_meld import FuroMeld
from core.MjDropCandidateChecker import DropCandidateChecker
from core.MjHai import HAI, HAIColor
from player.table_public_info import TablePublicInfo

_YAOCHUUHAI = frozenset(
    [
        HAI.M1,
        HAI.M9,
        HAI.P1,
        HAI.P9,
        HAI.S1,
        HAI.S9,
        HAI.WE,
        HAI.WS,
        HAI.WW,
        HAI.WN,
        HAI.DW,
        HAI.DG,
        HAI.DR,
    ]
)


def _is_yaochuuhai(hai: HAI) -> bool:
    return hai in _YAOCHUUHAI


def _try_kokushi_discard(
    hand: List[HAI],
    melds: Optional[List[FuroMeld]],
) -> Optional[HAI]:
    if melds:
        return None

    yaochuuhai_count = sum(1 for h in hand if _is_yaochuuhai(h))
    if yaochuuhai_count < 9:
        return None

    non_yaochuuhai = [h for h in hand if not _is_yaochuuhai(h)]
    if non_yaochuuhai:
        chosen = non_yaochuuhai[0]
        branch = "non_yaochuuhai"
    else:
        counts = Counter(h.value for h in hand)
        max_val = max(counts, key=lambda v: counts[v])
        chosen = None
        for h in hand:
            if h.value == max_val:
                chosen = h
                break
        if chosen is None:
            return None
        branch = "duplicate_yaochuuhai"

    return chosen


def drop_hai_score(
    target: HAI,
    combined: List[HAI],
    seat_wind: Optional[HAI] = None,
    round_wind: Optional[HAI] = None,
    dora_indicators: Optional[Tuple[HAI, ...]] = None,
) -> int:
    list_a = list(combined)
    list_a.remove(target)

    yaochuuhai_count = sum(1 for h in combined if _is_yaochuuhai(h))
    chanta_mode = yaochuuhai_count >= 7

    point = 0


    same_after = sum(1 for h in list_a if h.value == target.value)
    if same_after >= 2:
        point += 200
    elif same_after == 1:
        point += 100


    if dora_indicators:
        if target.value in actual_dora_tile_values(dora_indicators):
            point += 50

    if target.next(1) != HAI.INVALID and target.next(1) in list_a:
        point += 50
    if target.prev(1) != HAI.INVALID and target.prev(1) in list_a:
        point += 50
    if target.next(2) != HAI.INVALID and target.next(2) in list_a:
        point += 30
    if target.prev(2) != HAI.INVALID and target.prev(2) in list_a:
        point += 30

    target_color = target.color()
    target_num = target.rank_in_suit()

    if target_num is not None:
        for h in list_a:
            if h.rank_in_suit() == target_num and h.color() != target_color:
                point += 10


    if seat_wind is not None and target == seat_wind:
        point += 1

    if round_wind is not None and target == round_wind:
        point += 1

    if chanta_mode:
        if _is_yaochuuhai(target):
            point += 1
    else:
        if not _is_yaochuuhai(target):
            point += 1

    if target_color in (HAIColor.CHAR, HAIColor.BAMBOO, HAIColor.CIRCLES):
        point += 5
    elif target_color == HAIColor.DORAGON:
        point += 3
    elif target_color == HAIColor.WIND:
        point += 0

    return point


def _pick_by_drop_hai_score(
    candidates: List[HAI],
    combined: List[HAI],
    seat_wind: Optional[HAI],
    round_wind: Optional[HAI],
    dora_indicators: Optional[Tuple[HAI, ...]],
) -> HAI:
    return min(
        candidates,
        key=lambda h: drop_hai_score(
            h, combined, seat_wind, round_wind, dora_indicators
        ),
    )


def _filter_genbutsu_candidates(
    drop_candidates: List[HAI],
    genbutsu_values: frozenset[int],
) -> List[HAI]:
    return [h for h in drop_candidates if h.value in genbutsu_values]


def _should_switch_to_genbutsu_defense(
    table_public: Optional[TablePublicInfo],
    normal_best: HAI,
    safe_candidates: List[HAI],
) -> bool:
    if table_public is None:
        return False
    if not table_public.is_score_leader():
        return False
    if not table_public.riichi_opponent_names():
        return False
    genbutsu_values = table_public.genbutsu_values_vs_riichi_opponents()
    if normal_best.value in genbutsu_values:
        return False
    return len(safe_candidates) >= 1


def select_cpu_discard_hai(
    hand: List[HAI],
    melds: Optional[List[FuroMeld]],
    round_wind: Optional[HAI],
    seat_wind: Optional[HAI],
    dora_indicators: Optional[Tuple[HAI, ...]] = None,
    table_public: Optional[TablePublicInfo] = None,
) -> HAI:
    kokushi = _try_kokushi_discard(hand, melds)
    if kokushi is not None:
        return kokushi

    checker = DropCandidateChecker(hand)
    checker.is_agari()
    drop_candidates = checker.get_scrap_rank()

    combined = list(hand)
    if melds:
        for meld in melds:
            combined.extend(meld.tiles)

    score_kwargs = (combined, seat_wind, round_wind, dora_indicators)
    normal_best = _pick_by_drop_hai_score(drop_candidates, *score_kwargs)

    if table_public is not None:
        genbutsu_values = table_public.genbutsu_values_vs_riichi_opponents()
        safe_candidates = _filter_genbutsu_candidates(
            drop_candidates, genbutsu_values
        )
        if _should_switch_to_genbutsu_defense(
            table_public, normal_best, safe_candidates
        ):
            return _pick_by_drop_hai_score(safe_candidates, *score_kwargs)

    return normal_best
