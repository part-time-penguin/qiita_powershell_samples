from typing import Any, Dict, List, Optional, Tuple
from typing import override
from player.player import Player
from player.player_transport import PlayerTransport
from player.table_public_info import TablePublicInfo
from core.MjHai import HAI
from core.furo_meld import FuroMeld
from services.serializer import hai_to_str, hais_to_strs, split_tsumo_from_hand

REQUEST_PATTERN_CHOICE = "request_pattern_choice"
REQUEST_CONFIRM = "request_confirm"


def _pattern_choice_entry(tiles_hai: List[HAI], choice_type: str) -> Dict[str, Any]:
    tiles_s = hais_to_strs(tiles_hai)
    label = f"{choice_type} ({' '.join(tiles_s)})" if tiles_s else choice_type
    return {"tiles": tiles_s, "type": choice_type, "label": label}


class WebPlayer(Player):
    def __init__(
        self,
        name: str,
        transport: PlayerTransport,
    ):
        super().__init__(name)
        self._transport = transport

    def _put_event(self, event_name: str, data: Dict[str, Any]) -> None:
        self._transport.put_event(event_name, data)

    def _request_confirm(
        self, kind: str, prompt_title: str, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        payload = {"kind": kind, "prompt_title": prompt_title, "meta": meta or {}}
        self._put_event(REQUEST_CONFIRM, payload)

    def _request_pattern_choice(
        self,
        kind: str,
        prompt_title: str,
        choices: List[Dict[str, Any]],
        *,
        take_tile: Optional[str] = None,
    ) -> None:
        payload: Dict[str, Any] = {
            "kind": kind,
            "prompt_title": prompt_title,
            "choices": choices,
        }
        if take_tile is not None:
            payload["take_tile"] = take_tile
        self._put_event(REQUEST_PATTERN_CHOICE, payload)

    def _wait_action(self) -> Dict[str, Any]:
        return self._transport.wait_action()

    def _make_display_hand(
        self,
        hand: List[HAI],
        melds: Optional[List[FuroMeld]],
        *,
        has_tsumo: Optional[bool] = None,
    ) -> Tuple[Optional[str], List[str], List[HAI]]:
        tsumo_hai, closed_sorted = split_tsumo_from_hand(
            hand, melds, has_tsumo=has_tsumo
        )
        if tsumo_hai is not None:
            take_tile = hai_to_str(tsumo_hai)
            display_hand = closed_sorted + [tsumo_hai]
        else:
            take_tile = None
            display_hand = closed_sorted
        return take_tile, hais_to_strs(closed_sorted), display_hand

    @override
    def select_discard_tile(
        self,
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
        has_drawn_tile: Optional[bool] = None,
    ) -> HAI:
        take_tile, tiles_str, display_hand = self._make_display_hand(
            hand, melds, has_tsumo=has_drawn_tile
        )
        self._put_event(
            "select_drop_tile",
            {"take_tile": take_tile, "tiles": tiles_str},
        )
        result = self._wait_action()
        default_index = (
            len(display_hand) - 1
            if has_drawn_tile is not False
            else 0
        )
        index = result.get("select_index", default_index)
        index = max(0, min(index, len(display_hand) - 1))
        return display_hand[index]

    @override
    def select_call(
        self,
        possible_calls: List[Dict[str, Any]],
        hand: List[HAI],
        view: Any,
        melds: Optional[List[FuroMeld]] = None,
        table_public: Optional[TablePublicInfo] = None,
    ) -> Optional[Dict[str, Any]]:
        take_tile = (
            hai_to_str(possible_calls[0]["tile"]) if possible_calls else None
        )
        choices = [
            _pattern_choice_entry(call["tiles"], call["type"])
            for call in possible_calls
        ]
        self._request_pattern_choice(
            "call",
            "鳴き対象の選択",
            choices,
            take_tile=take_tile,
        )
        result = self._wait_action()
        index = result.get("select_index", -1)
        if index < 0 or index >= len(possible_calls):
            return None
        return possible_calls[index]

    @override
    def select_agari(self, view: Any, is_tsumo: bool = True) -> bool:
        self._request_confirm(
            kind="agari",
            prompt_title="アガりますか？",
            meta={"is_tsumo": is_tsumo},
        )
        result = self._wait_action()
        return bool(result.get("select_index", 0))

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
        choices = [
            {
                "tiles": [],
                "type": "skip",
                "label": "リーチしない",
            }
        ]
        choices.extend(
            _pattern_choice_entry([tile], "reach")
            for tile in riichi_discards
        )
        choices[0]["notes"] = None
        for idx, _tile in enumerate(riichi_discards):
            waits = []
            if riichi_wait_values and idx < len(riichi_wait_values):
                waits = [hai_to_str(HAI(v)) for v in riichi_wait_values[idx]]
            choice_index = idx + 1
            choices[choice_index]["notes"] = {"agari_tiles": waits}

        candidate_summaries = []
        for idx, tile in enumerate(riichi_discards):
            waits = []
            if riichi_wait_values and idx < len(riichi_wait_values):
                waits = [hai_to_str(HAI(v)) for v in riichi_wait_values[idx]]
            candidate_summaries.append(
                f"{hai_to_str(tile)}=>[{','.join(waits) if waits else ''}]"
            )

        self._request_pattern_choice(
            "reach",
            "リーチ時に捨てる牌を選択",
            choices,
        )
        result = self._wait_action()
        index = result.get("select_index", -1)
        if index <= 0:
            return None
        candidate_index = index - 1
        if candidate_index >= len(riichi_discards):
            return None
        return riichi_discards[candidate_index]

    @override
    def select_kan(
        self, possible_kans: List[Dict[str, Any]], view: Any
    ) -> Optional[Dict[str, Any]]:
        choices = [
            _pattern_choice_entry(kan["tiles"], kan["type"]) for kan in possible_kans
        ]
        self._request_pattern_choice(
            "kan",
            "カンの選択",
            choices,
        )
        result = self._wait_action()
        index = result.get("select_index", -1)
        if index < 0 or index >= len(possible_kans):
            return None
        return possible_kans[index]

    @override
    def select_kyuushu(self, hand: List[HAI], view: Any) -> bool:
        self._request_confirm(
            kind="kyuushu",
            prompt_title="九種九牌で流しますか？",
            meta={"tiles": hais_to_strs(sorted(hand, key=lambda x: x.value))},
        )
        result = self._wait_action()
        return bool(result.get("select_index", 0))

    @override
    def select_chankaan(self, tile: HAI, view: Any) -> bool:
        self._request_confirm(
            kind="chankan",
            prompt_title="槍槓（ロン）しますか？",
            meta={"kaan_tile": hai_to_str(tile)},
        )
        result = self._wait_action()
        return bool(result.get("select_index", 0))
