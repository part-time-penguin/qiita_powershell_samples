from __future__ import annotations

from typing import Any, Dict, Protocol, TYPE_CHECKING

from engine.action_provider import GameAborted

if TYPE_CHECKING:
    from api.session_manager import GameSession


class PlayerTransport(Protocol):
    def put_event(self, event_name: str, data: Dict[str, Any]) -> None:
        ...

    def wait_action(self) -> Dict[str, Any]:
        ...


class EngineTransport:
    def __init__(self, session: "GameSession") -> None:
        self._session = session

    def put_event(self, event_name: str, data: Dict[str, Any]) -> None:
        self._session.record(event_name, data)

    def wait_action(self) -> Dict[str, Any]:
        action = self._session.actions.get()
        if action is None:
            raise GameAborted()
        return action
