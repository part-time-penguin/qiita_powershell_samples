from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Literal

from core.MjHai import HAI


@dataclass
class FuroMeld:
    tiles: List[HAI] = field(default_factory=list)
    is_open: bool = True
    self_tiles: List[HAI] = field(default_factory=list)
    called_tile: Optional[HAI] = None
    called_from_user: Optional[str] = None
    called_from_index: Optional[int] = None
    call_type: Optional[Literal["chi", "pon", "daiminkan", "kakan", "ankan"]] = None
    called_tile_position: Optional[Literal["left", "middle", "right"]] = None
    call_turn_seq: Optional[int] = None

    def __post_init__(self) -> None:
        if self.tiles and not self.self_tiles and self.called_tile is None:
            self.self_tiles = list(self.tiles)
        self._sync_tiles()

    def _sync_tiles(self) -> None:
        combined = list(self.self_tiles)
        if self.called_tile is not None:
            combined.append(self.called_tile)
        if combined:
            self.tiles = combined
