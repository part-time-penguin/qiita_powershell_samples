from __future__ import annotations

from typing import Any, Dict, List, Optional, TYPE_CHECKING

from services.serializer import (
    serialize_display_event,
    serialize_agari_result,
    serialize_nagashi_mangan,
    serialize_ryuukyoku_result,
    serialize_game_end,
    consolidate_round_end_buffer,
    hais_to_strs,
)
if TYPE_CHECKING:
    from api.session_manager import GameSession
    from managers.game_manager import GameManager


class RecordingView:
    def __init__(self, player_name: str, session: "GameSession") -> None:
        self.player_name = player_name
        self._session = session
        self._round_buf: List[Dict[str, Any]] = []

    def _put_event(self, event_name: str, data: Dict[str, Any]) -> None:
        self._session.record(event_name, data)

    def display_game_state(self, game_manager: "GameManager") -> None:
        data = serialize_display_event(game_manager, self.player_name)
        self._put_event("display", data)

    def display_agari_result(
        self,
        player_name: str,
        result: Any,
        score_changes: Optional[dict] = None,
        is_nagashi: bool = False,
        is_tsumo: Optional[bool] = None,
        is_chombo: bool = False,
        close_tiles: Any = None,
        open_tiles: Any = None,
        dora: Any = None,
        kan_dora: Any = None,
        ura_dora: Any = None,
        kan_ura_dora: Any = None,
    ) -> None:
        if is_chombo:
            self._round_buf.append(
                {
                    "kind": "chombo",
                    "player": player_name,
                    "score_changes": score_changes or {},
                    "dora": hais_to_strs(dora) if dora else [],
                    "kan_dora": hais_to_strs(kan_dora) if kan_dora else [],
                }
            )
            return
        if is_nagashi:
            self._round_buf.append(
                {
                    "kind": "nagashi",
                    "data": serialize_nagashi_mangan(
                        player_name,
                        score_changes or {},
                        dora=dora,
                        kan_dora=kan_dora,
                    ),
                }
            )
            return
        data = serialize_agari_result(
            player_name,
            result,
            score_changes or {},
            is_nagashi=False,
            close_tiles=close_tiles,
            open_tiles=open_tiles,
            dora=dora,
            kan_dora=kan_dora,
            ura_dora=ura_dora,
            kan_ura_dora=kan_ura_dora,
        )
        self._round_buf.append({"kind": "agari", "data": data})

    def display_ryuukyoku_result(
        self,
        ryuukyoku_type: str,
        tenpai_players: list,
        not_tenpai_players: list,
        score_changes: dict,
        ryuukyoku_hands: Optional[Dict[str, Any]] = None,
    ) -> None:
        base = serialize_ryuukyoku_result(
            ryuukyoku_type,
            tenpai_players,
            score_changes,
            ryuukyoku_hands=ryuukyoku_hands,
        )
        buf: Dict[str, Any] = {
            "kind": "ryuukyoku",
            "reason": base["reason"],
            "tenpai_players": base["tenpai_players"],
            "not_tenpai_players": [p.name for p in not_tenpai_players],
            "score_changes": base.get("score_changes") or {},
        }
        if base.get("ryuukyoku_hands") is not None:
            buf["ryuukyoku_hands"] = base["ryuukyoku_hands"]
        self._round_buf.append(buf)

    def display_final_ranking(self, sorted_scores: list, game_manager: Optional["GameManager"] = None) -> None:
        self._put_event("game_end", serialize_game_end(sorted_scores))

    def display_action(self, message: str) -> None:
        self._put_event("log", {"message": message})

    def display_scores(self, scores: dict) -> None:
        pass

    def display_player_hand(
        self, player_name: str, hand: Any, melds: Any = None
    ) -> None:
        pass

    def wait_for_enter(self, message: str = "", game_manager: Optional["GameManager"] = None) -> None:
        if game_manager is not None:
            self.display_game_state(game_manager)
            game_manager.model.flags.round_ended_internally = True
        self._put_event("round_end", consolidate_round_end_buffer(self._round_buf))
        self._round_buf.clear()
