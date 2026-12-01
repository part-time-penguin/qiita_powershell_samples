import asyncio
import queue
from dataclasses import dataclass, field
from typing import Optional

STREAM_CLOSED = {"event": "_closed", "data": {}}

_PENDING_EVENT_NAMES = frozenset({
    "select_drop_tile",
    "request_confirm",
    "request_pattern_choice",
})


@dataclass
class GameSession:
    player_name: str
    loop: asyncio.AbstractEventLoop
    events: asyncio.Queue = field(default_factory=asyncio.Queue)
    actions: queue.Queue = field(default_factory=queue.Queue)
    pending_event: Optional[dict] = None
    last_display: Optional[dict] = None

    def record(self, event_name: str, data: dict) -> None:
        event = {"event": event_name, "data": dict(data)}
        if event_name == "display":
            self.last_display = event["data"]
        if event_name in _PENDING_EVENT_NAMES:
            self.pending_event = event
        self.loop.call_soon_threadsafe(self.events.put_nowait, event)


class SessionManager:
    def __init__(self):
        self.current: Optional[GameSession] = None

    def start(self, player_name: str, loop: asyncio.AbstractEventLoop) -> GameSession:
        old = self.current
        if old is not None:
            old.actions.put(None)
            old.events.put_nowait(STREAM_CLOSED)
        self.current = GameSession(player_name=player_name, loop=loop)
        return self.current

    def clear(self, session: GameSession) -> None:
        if self.current is session:
            self.current = None

    def load_reconnect_events(self, session: GameSession) -> list:
        events: list = []
        if session.last_display is not None:
            events.append({"event": "display", "data": session.last_display})
        if session.pending_event is not None:
            events.append(session.pending_event)
        return events


session_manager = SessionManager()
