from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING
from core.MjHai import HAI
from core.seat_wind import dealer_relative_seat_hai, round_wind_hai

if TYPE_CHECKING:
    from managers.game_manager import GameManager


def hai_to_str(hai: HAI) -> str:
    return hai.name


def str_to_hai(s: str) -> HAI:
    return HAI[s]


def hais_to_strs(hais: List[HAI]) -> List[str]:
    return [hai_to_str(h) for h in hais]


def meld_meta_to_dict(meld) -> Dict[str, Any]:
    return {
        "self_tiles": hais_to_strs(getattr(meld, "self_tiles", []) or []),
        "called_tile": (
            hai_to_str(meld.called_tile) if getattr(meld, "called_tile", None) is not None else None
        ),
        "called_from_user": getattr(meld, "called_from_user", None),
        "called_from_index": getattr(meld, "called_from_index", None),
        "call_type": getattr(meld, "call_type", None),
        "called_tile_position": getattr(meld, "called_tile_position", None),
        "call_turn_seq": getattr(meld, "call_turn_seq", None),
    }


def riichi_meta_to_dict(player) -> Optional[Dict[str, Any]]:
    if not player or not getattr(player, "is_riichi", False):
        return None
    tile = getattr(player, "riichi_tile", None)
    return {
        "tile": hai_to_str(tile) if tile is not None else None,
        "kawa_index": getattr(player, "riichi_kawa_index", None),
        "game_index": getattr(player, "riichi_game_index", None),
    }


def display_hand_hais_from_tile_strings(
    take_tile: Optional[str], tiles: List[str]
) -> List[HAI]:
    h = [str_to_hai(s) for s in tiles]
    if take_tile:
        h.append(str_to_hai(take_tile))
    return h


def split_tsumo_from_hand(
    hand: List[HAI],
    melds: Optional[List],
    *,
    has_tsumo: Optional[bool] = None,
) -> Tuple[Optional[HAI], List[HAI]]:
    if has_tsumo is False:
        return None, sorted(hand, key=lambda x: x.value)
    if has_tsumo is True:
        if not hand:
            return None, []
        return hand[-1], sorted(hand[:-1], key=lambda x: x.value)
    num_melds = len(melds) if melds else 0
    if hand and len(hand) == 14 - 3 * num_melds:
        return hand[-1], sorted(hand[:-1], key=lambda x: x.value)
    return None, sorted(hand, key=lambda x: x.value)


def infer_has_tsumo_for_display(gm: "GameManager", player_name: str) -> Optional[bool]:
    from managers.state_manager import GameState

    current_player = gm.users_manager.get_current_player()
    if current_player is None or current_player.name != player_name:
        return None
    if gm.model.turn.game_state != GameState.PLAYER_TURN_DISCARD_AFTER_CALL:
        return None
    if gm.model.flags.supplement_draw_tile is None:
        return False
    return True


def serialize_display_event(gm: "GameManager", web_player_name: str) -> dict:
    round_wind = round_wind_hai(gm.model.match.current_round)

    players_list = gm.users_manager.get_players()
    current_player = gm.users_manager.get_current_player()

    me_hand = gm.model.board.players_tehai.get(web_player_name, [])
    me_player = next((p for p in players_list if p.name == web_player_name), None)
    me_melds = me_player.melds if me_player else []
    me_score = gm.model.match.player_scores.get(web_player_name, 0)
    me_kawa = gm.model.board.players_kawa.get(web_player_name, [])

    has_tsumo = infer_has_tsumo_for_display(gm, web_player_name)
    tsumo_hai, closed_for_display = split_tsumo_from_hand(
        me_hand, me_melds, has_tsumo=has_tsumo
    )
    me_data = {
        "user_id": web_player_name,
        "seat": hai_to_str(
            dealer_relative_seat_hai(players_list, gm.oya_player, me_player)
        )
        if me_player
        else hai_to_str(HAI.WE),
        "close_tiles": hais_to_strs(closed_for_display),
        "take_tsumo": hai_to_str(tsumo_hai) if tsumo_hai is not None else None,
        "open_tiles": [hais_to_strs(m.tiles) for m in me_melds],
        "open_tiles_meta": [meld_meta_to_dict(m) for m in me_melds],
        "kawa": hais_to_strs(me_kawa),
        "score": me_score,
        "is_riichi": me_player.is_riichi if me_player else False,
        "riichi_meta": riichi_meta_to_dict(me_player),
        "active": (current_player.name == web_player_name) if current_player else False,
    }

    users_data = []
    for p in players_list:
        if p.name == web_player_name:
            continue
        p_hand = gm.model.board.players_tehai.get(p.name, [])
        p_melds = p.melds
        p_score = gm.model.match.player_scores.get(p.name, 0)
        p_kawa = gm.model.board.players_kawa.get(p.name, [])
        users_data.append({
            "user_id": p.name,
            "seat": hai_to_str(
                dealer_relative_seat_hai(players_list, gm.oya_player, p)
            ),
            "close_tiles_count": len(p_hand),
            "open_tiles": [hais_to_strs(m.tiles) for m in p_melds],
            "open_tiles_meta": [meld_meta_to_dict(m) for m in p_melds],
            "kawa": hais_to_strs(p_kawa),
            "score": p_score,
            "is_riichi": p.is_riichi,
            "riichi_meta": riichi_meta_to_dict(p),
            "active": (current_player.name == p.name) if current_player else False,
        })

    ryuu_hands = getattr(gm, "_last_ryuukyoku_hands", None)
    out: Dict[str, Any] = {
        "rest": max(0, len(gm.model.board.live_wall)),
        "dora": hais_to_strs(gm.model.board.dora_indicators),
        "kan_dora": hais_to_strs(gm.model.board.kan_dora_indicators),
        "ura_dora": hais_to_strs(gm.model.board.ura_dora_indicators),
        "kan_ura_dora": hais_to_strs(gm.model.board.kan_ura_dora_indicators),
        "wind": hai_to_str(round_wind),
        "current_round": gm.model.match.current_round,
        "game_index": gm.model.match.game_index,
        "honba": gm.model.match.renchan_count,
        "riichi_deposit": gm.model.match.riichi_deposit,
        "me": me_data,
        "users": users_data,
    }
    if ryuu_hands is not None:
        out["ryuukyoku_hands"] = dict(ryuu_hands)
    return out


