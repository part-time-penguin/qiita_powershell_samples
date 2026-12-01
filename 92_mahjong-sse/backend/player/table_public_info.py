from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Tuple

from core.MjHai import HAI
from core.seat_wind import dealer_relative_seat_hai, round_wind_hai


@dataclass(frozen=True)
class TablePublicInfo:
    round_wind: HAI
    seat_wind: HAI
    dora_indicators: Tuple[HAI, ...]
    rivers: Tuple[Tuple[str, Tuple[HAI, ...]], ...]
    scores: Tuple[Tuple[str, int], ...]
    discard_turn_order: Tuple[str, ...]
    all_players_menzen: bool
    is_first_discard_of_hand: bool
    self_name: str
    players_riichi: Tuple[Tuple[str, bool], ...]

    def self_score(self) -> int:
        for name, score in self.scores:
            if name == self.self_name:
                return score
        return 0

    def is_score_leader(self) -> bool:
        my_score = self.self_score()
        return all(score <= my_score for _, score in self.scores)

    def riichi_opponent_names(self) -> Tuple[str, ...]:
        return tuple(
            name
            for name, is_riichi in self.players_riichi
            if name != self.self_name and is_riichi
        )

    def river_tile_values(self, player_name: str) -> frozenset[int]:
        for name, tiles in self.rivers:
            if name == player_name:
                return frozenset(t.value for t in tiles)
        return frozenset()

    def genbutsu_values_vs_riichi_opponents(self) -> frozenset[int]:
        opponents = self.riichi_opponent_names()
        if not opponents:
            return frozenset()
        sets = [self.river_tile_values(name) for name in opponents]
        result = sets[0]
        for s in sets[1:]:
            result = result & s
        return frozenset(result)

    @staticmethod
    def from_game_manager(gm: Any, player: Any) -> TablePublicInfo:
        players = gm.users_manager.get_players()
        seat_wind = dealer_relative_seat_hai(players, gm.oya_player, player)
        round_wind = round_wind_hai(gm.model.match.current_round)
        dora = tuple(gm.model.board.dora_indicators) + tuple(
            gm.model.board.kan_dora_indicators
        )
        rivers = tuple(
            (p.name, tuple(gm.model.board.players_kawa[p.name])) for p in players
        )
        scores = tuple((p.name, gm.model.match.player_scores[p.name]) for p in players)
        players_riichi = tuple((p.name, bool(p.is_riichi)) for p in players)
        turn_order = []
        seen = set()
        current = gm.oya_player
        for _ in range(len(players)):
            if current is None or current.name in seen:
                break
            turn_order.append(current.name)
            seen.add(current.name)
            current = gm.users_manager.get_next_player_from(current)
        if len(turn_order) != len(players):
            turn_order = [p.name for p in players]

        all_players_menzen = all(len(p.melds) == 0 for p in players)
        own_kawa = gm.model.board.players_kawa[player.name]
        return TablePublicInfo(
            round_wind=round_wind,
            seat_wind=seat_wind,
            dora_indicators=dora,
            rivers=rivers,
            scores=scores,
            discard_turn_order=tuple(turn_order),
            all_players_menzen=all_players_menzen,
            is_first_discard_of_hand=len(own_kawa) == 0,
            self_name=player.name,
            players_riichi=players_riichi,
        )
