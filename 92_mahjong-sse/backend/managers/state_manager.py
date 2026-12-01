from enum import Enum

class GameState(Enum):
    INITIAL = "初期状態"
    DRAW_TILE = "牌山取得"
    PLAYER_TURN_DRAW = "ツモ"
    PLAYER_TURN_DISCARD = "手牌切り"
    CHECK_CALL = "鳴き確認"
    CHI = "チー"
    PON = "ポン"
    DAIMINKAN = "大明槓"
    PLAYER_TURN_DISCARD_AFTER_CALL = "鳴き後の打牌"