def serialize_agari_result(
    player_name: str,
    result,
    score_changes: dict,
    is_nagashi: bool = False,
    close_tiles: Optional[List[HAI]] = None,
    open_tiles: Optional[List[List[HAI]]] = None,
    dora: Optional[List[HAI]] = None,
    kan_dora: Optional[List[HAI]] = None,
    ura_dora: Optional[List[HAI]] = None,
    kan_ura_dora: Optional[List[HAI]] = None,
) -> dict:
    yaku_names = [y.name for y in result.yaku] if result and result.yaku else []
    is_tsumo = getattr(result, "is_tsumo", False)
    han = getattr(result, "han", 0)
    fu = getattr(result, "fu", 0)

    return {
        "player": player_name,
        "yaku": yaku_names,
        "han": han,
        "fu": fu,
        "is_tsumo": is_tsumo,
        "score_changes": score_changes,
        "is_nagashi": is_nagashi,
        "close_tiles": hais_to_strs(sorted(close_tiles, key=lambda x: x.value)) if close_tiles else [],
        "open_tiles": [hais_to_strs(meld) for meld in open_tiles] if open_tiles else [],
        "dora": hais_to_strs(dora) if dora else [],
        "kan_dora": hais_to_strs(kan_dora) if kan_dora else [],
        "ura_dora": hais_to_strs(ura_dora) if ura_dora else [],
        "kan_ura_dora": hais_to_strs(kan_ura_dora) if kan_ura_dora else [],
    }


def serialize_nagashi_mangan(
    player_name: str,
    score_changes: dict,
    dora: Optional[List[HAI]] = None,
    kan_dora: Optional[List[HAI]] = None,
) -> dict:
    return {
        "player": player_name,
        "yaku": ["流し満貫"],
        "han": 5,
        "fu": 0,
        "is_tsumo": True,
        "score_changes": score_changes,
        "is_nagashi": True,
        "dora": hais_to_strs(dora) if dora else [],
        "kan_dora": hais_to_strs(kan_dora) if kan_dora else [],
        "ura_dora": [],
        "kan_ura_dora": [],
    }


def serialize_ryuukyoku_result(
    ryuukyoku_type: str,
    tenpai_players: list,
    score_changes: dict,
    ryuukyoku_hands: Optional[Dict[str, Any]] = None,
) -> dict:
    out: Dict[str, Any] = {
        "reason": ryuukyoku_type,
        "tenpai_players": [p.name for p in tenpai_players],
        "score_changes": score_changes,
    }
    if ryuukyoku_hands is not None:
        out["ryuukyoku_hands"] = dict(ryuukyoku_hands)
    return out


def serialize_game_end(sorted_scores: list) -> dict:
    ranking = [
        {"rank": i + 1, "player": name, "score": score}
        for i, (name, score) in enumerate(sorted_scores)
    ]
    return {"ranking": ranking}


def consolidate_round_end_buffer(parts: List[Dict[str, Any]]) -> dict:
    if not parts:
        return {"outcome": "unknown", "score_changes": {}}

    if len(parts) == 1:
        p = parts[0]
        kind = p["kind"]
        if kind == "ryuukyoku":
            r: Dict[str, Any] = {
                "outcome": "ryuukyoku",
                "reason": p["reason"],
                "tenpai_players": p["tenpai_players"],
                "not_tenpai_players": p.get("not_tenpai_players") or [],
                "score_changes": p.get("score_changes") or {},
            }
            if p.get("ryuukyoku_hands") is not None:
                r["ryuukyoku_hands"] = p["ryuukyoku_hands"]
            return r
        if kind == "chombo":
            return {
                "outcome": "chombo",
                "player": p["player"],
                "score_changes": p.get("score_changes") or {},
                "dora": p.get("dora") or [],
                "kan_dora": p.get("kan_dora") or [],
            }
        if kind == "nagashi":
            d = dict(p["data"])
            d["outcome"] = "agari"
            return d
        if kind == "agari":
            d = dict(p["data"])
            d["outcome"] = "agari"
            return d

    merged_scores: Dict[str, int] = {}
    wins: List[dict] = []
    for p in parts:
        if p["kind"] == "nagashi":
            w = dict(p["data"])
            wins.append(w)
            for k, v in (w.get("score_changes") or {}).items():
                merged_scores[k] = merged_scores.get(k, 0) + v
        elif p["kind"] == "agari":
            w = dict(p["data"])
            wins.append(w)
            for k, v in (w.get("score_changes") or {}).items():
                merged_scores[k] = merged_scores.get(k, 0) + v
        else:
            wins.append({"raw": p})
    return {
        "outcome": "nagashi_multi",
        "wins": wins,
        "score_changes": merged_scores,
    }
