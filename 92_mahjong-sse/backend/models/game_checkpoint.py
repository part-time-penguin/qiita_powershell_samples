from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from core.MjHai import HAI
from managers.state_manager import GameState


def max_rounds_for_game_type(game_type: str) -> int:
    return {"tonpu": 8, "hansou": 12, "zensou": 16}.get(game_type, 8)


def min_rounds_before_top30_sole_match_end(game_type: str) -> int:
    return {"tonpu": 4, "hansou": 8, "zensou": 12}.get(game_type, 4)


@dataclass
class BoardState:
    live_wall: List[HAI] = field(default_factory=list)
    rinshan_supply: List[HAI] = field(default_factory=list)
    dora_pair_face: List[HAI] = field(default_factory=list)
    dora_pair_ura: List[HAI] = field(default_factory=list)
    players_tehai: Dict[str, List[HAI]] = field(default_factory=dict)
    players_kawa: Dict[str, List[HAI]] = field(default_factory=dict)
    dora_indicators: List[HAI] = field(default_factory=list)
    kan_dora_indicators: List[HAI] = field(default_factory=list)
    ura_dora_indicators: List[HAI] = field(default_factory=list)
    kan_ura_dora_indicators: List[HAI] = field(default_factory=list)


@dataclass
class MatchState:
    current_round: int = 0
    game_index: int = 0
    renchan_count: int = 0
    oya_player_name: Optional[str] = None
    player_scores: Dict[str, int] = field(default_factory=dict)
    riichi_deposit: int = 0
    game_running: bool = True
    max_rounds: int = 8
    game_type: str = "tonpu"
    seed: Optional[int] = None


@dataclass
class TurnState:
    game_state: GameState = GameState.INITIAL


@dataclass
class RoundFlagsState:
    riichi_declared_players: Set[str] = field(default_factory=set)
    supplement_draw_tile: Optional[HAI] = None
    round_ended_internally: bool = False
    players_with_called_discards: Set[str] = field(default_factory=set)
    daburu_riichi_window: bool = True
    first_jun_discard_count: int = 0
    houtei_candidate_discarder_name: Optional[str] = None


@dataclass
class GameStateModel:
    board: BoardState = field(default_factory=BoardState)
    match: MatchState = field(default_factory=MatchState)
    turn: TurnState = field(default_factory=TurnState)
    flags: RoundFlagsState = field(default_factory=RoundFlagsState)

    @classmethod
    def for_new_game(
        cls,
        game_type: str = "tonpu",
        seed: Optional[int] = None,
    ) -> GameStateModel:
        m = cls()
        m.match.game_type = game_type
        m.match.seed = seed
        m.match.max_rounds = max_rounds_for_game_type(game_type)
        return m
