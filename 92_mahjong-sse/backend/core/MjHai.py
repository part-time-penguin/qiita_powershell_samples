import json
from enum import IntEnum
from pathlib import Path

HAI_TYPE_NUM = 34
HAI_NUM = 34 * 4
TILE_DISPLAY_MAP_PATH = (
    Path(__file__).resolve().parents[2]
    / "frontend"
    / "src"
    / "constants"
    / "tileDisplayMap.json"
)


def _load_tile_display_map() -> dict:
    with TILE_DISPLAY_MAP_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("tileDisplayMap.json must be an object")
    return data


class HAIColor(IntEnum):
    INVALID = -1
    CHAR = 0
    BAMBOO = 1
    CIRCLES = 2
    WIND = 3
    DORAGON = 4


class HAI(IntEnum):
    INVALID = -1
    M1 = 0
    M2 = 1
    M3 = 2
    M4 = 3
    M5 = 4
    M6 = 5
    M7 = 6
    M8 = 7
    M9 = 8
    P1 = 9
    P2 = 10
    P3 = 11
    P4 = 12
    P5 = 13
    P6 = 14
    P7 = 15
    P8 = 16
    P9 = 17
    S1 = 18
    S2 = 19
    S3 = 20
    S4 = 21
    S5 = 22
    S6 = 23
    S7 = 24
    S8 = 25
    S9 = 26
    WE = 27
    WS = 28
    WW = 29
    WN = 30
    DW = 31
    DG = 32
    DR = 33

    def __repr__(self):
        return self.name

    def __eq__(self, other):
        if isinstance(other, HAI):
            return self.value == other.value
        return NotImplemented

    def __hash__(self):
        return hash(self.value)

    def color(self):
        if HAI.M1 <= self and self <= HAI.M9:
            return HAIColor.CHAR
        if HAI.P1 <= self and self <= HAI.P9:
            return HAIColor.BAMBOO
        if HAI.S1 <= self and self <= HAI.S9:
            return HAIColor.CIRCLES
        if HAI.WE <= self and self <= HAI.WN:
            return HAIColor.WIND
        if HAI.DW <= self and self <= HAI.DR:
            return HAIColor.DORAGON
        return HAIColor.INVALID

    def rank_in_suit(self):
        if self.color() in (HAIColor.CHAR, HAIColor.BAMBOO, HAIColor.CIRCLES):
            return int(self) % 9
        return None

    def _offset_hai(self, offset):
        target_type = self.color()
        if (
            target_type == HAIColor.WIND
            or target_type == HAIColor.DORAGON
            or target_type == HAIColor.INVALID
        ):
            return HAI.INVALID

        try:
            temp = HAI(self + offset)
        except:
            return HAI.INVALID

        if target_type == temp.color():
            return temp

        return HAI.INVALID

    def prev(self, index=1):
        return self._offset_hai(index * -1)

    def next(self, index=1):
        return self._offset_hai(index)


def _build_hai_print_table() -> tuple[str, ...]:
    tile_display_map = _load_tile_display_map()
    table = []
    for hai in HAI:
        if hai == HAI.INVALID:
            continue
        emoji = tile_display_map.get(hai.name)
        if not isinstance(emoji, str) or not emoji:
            raise ValueError(f"Missing tile display for {hai.name}")
        table.append(emoji)
    if len(table) != HAI_TYPE_NUM:
        raise ValueError(
            f"HaiPrintTable size mismatch: expected {HAI_TYPE_NUM}, got {len(table)}"
        )
    return tuple(table)


HaiPrintTable = _build_hai_print_table()
