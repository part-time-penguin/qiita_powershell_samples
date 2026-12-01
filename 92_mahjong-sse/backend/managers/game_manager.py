import random
from typing import Any, Dict, NamedTuple, Optional

from managers.users_manager import UsersManager
from managers.state_manager import GameState
from models.game_checkpoint import (
    GameStateModel,
    max_rounds_for_game_type,
    min_rounds_before_top30_sole_match_end,
)
from core.MjHaiUtils import HaiUtil
from core.MjHai import HaiPrintTable, HAI, HAIColor
from core.furiten_rules import (
    is_ron_blocked_by_furiten as furiten_blocks_ron,
    waiting_tile_values_from_concealed_13,
    waiting_tile_values_with_melds_for_riichi,
)
from services.serializer import hais_to_strs, split_tsumo_from_hand
from core.seat_wind import dealer_relative_seat_hai, round_wind_hai
from core.MjAgariChecker import AgariChecker
from core.furo_meld import FuroMeld
from core.menzen_rules import (
    flatten_tiles,
    has_open_furo,
    is_four_kan_suukan_ryuukyoku,
    meld_rows_as_hais,
)
from player.table_public_info import TablePublicInfo
import mahjong.hand_calculating.hand
from mahjong.tile import TilesConverter
from mahjong.hand_calculating.hand_config import HandConfig
from mahjong.meld import Meld
import logging

logger = logging.getLogger("game")


class _NullView:
    def __getattr__(self, name: str):
        return lambda *args, **kwargs: None


class _AfterDiscardOutcome(NamedTuple):
    action: str
    agari_player: Any = None
    discarding_player_for_ron: Any = None
    agari_result_for_ron: Any = None
    win_tile_ron: Any = None


