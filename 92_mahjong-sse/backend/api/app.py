import asyncio
import logging
import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api.schemas import ActionRequest, ActionResponse
from api.session_manager import STREAM_CLOSED, session_manager
from api.sse_utils import format_sse_from_event_dict, sse_streaming_response
from engine.mahjong_engine import run_game

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

_PLAYER_NAME = "自プレイヤー"


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "*").strip()
    if raw == "*":
        return ["*"]
    return [o.strip() for o in raw.split(",") if o.strip()]


app = FastAPI(title="Mahjong Stream API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_allowed_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/game", response_model=ActionResponse)
async def start_game():
    session = session_manager.start(_PLAYER_NAME, asyncio.get_running_loop())
    threading.Thread(target=run_game, args=(session,), daemon=True).start()
    return ActionResponse(ok=True)


@app.get("/game/stream")
async def game_stream():
    session = session_manager.current
    if not session:
        raise HTTPException(status_code=404, detail="対局がありません")

    async def event_generator():
        for event in session_manager.load_reconnect_events(session):
            yield format_sse_from_event_dict(event)

        while True:
            try:
                event = await asyncio.wait_for(session.events.get(), timeout=20.0)
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
                continue
            if event is STREAM_CLOSED:
                break
            yield format_sse_from_event_dict(event)
            if event.get("event") == "game_end":
                break

    return sse_streaming_response(event_generator)


@app.post("/game/action", response_model=ActionResponse)
async def post_action(req: ActionRequest):
    session = session_manager.current
    if not session:
        raise HTTPException(status_code=404, detail="対局がありません")
    pending = session.pending_event
    if pending is None or pending["event"] != req.action_type:
        raise HTTPException(status_code=409, detail="入力待ちの種別と一致しません")

    session.pending_event = None
    session.actions.put({"select_index": req.select_index, "action_type": req.action_type})
    return ActionResponse(ok=True)
