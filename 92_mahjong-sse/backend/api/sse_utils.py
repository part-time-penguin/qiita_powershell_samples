import json
from typing import AsyncIterator, Callable

from fastapi.responses import StreamingResponse

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
    "Connection": "keep-alive",
}


def format_sse(event_name: str, data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event_name}\ndata: {payload}\n\n"


def format_sse_from_event_dict(event: dict) -> str:
    return format_sse(event.get("event", "message"), event.get("data", {}))


def sse_streaming_response(event_generator: Callable[[], AsyncIterator[str]]) -> StreamingResponse:
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