class GameManager:
    def __init__(
        self,
        view=None,
        web_player=None,
        game_type="tonpu",
        seed=None,
    ):
        self.model = GameStateModel.for_new_game(game_type=game_type, seed=seed)
        self.users_manager = UsersManager()
        self.view = view if view is not None else _NullView()
        self.web_player = web_player
        self._last_ryuukyoku_hands: Optional[Dict[str, Dict[str, Any]]] = None

    @property
    def oya_player(self):
        name = self.model.match.oya_player_name
        if not name:
            return None
        for p in self.users_manager.get_players():
            if p.name == name:
                return p
        return None

    @oya_player.setter
    def oya_player(self, value):
        self.model.match.oya_player_name = value.name if value is not None else None

    def _get_round_name(self):
        cr = self.model.match.current_round
        round_num = (cr - 1) % 4 + 1
        winds = ("東", "南", "西", "北")
        wind_str = winds[(cr - 1) // 4]
        return f"{wind_str}{round_num}局"

    def _advance_hand_counters(self) -> bool:
        self.model.match.game_index += 1
        if (
            self.model.match.current_round == 0
            or self.model.match.renchan_count == 0
        ):
            self.model.match.current_round += 1
            if self.model.match.current_round > self.model.match.max_rounds:
                return False
        return True

    def _format_round_start_label(self) -> str:
        label = (
            f"--- {self._get_round_name()} "
            f"{self.model.match.renchan_count}本場 "
            f"[通算:{self.model.match.game_index}] ---"
        )
        if self._is_all_last():
            label += " （オーラス）"
        return label

    def _start_next_hand(self) -> bool:
        if not self._advance_hand_counters():
            return False
        self.view.display_action(self._format_round_start_label())
        self._start_new_round()
        return True

    def _is_all_last(self):
        mr = self.model.match.max_rounds
        if mr <= 0:
            return False
        return self.model.match.current_round >= mr

    def _maybe_end_on_top30_sole(self) -> None:
        if not self.model.match.player_scores:
            return
        need = min_rounds_before_top30_sole_match_end(self.model.match.game_type)
        if self.model.match.current_round < need:
            return
        scores = list(self.model.match.player_scores.values())
        mx = max(scores)
        if mx < 30000:
            return
        if scores.count(mx) != 1:
            return
        self.model.match.game_running = False
        self.view.display_action(
            "最高点が30,000点以上で単独のため、対局を終了します。"
        )

    def _get_tenpai_discards(self, hand_14):
        tenpai_discards = []
        tenpai_infos = self._get_tenpai_discard_infos(hand_14)
        for info in tenpai_infos:
            tenpai_discards.append(info["discard"])
        return tenpai_discards

    def _get_tenpai_discard_infos(self, hand_14, melds=None):
        melds = list(melds or [])
        tenpai_infos = []
        seen_values = set()
        for i, tile in enumerate(hand_14):
            if tile.value in seen_values:
                continue
            seen_values.add(tile.value)
            hand_13 = hand_14[:i] + hand_14[i + 1:]
            if not melds and len(hand_13) == 13:
                waits = waiting_tile_values_from_concealed_13(hand_13)
            else:
                waits = waiting_tile_values_with_melds_for_riichi(hand_13, melds)
            if waits:
                tenpai_infos.append({"discard": tile, "wait_values": sorted(waits)})
        return tenpai_infos

    def _note_discard_for_first_jun(self) -> None:
        self.model.flags.first_jun_discard_count += 1
        if self.model.flags.first_jun_discard_count >= 4:
            self.model.flags.daburu_riichi_window = False

    def _clear_houtei_candidate_after_discard(self, discarder_name: str) -> None:
        if self.model.flags.houtei_candidate_discarder_name == discarder_name:
            self.model.flags.houtei_candidate_discarder_name = None

    def _clear_ippatsu_all_players(self) -> None:
        for p in self.users_manager.get_players():
            p.ippatsu_pending = False

    def _invalidate_daburu_riichi_on_open_meld(self) -> None:
        self.model.flags.daburu_riichi_window = False

    def _clear_furiten_ron_pass_on_draw(self, player) -> None:
        player.furiten_ron_pass_values.clear()

    def _player_cannot_ron_furiten(self, player, discard_tile) -> bool:
        tehai = self.model.board.players_tehai[player.name]
        kawa = self.model.board.players_kawa[player.name]
        return furiten_blocks_ron(
            tehai, kawa, discard_tile.value, player.furiten_ron_pass_values, player.melds
        )

    def _exclude_ron_candidate_reason(self, player, result, win_tile_ron):
        if self._player_cannot_ron_furiten(player, win_tile_ron):
            return "furiten"
        is_chombo, chombo_reason = self._check_chombo(
            result, player, False, win_tile_ron
        )
        if is_chombo:
            return f"chombo:{chombo_reason}"
        return None

    def _next_call_turn_seq(self) -> int:
        seq = 0
        for p in self.users_manager.get_players():
            for m in getattr(p, "melds", []):
                s = getattr(m, "call_turn_seq", None)
                if isinstance(s, int):
                    seq = max(seq, s)
        return seq + 1

    def _called_tile_position(
        self, call_type: str, call_tiles: list[HAI], called_tile_value: Optional[int]
    ) -> Optional[str]:
        if called_tile_value is None:
            return None
        if call_type == "チー":
            sorted_tiles = sorted(call_tiles, key=lambda t: t.value)
            idx = next(
                (i for i, t in enumerate(sorted_tiles) if t.value == called_tile_value),
                None,
            )
            if idx == 0:
                return "left"
            if idx == 1:
                return "middle"
            if idx == 2:
                return "right"
            return None
        if call_type in ("ポン", "大明槓"):
            return "middle"
        return None

    def _call_type_key(self, call_type: str) -> Optional[str]:
        return {
            "チー": "chi",
            "ポン": "pon",
            "大明槓": "daiminkan",
            "加槓": "kakan",
            "暗槓": "ankan",
        }.get(call_type)

    def start_game(self):
        self.view.display_action("ゲームを開始します...")
        if self.web_player is not None:
            self.users_manager.initialize_web_player(self.web_player, shuffle=True)
        self._initialize_scores()
        self.oya_player = self.users_manager.get_players()[0]

        game_type = self.model.match.game_type
        self.model.match.max_rounds = max_rounds_for_game_type(game_type)

        while self.model.match.game_running:
            if not self._start_next_hand():
                break

        self._end_game()

    def _start_new_round(self):
        self._last_ryuukyoku_hands = None
        deck = HaiUtil.hais_all()
        if self.model.match.seed is not None:
            random.seed(self.model.match.seed)
        random.shuffle(deck)
        dead14 = list(deck[-14:])
        self.model.board.rinshan_supply = dead14[:4]
        rest10 = dead14[4:]
        self.model.board.dora_pair_face = [rest10[2 * i] for i in range(5)]
        self.model.board.dora_pair_ura = [rest10[2 * i + 1] for i in range(5)]
        self.model.board.live_wall = list(deck[:-14])

        self.model.board.players_tehai = {
            p.name: [self.model.board.live_wall.pop(0) for _ in range(13)]
            for p in self.users_manager.get_players()
        }
        self.model.board.players_kawa = {p.name: [] for p in self.users_manager.get_players()}
        self.users_manager.set_current_player(self.oya_player)
        self.model.flags.riichi_declared_players = set()
        self.model.flags.round_ended_internally = False
        self.model.flags.players_with_called_discards = set()

        self.model.turn.game_state = GameState.PLAYER_TURN_DRAW
        self.model.flags.supplement_draw_tile = None
        for player in self.users_manager.get_players():
            player.is_riichi = False
            player.melds = []
            player.ippatsu_pending = False
            player.double_riichi_declaration = False
            player.furiten_ron_pass_values.clear()
            player.riichi_tile = None
            player.riichi_kawa_index = None
            player.riichi_game_index = None
        self.model.flags.daburu_riichi_window = True
        self.model.flags.first_jun_discard_count = 0
        self.model.flags.houtei_candidate_discarder_name = None

        self.model.board.dora_indicators = [self.model.board.dora_pair_face[0]]
        self.model.board.kan_dora_indicators = []
        self.model.board.ura_dora_indicators = []
        self.model.board.kan_ura_dora_indicators = []

        for player in self.users_manager.get_players():
            hand_str = " ".join(
                [
                    HaiPrintTable[hai.value]
                    for hai in sorted(
                        self.model.board.players_tehai[player.name], key=lambda x: x.value
                    )
                ]
            )

        loop_result = self._run_active_round_loop()
        if loop_result is None:
            return
        (
            agari_player,
            discarding_player_for_ron,
            is_tsumo_agari,
            agari_result_for_ron,
            win_tile_ron,
        ) = loop_result
        self._end_round(
            agari_player, is_tsumo_agari, discarding_player_for_ron,
            result=agari_result_for_ron,
            win_tile_ron=win_tile_ron,
        )

    def _end_round(
        self,
        agari_player,
        is_tsumo,
        discarding_player,
        result=None,
        is_kyushukyuhai=False,
        is_four_winds_draw=False,
        is_four_quads_draw=False,
        is_four_riichi_draw=False,
        is_triple_ron_draw=False,
        win_tile_ron=None,
    ):
        self._last_ryuukyoku_hands = None
        self._clear_ura_dora_indicators()
        if is_kyushukyuhai:
            ryuukyoku_type = "九種九牌"
            self.model.match.renchan_count += 1
            self.view.display_ryuukyoku_result(
                ryuukyoku_type, [], [], {}
            )
        elif is_four_winds_draw:
            ryuukyoku_type = "四風子連打"
            self.model.match.renchan_count += 1
            self.view.display_ryuukyoku_result(
                ryuukyoku_type, [], [], {}
            )
        elif is_four_quads_draw:
            ryuukyoku_type = "四槓算了"
            self.model.match.renchan_count += 1
            self.view.display_ryuukyoku_result(
                ryuukyoku_type, [], [], {}
            )
        elif is_four_riichi_draw:
            ryuukyoku_type = "四家立直"
            self.model.match.renchan_count += 1
            self.view.display_ryuukyoku_result(
                ryuukyoku_type, [], [], {}
            )
        elif is_triple_ron_draw:
            ryuukyoku_type = "三家和"
            self.view.display_ryuukyoku_result(ryuukyoku_type, [], [], {})
            oya_tenpai = AgariChecker(
                self.model.board.players_tehai[self.oya_player.name]
            ).is_tenpai()
            if oya_tenpai:
                self.model.match.renchan_count += 1
                self.view.display_action("親が聴牌のため連荘します。")
            else:
                self.model.match.renchan_count = 0
                self.oya_player = self.users_manager.get_next_player_from(
                    self.oya_player
                )
                self.view.display_action("親がノー聴のため親流れします。")
        elif agari_player:
            is_chombo, chombo_reason = self._check_chombo(
                result, agari_player, is_tsumo, win_tile_ron
            )
            if is_chombo:
                self.view.display_action(
                    f"{agari_player.name} チョンボ（{chombo_reason}）。罰符を支払います。"
                )
                score_changes = self._process_chombo_penalty(agari_player)
                self.view.display_agari_result(
                    agari_player.name, None,
                    score_changes=score_changes, is_chombo=True,
                    dora=list(self.model.board.dora_indicators),
                    kan_dora=list(self.model.board.kan_dora_indicators),
                    ura_dora=[],
                    kan_ura_dora=[],
                )
                oya_tenpai = AgariChecker(
                    self.model.board.players_tehai[self.oya_player.name]
                ).is_tenpai()
                if oya_tenpai:
                    self.model.match.renchan_count += 1
                    self.view.display_action("親が聴牌のため連荘します。")
                else:
                    self.model.match.renchan_count = 0
                    self.oya_player = self.users_manager.get_next_player_from(
                        self.oya_player
                    )
                    self.view.display_action("親がノー聴のため親流れします。")
            else:
                self.view.display_action(f"{agari_player.name} のアガリです。")
                if result and hasattr(result, "cost"):
                    score_changes = self._process_agari(
                        agari_player, is_tsumo, discarding_player, result.cost
                    )
                    self._set_ura_dora_for_displayed_agari(agari_player)
                    self.view.display_agari_result(
                        agari_player.name, result, score_changes=score_changes, is_tsumo=is_tsumo,
                        close_tiles=self._closed_hand_for_agari_display(
                            agari_player, is_tsumo, win_tile_ron
                        ),
                        open_tiles=meld_rows_as_hais(agari_player.melds),
                        dora=list(self.model.board.dora_indicators),
                        kan_dora=list(self.model.board.kan_dora_indicators),
                        ura_dora=list(self.model.board.ura_dora_indicators),
                        kan_ura_dora=list(self.model.board.kan_ura_dora_indicators),
                    )
                    if result and hasattr(result, "yaku") and result.yaku:
                        yaku_names = ",".join(y.name for y in result.yaku)
                    else:
                        yaku_names = "(none)"
                if agari_player == self.oya_player:
                    self.model.match.renchan_count += 1
                else:
                    self.model.match.renchan_count = 0
                    self.oya_player = self.users_manager.get_next_player_from(
                        self.oya_player
                    )
        else:
            nagashi_players = self._check_nagashi_mangan()
            if nagashi_players:
                for nagashi_player in nagashi_players:
                    self.view.display_action(
                        f"{nagashi_player.name} の流し満貫！"
                    )
                    score_changes = self._process_nagashi_mangan(nagashi_player)
                    self.view.display_agari_result(
                        nagashi_player.name, None,
                        score_changes=score_changes, is_nagashi=True,
                        dora=list(self.model.board.dora_indicators),
                        kan_dora=list(self.model.board.kan_dora_indicators),
                        ura_dora=[],
                        kan_ura_dora=[],
                    )
                    if nagashi_player == self.oya_player:
                        self.model.match.renchan_count += 1
                    else:
                        self.model.match.renchan_count = 0
                        self.oya_player = self.users_manager.get_next_player_from(
                            self.oya_player
                        )
                if any(score < 0 for score in self.model.match.player_scores.values()):
                    self.model.match.game_running = False
                    self.view.display_action(
                        "点数がマイナスになったプレイヤーがいます。ゲームを終了します。"
                    )
                self._maybe_end_on_top30_sole()
                self.view.wait_for_enter(game_manager=self)
                return

            ryuukyoku_type = "荒牌流局"
            tenpai_players = []
            not_tenpai_players = []
            for player in self.users_manager.get_players():
                if AgariChecker(self.model.board.players_tehai[player.name]).is_tenpai():
                    tenpai_players.append(player)
                else:
                    not_tenpai_players.append(player)

            score_changes = {}
            if len(tenpai_players) > 0 and len(not_tenpai_players) > 0:
                points_to_transfer = 3000
                for tp in tenpai_players:
                    change = points_to_transfer // len(tenpai_players)
                    self.model.match.player_scores[tp.name] += change
                    score_changes[tp.name] = change
                for ntp in not_tenpai_players:
                    change = -(points_to_transfer // len(not_tenpai_players))
                    self.model.match.player_scores[ntp.name] += change
                    score_changes[ntp.name] = change

            ryuukyoku_hands = (
                self._ryuukyoku_hands_for_tenpai_players(tenpai_players)
                if tenpai_players
                else None
            )
            self._last_ryuukyoku_hands = ryuukyoku_hands
            self.view.display_ryuukyoku_result(
                ryuukyoku_type,
                tenpai_players,
                not_tenpai_players,
                score_changes,
                ryuukyoku_hands=ryuukyoku_hands,
            )

            oya_tenpai = AgariChecker(
                self.model.board.players_tehai[self.oya_player.name]
            ).is_tenpai()
            if oya_tenpai:
                self.model.match.renchan_count += 1
                self.view.display_action("親が聴牌のため連荘します。")
            else:
                self.model.match.renchan_count = 0
                self.oya_player = self.users_manager.get_next_player_from(
                    self.oya_player
                )
                self.view.display_action("親がノー聴のため親流れします。")

        if any(score < 0 for score in self.model.match.player_scores.values()):
            self.view.display_action(
                "点数がマイナスになったプレイヤーがいます。ゲームを終了します。"
            )
            self.model.match.game_running = False

        self._maybe_end_on_top30_sole()

        self.view.wait_for_enter(game_manager=self)

    def _end_game(self):
        self.view.display_action("ゲーム終了。")
        players = self.users_manager.get_players()
        order_index = {p.name: i for i, p in enumerate(players)}
        sorted_scores = sorted(
            self.model.match.player_scores.items(),
            key=lambda item: (-item[1], order_index.get(item[0], 0)),
        )
        self.view.display_final_ranking(sorted_scores, game_manager=self)

    def _initialize_scores(self):
        for player in self.users_manager.get_players():
            self.model.match.player_scores[player.name] = 25000

    def _ryuukyoku_hands_for_tenpai_players(
        self, tenpai_players
    ) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for p in tenpai_players:
            tehai = self.model.board.players_tehai[p.name]
            melds = p.melds or []
            _, closed = split_tsumo_from_hand(tehai, melds)
            out[p.name] = {
                "close_tiles": hais_to_strs(closed),
                "open_tiles": [hais_to_strs(m.tiles) for m in melds],
            }
        return out

    def _closed_hand_for_agari_display(self, player, is_tsumo: bool, win_tile=None):
        base = list(self.model.board.players_tehai.get(player.name, []))
        if is_tsumo:
            return base
        if win_tile is not None:
            return base + [win_tile]
        return base

    def _process_agari(self, player, is_tsumo, discarding_player, cost) -> dict:
        score_changes = {}
        honba = self.model.match.renchan_count
        honba_score = honba * 100
        honba_oya_score = honba * 300

        if is_tsumo:
            if player == self.oya_player:
                point_per_child = cost.get("main", 0)
                for p in self.users_manager.get_players():
                    if p != player:
                        self.model.match.player_scores[p.name] -= point_per_child
                        score_changes[p.name] = -point_per_child
                gain = point_per_child * 3
                self.model.match.player_scores[player.name] += gain
                score_changes[player.name] = gain
                for p in self.users_manager.get_players():
                    if p != player:
                        self.model.match.player_scores[p.name] -= honba_score
                        score_changes[p.name] = score_changes.get(p.name, 0) - honba_score
                self.model.match.player_scores[player.name] += honba_score * 3
                score_changes[player.name] = score_changes.get(player.name, 0) + honba_score * 3
            else:
                point_from_child = cost.get("main", 0)
                point_from_oya = cost.get("additional", 0)
                total_gain = 0
                for p in self.users_manager.get_players():
                    if p != player:
                        if p == self.oya_player:
                            self.model.match.player_scores[p.name] -= point_from_oya
                            score_changes[p.name] = -point_from_oya
                            total_gain += point_from_oya
                        else:
                            self.model.match.player_scores[p.name] -= point_from_child
                            score_changes[p.name] = -point_from_child
                            total_gain += point_from_child
                self.model.match.player_scores[player.name] += total_gain
                score_changes[player.name] = total_gain
                honba_total = honba_oya_score + honba_score * 2
                for p in self.users_manager.get_players():
                    if p != player:
                        h = honba_oya_score if p == self.oya_player else honba_score
                        self.model.match.player_scores[p.name] -= h
                        score_changes[p.name] = score_changes.get(p.name, 0) - h
                self.model.match.player_scores[player.name] += honba_total
                score_changes[player.name] = score_changes.get(player.name, 0) + honba_total
        else:
            ron_cost = cost.get("main", 0)
            if discarding_player:
                self.model.match.player_scores[discarding_player.name] -= ron_cost
                score_changes[discarding_player.name] = -ron_cost
                self.model.match.player_scores[discarding_player.name] -= honba_oya_score
                score_changes[discarding_player.name] = score_changes.get(discarding_player.name, 0) - honba_oya_score
                self.model.match.player_scores[player.name] += ron_cost + honba_oya_score
                score_changes[player.name] = ron_cost + honba_oya_score
            else:
                self.model.match.player_scores[player.name] += ron_cost
                score_changes[player.name] = ron_cost

        if self.model.match.riichi_deposit > 0:
            self.model.match.player_scores[player.name] += self.model.match.riichi_deposit
            score_changes[player.name] = score_changes.get(player.name, 0) + self.model.match.riichi_deposit
            self.model.match.riichi_deposit = 0

        return score_changes

    def _is_yakyuhai(self, hai: HAI) -> bool:
        if hai.color() in [HAIColor.WIND, HAIColor.DORAGON]:
            return True
        return hai in [HAI.M1, HAI.M9, HAI.P1, HAI.P9, HAI.S1, HAI.S9]

    def _check_nagashi_mangan(self) -> list:
        result = []
        for player in self.users_manager.get_players():
            kawa = self.model.board.players_kawa.get(player.name, [])
            if not kawa:
                continue
            if player.name in self.model.flags.players_with_called_discards:
                continue
            if all(self._is_yakyuhai(h) for h in kawa):
                result.append(player)
        return result

    def _process_nagashi_mangan(self, player) -> dict:
        score_changes = {}
        is_dealer = (player == self.oya_player)
        if is_dealer:
            for p in self.users_manager.get_players():
                if p != player:
                    self.model.match.player_scores[p.name] -= 4000
                    score_changes[p.name] = -4000
            self.model.match.player_scores[player.name] += 12000
            score_changes[player.name] = 12000
        else:
            total_gain = 0
            for p in self.users_manager.get_players():
                if p != player:
                    if p == self.oya_player:
                        self.model.match.player_scores[p.name] -= 4000
                        score_changes[p.name] = -4000
                        total_gain += 4000
                    else:
                        self.model.match.player_scores[p.name] -= 2000
                        score_changes[p.name] = -2000
                        total_gain += 2000
            self.model.match.player_scores[player.name] += total_gain
            score_changes[player.name] = total_gain
        return score_changes

    def _check_chombo(self, result, winner, is_tsumo, win_tile_ron):
        if result is None or not getattr(result, "yaku", None) or len(result.yaku) == 0:
            return True, "役なし"
        yaku_list = result.yaku
        yaku_names = [getattr(y, "name", str(y)) for y in yaku_list]
        if all(n in ("dora", "ドラ", "Dora") for n in yaku_names):
            return True, "ドラのみ"
        if has_open_furo(winner.melds):
            non_tsumo_dora = [n for n in yaku_names if n not in ("tsumo", "ツモ", "dora", "ドラ", "Tsumo", "Dora")]
            if not non_tsumo_dora:
                return True, "鳴いたのにツモのみ"
        if not is_tsumo and win_tile_ron is not None:
            kawa = self.model.board.players_kawa.get(winner.name, [])
            if win_tile_ron in kawa or any(t.value == win_tile_ron.value for t in kawa):
                return True, "自分の河にアガリ牌"
        return False, None

    def _process_chombo_penalty(self, chombo_player) -> dict:
        score_changes = {}
        if chombo_player == self.oya_player:
            for p in self.users_manager.get_players():
                if p != chombo_player:
                    self.model.match.player_scores[p.name] += 4000
                    score_changes[p.name] = 4000
            self.model.match.player_scores[chombo_player.name] -= 12000
            score_changes[chombo_player.name] = -12000
        else:
            for p in self.users_manager.get_players():
                if p != chombo_player:
                    if p == self.oya_player:
                        self.model.match.player_scores[p.name] += 4000
                        score_changes[p.name] = 4000
                    else:
                        self.model.match.player_scores[p.name] += 2000
                        score_changes[p.name] = 2000
            self.model.match.player_scores[chombo_player.name] -= 8000
            score_changes[chombo_player.name] = -8000
        return score_changes

    def _ura_dora_indicator_lists_for_riichi(self, player):
        if not getattr(player, "is_riichi", False):
            return [], []
        n = 1 + len(self.model.board.kan_dora_indicators)
        uras = self.model.board.dora_pair_ura
        return [uras[0]], [uras[i] for i in range(1, n)]

    def _clear_ura_dora_indicators(self):
        self.model.board.ura_dora_indicators = []
        self.model.board.kan_ura_dora_indicators = []

    def _set_ura_dora_for_displayed_agari(self, agari_player):
        self._clear_ura_dora_indicators()
        if agari_player is None or not agari_player.is_riichi:
            return
        ura, kan_ura = self._ura_dora_indicator_lists_for_riichi(agari_player)
        self.model.board.ura_dora_indicators = ura
        self.model.board.kan_ura_dora_indicators = kan_ura
        if ura or kan_ura:
            ura_str = " ".join(HaiPrintTable[h.value] for h in ura)
            kura_str = " ".join(HaiPrintTable[h.value] for h in kan_ura)

    def _check_agari(
        self,
        player,
        last_tile,
        is_tsumo,
        discarding_player=None,
        *,
        is_haitei: bool = False,
        is_houtei: bool = False,
        is_rinshan: bool = False,
        is_chankan: bool = False,
    ):
        hand_count = len(self.model.board.players_tehai[player.name])
        melds_count = len(player.melds)
        hand_sorted = sorted(self.model.board.players_tehai[player.name])
        hand_str = ", ".join([HaiPrintTable[h.value] for h in hand_sorted])
        hand_for_agari = list(self.model.board.players_tehai[player.name])
        if not is_tsumo:
            hand_for_agari = hand_for_agari + [last_tile]
        agari_checker = AgariChecker(hand_for_agari)
        agari_result = agari_checker.is_agari()
        if agari_result:
            hand_tiles = list(self.model.board.players_tehai[player.name])
            player_melds = player.melds
            all_14 = hand_tiles + flatten_tiles(player_melds)
            if len(all_14) == 13:
                all_14 = all_14 + [last_tile]
            if len(all_14) != 14:
                logger.warning(
                    f"Player {player.name} hand+meld count is {len(all_14)}, expected 14. Hand: {len(hand_tiles)}, Melds: {len(player_melds)}"
                )
                return False, None

            tiles_34_count = [0] * 34
            for tile in all_14:
                if 0 <= tile.value < 34:
                    tiles_34_count[tile.value] += 1
            tiles_136 = TilesConverter.to_136_array(tiles_34_count)

            win_tile_34 = last_tile.value
            win_tile_136 = next(
                (t for t in tiles_136 if t // 4 == win_tile_34), win_tile_34 * 4
            )

            melds_136 = []
            for fm in player_melds:
                tiles = fm.tiles
                meld_34 = [0] * 34
                for t in tiles:
                    if 0 <= t.value < 34:
                        meld_34[t.value] += 1
                meld_tiles_136 = TilesConverter.to_136_array(meld_34)
                if len(tiles) == 4:
                    meld_type = Meld.KAN
                elif len(tiles) == 3 and len(set(t.value for t in tiles)) == 1:
                    meld_type = Meld.PON
                else:
                    meld_type = Meld.CHI
                melds_136.append(
                    Meld(
                        meld_type=meld_type,
                        tiles=meld_tiles_136,
                        opened=fm.is_open,
                    )
                )


            players = self.users_manager.get_players()
            seat_hai = dealer_relative_seat_hai(players, self.oya_player, player)
            rw_hai = round_wind_hai(self.model.match.current_round)
            is_ippatsu = bool(
                getattr(player, "ippatsu_pending", False) and player.is_riichi
            )
            is_daburu_riichi = bool(
                getattr(player, "double_riichi_declaration", False)
                and player.is_riichi
            )
            config = HandConfig(
                is_tsumo=is_tsumo,
                is_riichi=player.is_riichi,
                is_ippatsu=is_ippatsu,
                is_daburu_riichi=is_daburu_riichi,
                is_haitei=is_haitei,
                is_houtei=is_houtei,
                is_rinshan=is_rinshan,
                is_chankan=is_chankan,
                player_wind=seat_hai.value,
                round_wind=rw_hai.value,
            )
            calculator = mahjong.hand_calculating.hand.HandCalculator()
            all_dora_indicators = list(self.model.board.dora_indicators) + list(
                self.model.board.kan_dora_indicators
            )
            if player.is_riichi:
                n_ura = 1 + len(self.model.board.kan_dora_indicators)
                all_dora_indicators.extend(
                    self.model.board.dora_pair_ura[i] for i in range(n_ura)
                )
            dora_136 = [t.value * 4 for t in all_dora_indicators]

            result = calculator.estimate_hand_value(
                tiles_136,
                win_tile_136,
                melds=melds_136,
                dora_indicators=dora_136,
                config=config,
            )

            if isinstance(getattr(result, "error", None), str):
                logger.warning(
                    f"Agari calculation error for {player.name}: {result.error}"
                )
                return False, None
            if result.yaku:
                yaku_names = ", ".join([y.name for y in result.yaku])
                return True, result
            else:
                logger.warning(
                    f"WARNING: {player.name} has agari shape but no yaku. Hand: {hand_str}, Melds: {melds_count}, Hand count: {hand_count}"
                )
                logger.warning(
                    f"WARNING: Hand values: {[h.value for h in hand_sorted]}, Last tile: {last_tile.value}"
                )
        else:
            pass
        return False, None

    def _check_possible_calls(self, player, discarded_tile, discarding_player):
        possible_calls = []
        player_hand = self.model.board.players_tehai[player.name]

        if player.is_riichi:
            return possible_calls

        if sum(1 for t in player_hand if t.value == discarded_tile.value) >= 2:
            pon_tiles = [t for t in player_hand if t.value == discarded_tile.value][:2]
            pon_tiles.append(discarded_tile)
            possible_calls.append(
                {"type": "ポン", "tile": discarded_tile, "tiles": pon_tiles}
            )

        if self.users_manager.get_kamicha_of(player) == discarding_player:
            if discarded_tile.color() in [
                HAIColor.CHAR,
                HAIColor.BAMBOO,
                HAIColor.CIRCLES,
            ]:
                for i in range(-2, 1):
                    required_tiles_values = [
                        discarded_tile.value + i,
                        discarded_tile.value + i + 1,
                        discarded_tile.value + i + 2,
                    ]
                    if all(
                        HaiUtil.is_valid_hai_value(v)
                        and HaiUtil.get_hai_color(v) == discarded_tile.color()
                        for v in required_tiles_values
                    ):
                        temp_hand = list(player_hand)
                        can_chi = True
                        chi_tiles = []
                        for val in required_tiles_values:
                            if val == discarded_tile.value:
                                chi_tiles.append(discarded_tile)
                                continue
                            found = False
                            for j, hai_in_hand in enumerate(temp_hand):
                                if hai_in_hand.value == val:
                                    chi_tiles.append(temp_hand.pop(j))
                                    found = True
                                    break
                            if not found:
                                can_chi = False
                                break
                        if can_chi and len(chi_tiles) == 3 and HaiUtil.is_straight(chi_tiles):
                            possible_calls.append(
                                {
                                    "type": "チー",
                                    "tile": discarded_tile,
                                    "tiles": chi_tiles,
                                }
                            )

        if sum(1 for t in player_hand if t.value == discarded_tile.value) >= 3:
            possible_calls.append(
                {
                    "type": "大明槓",
                    "tile": discarded_tile,
                    "tiles": [
                        discarded_tile,
                        discarded_tile,
                        discarded_tile,
                        discarded_tile,
                    ],
                }
            )

        return possible_calls

    def _execute_call(
        self, calling_player, selected_call, discarded_tile_value, discarding_player
    ):
        call_type = selected_call.get("type")
        call_tiles = selected_call.get("tiles")
        call_seq = self._next_call_turn_seq()
        called_from_user = discarding_player.name if discarding_player else None
        called_from_index = None
        if discarded_tile_value is not None and discarding_player is not None:
            kawa = self.model.board.players_kawa.get(discarding_player.name, [])
            if kawa:
                called_from_index = len(kawa) - 1
        called_tile = HAI(discarded_tile_value) if discarded_tile_value is not None else None
        called_tile_pos = self._called_tile_position(
            call_type, call_tiles, discarded_tile_value
        )
        call_type_key = self._call_type_key(call_type)

        self.view.display_action(f">> {calling_player.name} が {call_type} しました。")


        hand = self.model.board.players_tehai[calling_player.name]
        if call_type == "ポン":
            tile_val = selected_call.get("tile").value
            self.model.board.players_tehai[calling_player.name] = HaiUtil.remove_hais(
                hand, [HAI(tile_val), HAI(tile_val)]
            )
        elif call_type == "チー":
            tiles_to_remove = [
                t for t in selected_call.get("tiles") if t.value != discarded_tile_value
            ]
            self.model.board.players_tehai[calling_player.name] = HaiUtil.remove_hais(
                hand, tiles_to_remove
            )
        elif call_type == "大明槓":
            tile_val = selected_call.get("tile").value
            self.model.board.players_tehai[calling_player.name] = HaiUtil.remove_hais(
                hand, [HAI(tile_val), HAI(tile_val), HAI(tile_val)]
            )


        if call_type == "暗槓":
            tile_val = selected_call.get("tile").value
            self.model.board.players_tehai[calling_player.name] = HaiUtil.remove_hais(
                self.model.board.players_tehai[calling_player.name],
                [HAI(tile_val), HAI(tile_val), HAI(tile_val), HAI(tile_val)],
            )
            calling_player.melds.append(
                FuroMeld(
                    self_tiles=list(call_tiles),
                    called_tile=None,
                    called_from_user=None,
                    called_from_index=None,
                    call_type=call_type_key,
                    called_tile_position=None,
                    call_turn_seq=call_seq,
                    is_open=False,
                )
            )
        elif call_type == "加槓":
            tile_val = selected_call.get("tile").value
            self.model.board.players_tehai[calling_player.name] = HaiUtil.remove_hais(
                self.model.board.players_tehai[calling_player.name], [HAI(tile_val)]
            )
            for fm in calling_player.melds:
                mt = fm.tiles
                if (
                    len(mt) == 3
                    and HaiUtil.is_triplets(mt)
                    and mt[0].value == selected_call.get("tile").value
                ):
                    fm.self_tiles.append(selected_call.get("tile"))
                    fm.call_type = call_type_key
                    fm.call_turn_seq = call_seq
                    fm._sync_tiles()
                    break
            self._clear_ippatsu_all_players()

            kaan_tile = selected_call.get("tile")
            for other_player in self.users_manager.get_players():
                if other_player == calling_player:
                    continue
                if other_player.name not in self.model.board.players_tehai:
                    continue
                is_agari, agari_result = self._check_agari(
                    other_player,
                    kaan_tile,
                    is_tsumo=False,
                    discarding_player=calling_player,
                    is_chankan=True,
                )
                if is_agari:
                    excluded_reason = self._exclude_ron_candidate_reason(
                        other_player, agari_result, kaan_tile
                    )
                    if excluded_reason is not None:
                        continue
                if is_agari and other_player.select_chankaan(kaan_tile, self.view):
                    self.view.display_action(
                        f"{other_player.name} が槍槓でロンしました！"
                    )
                    score_changes = self._process_agari(
                        other_player, False, calling_player, agari_result.cost
                    )
                    self._set_ura_dora_for_displayed_agari(other_player)
                    self.view.display_agari_result(
                        other_player.name, agari_result, score_changes=score_changes, is_tsumo=False,
                        close_tiles=self._closed_hand_for_agari_display(
                            other_player, is_tsumo=False, win_tile=kaan_tile
                        ),
                        open_tiles=meld_rows_as_hais(other_player.melds),
                        dora=list(self.model.board.dora_indicators),
                        kan_dora=list(self.model.board.kan_dora_indicators),
                        ura_dora=list(self.model.board.ura_dora_indicators),
                        kan_ura_dora=list(self.model.board.kan_ura_dora_indicators),
                    )
                    if other_player == self.oya_player:
                        self.model.match.renchan_count += 1
                    else:
                        self.model.match.renchan_count = 0
                        self.oya_player = self.users_manager.get_next_player_from(
                            self.oya_player
                        )
                    if any(score < 0 for score in self.model.match.player_scores.values()):
                        self.model.match.game_running = False
                    self.view.wait_for_enter(game_manager=self)
                    self.model.flags.round_ended_internally = True
                    return
                elif is_agari:
                    other_player.furiten_ron_pass_values.add(kaan_tile.value)
        else:
            self._invalidate_daburu_riichi_on_open_meld()
            self_tiles = []
            removed_called = False
            for t in call_tiles:
                if (
                    not removed_called
                    and discarded_tile_value is not None
                    and t.value == discarded_tile_value
                ):
                    removed_called = True
                    continue
                self_tiles.append(t)
            calling_player.melds.append(
                FuroMeld(
                    self_tiles=list(self_tiles),
                    called_tile=called_tile,
                    called_from_user=called_from_user,
                    called_from_index=called_from_index,
                    call_type=call_type_key,
                    called_tile_position=called_tile_pos,
                    call_turn_seq=call_seq,
                    is_open=True,
                )
            )
            if call_type == "ポン":
                pass
            elif call_type == "チー":
                pass
            elif call_type == "大明槓":
                pass

        if discarded_tile_value is not None and discarding_player:
            self.model.flags.players_with_called_discards.add(discarding_player.name)

        if "槓" in call_type:
            self._clear_ippatsu_all_players()
            rinshan_tile = self.model.board.rinshan_supply.pop(0)
            self.model.board.players_tehai[calling_player.name].append(rinshan_tile)
            self._clear_furiten_ron_pass_on_draw(calling_player)
            self.model.flags.supplement_draw_tile = rinshan_tile
            self.view.display_action(
                f"{calling_player.name} が嶺上牌をツモりました。"
            )

            kan_idx = 1 + len(self.model.board.kan_dora_indicators)
            kan_dora_indicator = self.model.board.dora_pair_face[kan_idx]
            self.model.board.kan_dora_indicators.append(kan_dora_indicator)
            self.view.display_action(
                f"槓ドラ表示牌: {HaiPrintTable[kan_dora_indicator.value]}"
            )

            if is_four_kan_suukan_ryuukyoku(self.users_manager.get_players()):
                self.view.display_action("四槓算了により流局しました。")
                self._end_round(None, False, None, is_four_quads_draw=True)
                self.model.flags.round_ended_internally = True
                return

        self.users_manager.set_current_player(calling_player)
        self.model.turn.game_state = GameState.PLAYER_TURN_DISCARD_AFTER_CALL

    def _handle_after_discard(
        self, current_player, discard_tile
    ) -> _AfterDiscardOutcome:
        if len(self.model.flags.riichi_declared_players) == 4:
            self.view.display_action("四家立直により流局しました。")
            self._end_round(
                agari_player=None,
                is_tsumo=False,
                discarding_player=None,
                is_four_riichi_draw=True,
            )
            return _AfterDiscardOutcome("end_round")

        agari_player = None
        discarding_player_for_ron = None
        agari_result_for_ron = None
        win_tile_ron = None

        ron_candidates = []
        is_houtei_ron = (
            self.model.flags.houtei_candidate_discarder_name is not None
            and self.model.flags.houtei_candidate_discarder_name == current_player.name
        )
        for player in self.users_manager.get_players():
            if player != current_player:
                is_agari, res = self._check_agari(
                    player,
                    discard_tile,
                    is_tsumo=False,
                    discarding_player=current_player,
                    is_houtei=is_houtei_ron,
                )
                if is_agari:
                    excluded_reason = self._exclude_ron_candidate_reason(
                        player, res, discard_tile
                    )
                    if excluded_reason is not None:
                        continue
                    ron_candidates.append((player, res))

        if len(ron_candidates) == 3:
            self.view.display_action("三家和により流局しました。")
            self._end_round(
                agari_player=None,
                is_tsumo=False,
                discarding_player=None,
                is_triple_ron_draw=True,
            )
            return _AfterDiscardOutcome("end_round")
        if len(ron_candidates) == 2:
            players = self.users_manager.get_players()
            loser_index = players.index(current_player)
            min_distance = len(players) + 1
            selected_player, selected_result = None, None
            for ron_player, res in ron_candidates:
                ron_index = players.index(ron_player)
                if ron_index > loser_index:
                    distance = ron_index - loser_index
                else:
                    distance = len(players) - loser_index + ron_index
                if distance < min_distance:
                    min_distance = distance
                    selected_player, selected_result = ron_player, res
            if selected_player:
                self.view.display_game_state(self)
            if selected_player and selected_player.select_agari(
                self.view, is_tsumo=False
            ):
                agari_player = selected_player
                discarding_player_for_ron = current_player
                agari_result_for_ron = selected_result
                win_tile_ron = discard_tile
            elif selected_player:
                selected_player.furiten_ron_pass_values.add(discard_tile.value)
                self.view.display_action(
                    f"{selected_player.name} はロンアガリを見送りました。"
                )
        elif len(ron_candidates) == 1:
            ron_player, res = ron_candidates[0]
            self.view.display_game_state(self)
            if ron_player.select_agari(self.view, is_tsumo=False):
                agari_player = ron_player
                discarding_player_for_ron = current_player
                agari_result_for_ron = res
                win_tile_ron = discard_tile
            else:
                self.view.display_action(
                    f"{ron_player.name} はロンアガリを見送りました。"
                )
                ron_player.furiten_ron_pass_values.add(discard_tile.value)

        if agari_player:
            return _AfterDiscardOutcome(
                "ron_break",
                agari_player=agari_player,
                discarding_player_for_ron=discarding_player_for_ron,
                agari_result_for_ron=agari_result_for_ron,
                win_tile_ron=win_tile_ron,
            )

        return self._continue_after_discard_without_ron(current_player, discard_tile)

    def _continue_after_discard_without_ron(
        self, current_player, discard_tile
    ) -> "_AfterDiscardOutcome":
        possible_call_made = False
        for player in self.users_manager.get_players():
            if player != current_player:
                possible_calls = self._check_possible_calls(
                    player, discard_tile, current_player
                )
                if possible_calls:
                    melds = player.melds
                    table_public = TablePublicInfo.from_game_manager(self, player)
                    self.view.display_game_state(self)
                    selected_call = player.select_call(
                        possible_calls,
                        self.model.board.players_tehai[player.name],
                        self.view,
                        melds,
                        table_public,
                    )
                    if selected_call:
                        self._execute_call(
                            player,
                            selected_call,
                            discard_tile.value,
                            current_player,
                        )
                        possible_call_made = True
                        break

        if possible_call_made:
            return _AfterDiscardOutcome("call_continue")

        kawa_lens = [
            len(self.model.board.players_kawa[p.name])
            for p in self.users_manager.get_players()
        ]
        if min(kawa_lens) == 1 and max(kawa_lens) == 1:
            first_discards = [
                self.model.board.players_kawa[p.name][0]
                for p in self.users_manager.get_players()
            ]
            if all(h.color() == HAIColor.WIND for h in first_discards) and all(
                h.value == first_discards[0].value for h in first_discards
            ):
                self.view.display_action("四風子連打により流局しました。")
                self._end_round(
                    agari_player=None,
                    is_tsumo=False,
                    discarding_player=None,
                    is_four_winds_draw=True,
                )
                return _AfterDiscardOutcome("end_round")

        self.users_manager.next_player()
        return _AfterDiscardOutcome("next_player")

    def _run_active_round_loop(self):
        agari_player = None
        discarding_player_for_ron = None
        is_tsumo_agari = False
        agari_result_for_ron = None
        win_tile_ron = None
        while (
            len(self.model.board.live_wall) > 0
            or self.model.turn.game_state == GameState.PLAYER_TURN_DISCARD_AFTER_CALL
        ):
            if self.model.flags.round_ended_internally:
                return None
            self.view.display_game_state(self)
            current_player = self.users_manager.get_current_player()

            drawn_tile = None
            is_agari = False
            agari_result = None
            skip_wall_draw = (
                self.model.turn.game_state
                == GameState.PLAYER_TURN_DISCARD_AFTER_CALL
            )
            if not skip_wall_draw:
                wall_len_before = len(self.model.board.live_wall)
                drawn_tile = self.model.board.live_wall.pop(0)
                is_haitei_tsumo = wall_len_before == 1
                if is_haitei_tsumo:
                    self.model.flags.houtei_candidate_discarder_name = current_player.name
                self.model.board.players_tehai[current_player.name].append(drawn_tile)
                self._clear_furiten_ron_pass_on_draw(current_player)
                self.view.display_game_state(self)
                self.view.display_action(
                    f"{current_player.name} が山牌からツモりました。"
                )

                is_first_draw = len(self.model.board.players_kawa[current_player.name]) == 0
                no_one_has_called = not any(
                    has_open_furo(p.melds) for p in self.users_manager.get_players()
                )
                if (
                    is_first_draw
                    and no_one_has_called
                    and AgariChecker.is_nine_gates_draw(
                        self.model.board.players_tehai[current_player.name]
                    )
                ):
                    if current_player.select_kyuushu(
                        self.model.board.players_tehai[current_player.name], self.view
                    ):
                        self.view.display_action(
                            f"{current_player.name} が九種九牌を宣言しました。流局です。"
                        )
                        self._end_round(None, False, None, is_kyushukyuhai=True)
                        return None
                    else:
                        self.view.display_action(
                            f"{current_player.name} は九種九牌の宣言を見送りました。"
                        )

                is_agari, agari_result = self._check_agari(
                    current_player,
                    drawn_tile,
                    is_tsumo=True,
                    is_haitei=is_haitei_tsumo,
                    is_rinshan=False,
                )
                if is_agari:
                    if current_player.select_agari(self.view, is_tsumo=True):
                        agari_player = current_player
                        is_tsumo_agari = True
                        if is_haitei_tsumo:
                            self.model.flags.houtei_candidate_discarder_name = None
                        self._end_round(
                            agari_player, is_tsumo_agari, None, result=agari_result
                        )
                        return None
                    else:
                        self.view.display_action(
                            f"{current_player.name} はツモアガリを見送りました。"
                        )
                        is_agari = False
                if current_player.ippatsu_pending and not is_agari:
                    current_player.ippatsu_pending = False

            if skip_wall_draw:
                self.model.turn.game_state = GameState.PLAYER_TURN_DRAW
            if drawn_tile is None and self.model.flags.supplement_draw_tile is not None:
                drawn_tile = self.model.flags.supplement_draw_tile
                self.model.flags.supplement_draw_tile = None
            if skip_wall_draw and drawn_tile is not None:
                is_agari, agari_result = self._check_agari(
                    current_player,
                    drawn_tile,
                    is_tsumo=True,
                    is_haitei=False,
                    is_rinshan=True,
                )
                if is_agari:
                    if current_player.select_agari(self.view, is_tsumo=True):
                        agari_player = current_player
                        is_tsumo_agari = True
                        self._end_round(
                            agari_player, is_tsumo_agari, None, result=agari_result
                        )
                        return None
                    self.view.display_action(
                        f"{current_player.name} はツモアガリを見送りました。"
                    )
                    is_agari = False

            hand_14 = self.model.board.players_tehai[current_player.name]
            riichi_infos = self._get_tenpai_discard_infos(hand_14, current_player.melds)
            riichi_discards = [info["discard"] for info in riichi_infos]
            riichi_wait_values = [info["wait_values"] for info in riichi_infos]
            can_riichi = len(riichi_discards) > 0
            has_drawn_tile = drawn_tile is not None
            is_menzen_for_riichi = current_player.is_menzen_for_riichi()
            if riichi_infos:
                detail_parts = []
                for info in riichi_infos:
                    discard = info["discard"]
                    waits = info.get("wait_values") or []
                    waits_str = " ".join(HaiPrintTable[w] for w in waits) if waits else "(なし)"
                    detail_parts.append(
                        f"{HaiPrintTable[discard.value]}=>[{waits_str}]"
                    )
            else:
                pass

            if not (has_drawn_tile and (not current_player.is_riichi) and is_menzen_for_riichi and can_riichi):
                reasons = []
                if not has_drawn_tile:
                    reasons.append("no_drawn_tile")
                if current_player.is_riichi:
                    reasons.append("already_riichi")
                if not is_menzen_for_riichi:
                    reasons.append("not_menzen")
                if not can_riichi:
                    reasons.append("no_tenpai_discard")
            if (
                has_drawn_tile
                and not current_player.is_riichi
                and is_menzen_for_riichi
                and can_riichi
            ):
                melds = current_player.melds
                riichi_discard = current_player.select_riichi(
                    self.model.board.players_tehai[current_player.name],
                    self.view,
                    melds,
                    riichi_discards,
                    riichi_wait_values,
                )
                if riichi_discard is not None:
                    self.view.display_action(
                        f"{current_player.name} がリーチを宣言しました！"
                    )
                    self.model.match.player_scores[current_player.name] -= 1000
                    self.model.match.riichi_deposit += 1000
                    current_player.is_riichi = True
                    current_player.ippatsu_pending = True
                    if self.model.flags.daburu_riichi_window:
                        current_player.double_riichi_declaration = True
                    self.model.flags.riichi_declared_players.add(current_player.name)
                    self.view.display_game_state(self)

                    discard_tile = riichi_discard
                    hand = self.model.board.players_tehai[current_player.name]
                    for i, tile_in_hand in enumerate(hand):
                        if tile_in_hand.value == discard_tile.value:
                            del hand[i]
                            break
                    self.model.board.players_kawa[current_player.name].append(discard_tile)
                    current_player.riichi_tile = discard_tile
                    current_player.riichi_kawa_index = (
                        len(self.model.board.players_kawa[current_player.name]) - 1
                    )
                    current_player.riichi_game_index = self.model.match.game_index
                    self._note_discard_for_first_jun()
                    self._clear_houtei_candidate_after_discard(current_player.name)
                    self.view.display_action(
                        f"{current_player.name} は {HaiPrintTable[discard_tile.value]} を捨てました。"
                    )

                    if len(self.model.flags.riichi_declared_players) == 4:
                        self.view.display_action("四家立直により流局しました。")
                        self._end_round(
                            agari_player=None,
                            is_tsumo=False,
                            discarding_player=None,
                            is_four_riichi_draw=True,
                        )
                        return None

                    outcome = self._handle_after_discard(current_player, discard_tile)
                    if outcome.action == "end_round":
                        return None
                    if outcome.action == "ron_break":
                        agari_player = outcome.agari_player
                        discarding_player_for_ron = outcome.discarding_player_for_ron
                        agari_result_for_ron = outcome.agari_result_for_ron
                        win_tile_ron = outcome.win_tile_ron
                        break
                    if outcome.action == "call_continue":
                        continue
                    continue

            if current_player.is_riichi:
                if not is_agari:
                    discard_tile = drawn_tile
                    hand = self.model.board.players_tehai[current_player.name]
                    for i, tile_in_hand in enumerate(hand):
                        if tile_in_hand.value == discard_tile.value:
                            del hand[i]
                            break
                    self.model.board.players_kawa[current_player.name].append(discard_tile)
                    self._note_discard_for_first_jun()
                    self._clear_houtei_candidate_after_discard(current_player.name)
                    self.view.display_action(
                        f"{current_player.name} は {HaiPrintTable[discard_tile.value]} を捨てました。"
                    )
                    outcome = self._handle_after_discard(current_player, discard_tile)
                    if outcome.action == "end_round":
                        return None
                    if outcome.action == "ron_break":
                        agari_player = outcome.agari_player
                        discarding_player_for_ron = outcome.discarding_player_for_ron
                        agari_result_for_ron = outcome.agari_result_for_ron
                        win_tile_ron = outcome.win_tile_ron
                        break
                    if outcome.action == "call_continue":
                        continue
                    continue

            possible_kans = self._collect_possible_kans(current_player)

            if possible_kans:
                selected_kan = current_player.select_kan(possible_kans, self.view)
                if selected_kan:
                    self._execute_call(
                        current_player, selected_kan, None, None
                    )
                    continue

            melds = current_player.melds
            table_public = TablePublicInfo.from_game_manager(self, current_player)
            has_drawn_tile = drawn_tile is not None
            discard_tile = current_player.select_discard_tile(
                self.model.board.players_tehai[current_player.name],
                self.view,
                melds,
                table_public,
                has_drawn_tile=has_drawn_tile,
            )
            hand = self.model.board.players_tehai[current_player.name]
            for i, tile_in_hand in enumerate(hand):
                if tile_in_hand.value == discard_tile.value:
                    del hand[i]
                    break
            self.model.board.players_kawa[current_player.name].append(discard_tile)
            self._note_discard_for_first_jun()
            self._clear_houtei_candidate_after_discard(current_player.name)
            self.view.display_action(
                f"{current_player.name} は {HaiPrintTable[discard_tile.value]} を捨てました。"
            )

            outcome = self._handle_after_discard(current_player, discard_tile)
            if outcome.action == "end_round":
                return None
            if outcome.action == "ron_break":
                agari_player = outcome.agari_player
                discarding_player_for_ron = outcome.discarding_player_for_ron
                agari_result_for_ron = outcome.agari_result_for_ron
                win_tile_ron = outcome.win_tile_ron
                break
            if outcome.action == "call_continue":
                continue

        return (
            agari_player,
            discarding_player_for_ron,
            is_tsumo_agari,
            agari_result_for_ron,
            win_tile_ron,
        )

    def _collect_possible_kans(self, player) -> list:
        possible_kans: list = []
        if player.is_riichi:
            return possible_kans
        hand = self.model.board.players_tehai[player.name]
        for hai_value in set(h.value for h in hand):
            if hand.count(HAI(hai_value)) == 4:
                possible_kans.append(
                    {"type": "暗槓", "tile": HAI(hai_value), "tiles": [HAI(hai_value)] * 4}
                )
        for fm in player.melds:
            mt = fm.tiles
            if len(mt) == 3 and HaiUtil.is_triplets(mt):
                pon_tile_value = mt[0].value
                if hand.count(HAI(pon_tile_value)) >= 1:
                    kan_tiles = list(mt) + [HAI(pon_tile_value)]
                    possible_kans.append(
                        {"type": "加槓", "tile": HAI(pon_tile_value), "tiles": kan_tiles}
                    )
        return possible_kans
