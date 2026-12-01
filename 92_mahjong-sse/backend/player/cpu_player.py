import random
from typing import Any, Callable, Dict, List, Optional, Tuple
from typing import override

from core.MjHai import HAI
from core.furo_meld import FuroMeld
from player.call_policy import select_yakuhai_aware_call
from player.discard_policy import select_cpu_discard_hai
from player.player import Player
from player.table_public_info import TablePublicInfo

DiscardPolicyFn = Callable[
    [
        List[HAI],
        Optional[List[FuroMeld]],
        Optional[HAI],
        Optional[HAI],
        Optional[Tuple[HAI, ...]],
        Optional[TablePublicInfo],
    ],
    HAI,
]

CallPolicyFn = Callable[
    [
        List[Dict[str, Any]],
        Optional[List[FuroMeld]],
        TablePublicInfo,
    ],
    Optional[Dict[str, Any]],
]


class CPUPlayer(Player):
    def __init__(
        self,
        name: str,
        *,
        discard_fn: DiscardPolicyFn = select_cpu_discard_hai,
        call_fn: CallPolicyFn = select_yakuhai_aware_call,
    ) -> None:
        super().__init__(name)
        self._discard_fn = discard_fn
        self._call_fn = call_fn

    @override
    def select_discard_tile(
        self,
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
        has_drawn_tile: Optional[bool] = None,
    ) -> HAI:
        seat_wind = table_public.seat_wind if table_public else None
        round_wind = table_public.round_wind if table_public else None
        dora = table_public.dora_indicators if table_public else None
        return self._discard_fn(hand, melds, round_wind, seat_wind, dora, table_public)

    @override
    def select_call(
        self,
        possible_calls: List[Dict[str, Any]],
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
    ) -> Optional[Dict[str, Any]]:
        if table_public is None or not possible_calls:
            return None
        return self._call_fn(possible_calls, melds, table_public)

    @override
    def select_agari(self, view: Any, is_tsumo: bool = True) -> bool:
        return True

    @override
    def select_riichi(
        self,
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        riichi_discards: Optional[List[HAI]] = None,
        riichi_wait_values: Optional[List[List[int]]] = None,
    ) -> Optional[HAI]:
        if not riichi_discards:
            return None
        if not riichi_wait_values:
            return riichi_discards[0]

        best_idx = 0
        best_wait_count = -1
        max_len = min(len(riichi_discards), len(riichi_wait_values))
        for idx in range(max_len):
            waits = riichi_wait_values[idx]
            wait_count = len(waits) if isinstance(waits, list) else 0
            if wait_count > best_wait_count:
                best_wait_count = wait_count
                best_idx = idx
        return riichi_discards[best_idx]

    @override
    def select_kan(
        self, possible_kans: List[Dict[str, Any]], view: Any
    ) -> Optional[Dict[str, Any]]:
        if not possible_kans:
            return None
        return possible_kans[0]

    @override
    def select_kyuushu(self, hand: List[HAI], view: Any) -> bool:
        return random.random() < 0.5

    @override
    def select_chankaan(self, tile: HAI, view: Any) -> bool:
        return True
