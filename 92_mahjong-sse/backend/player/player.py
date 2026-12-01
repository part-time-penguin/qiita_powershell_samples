from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Set

from core.MjHai import HAI
from core.furo_meld import FuroMeld
from core.menzen_rules import is_menzen_for_riichi as menzen_for_riichi_from_melds
from player.table_public_info import TablePublicInfo


class Player(ABC):
    def __init__(self, name: str):
        self.name = name
        self.is_riichi = False
        self.melds: List[FuroMeld] = []
        self.ippatsu_pending = False
        self.double_riichi_declaration = False
        self.furiten_ron_pass_values: Set[int] = set()
        self.riichi_tile: Optional[HAI] = None
        self.riichi_kawa_index: Optional[int] = None
        self.riichi_game_index: Optional[int] = None

    def is_menzen_for_riichi(self) -> bool:
        return menzen_for_riichi_from_melds(self.melds)

    @abstractmethod
    def select_discard_tile(
        self,
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
        has_drawn_tile: Optional[bool] = None,
    ) -> HAI:
        pass

    @abstractmethod
    def select_call(
        self,
        possible_calls: List[Dict[str, Any]],
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
    ) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def select_agari(self, view: Any, is_tsumo: bool = True) -> bool:
        pass

    @abstractmethod
    def select_riichi(
        self,
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        riichi_discards: Optional[List[HAI]] = None,
        riichi_wait_values: Optional[List[List[int]]] = None,
    ) -> Optional[HAI]:
        pass

    @abstractmethod
    def select_kan(self, possible_kans: List[Dict[str, Any]], view: Any) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def select_kyuushu(self, hand: List[HAI], view: Any) -> bool:
        pass

    @abstractmethod
    def select_chankaan(self, tile: HAI, view: Any) -> bool:
        pass
