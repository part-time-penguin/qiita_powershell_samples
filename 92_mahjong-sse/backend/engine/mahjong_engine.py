from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from api.session_manager import STREAM_CLOSED, session_manager
from engine.action_provider import GameAborted
from engine.recording_view import RecordingView
from managers.game_manager import GameManager
from player.player_transport import EngineTransport
from player.web_player import WebPlayer

if TYPE_CHECKING:
    from api.session_manager import GameSession

logger = logging.getLogger("game_engine")

GAME_TYPE = "tonpu"


def run_game(session: "GameSession") -> None:
    view = RecordingView(player_name=session.player_name, session=session)
    player = WebPlayer(session.player_name, transport=EngineTransport(session))
    gm = GameManager(view=view, web_player=player, game_type=GAME_TYPE)
    try:
        gm.start_game()
    except GameAborted:
        return
    except Exception:
        logger.exception("game thread crashed")
        session.loop.call_soon_threadsafe(session.events.put_nowait, STREAM_CLOSED)
    session.pending_event = None
    session_manager.clear(session)
