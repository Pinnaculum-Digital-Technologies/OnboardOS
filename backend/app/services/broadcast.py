from __future__ import annotations

import asyncio
from collections import defaultdict

from fastapi import WebSocket

from app.core.state import run_store


_connections: dict[str, set[WebSocket]] = defaultdict(set)
_event_loop: asyncio.AbstractEventLoop | None = None


def register_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _event_loop
    _event_loop = loop


def clear_loop() -> None:
    global _event_loop
    _event_loop = None


async def connect(run_id: str, websocket: WebSocket) -> None:
    await websocket.accept()
    _connections[run_id].add(websocket)


async def disconnect(run_id: str, websocket: WebSocket) -> None:
    connections = _connections.get(run_id)
    if connections is None:
        return
    connections.discard(websocket)
    if not connections:
        _connections.pop(run_id, None)


async def push_snapshot(run_id: str, websocket: WebSocket, *, event: str = "snapshot") -> None:
    run = run_store.get(run_id)
    if run is None:
        await websocket.send_json({"event": "missing", "payload": {"runId": run_id}})
        return
    await websocket.send_json({"event": event, "run": run.model_dump(mode="json"), "payload": {}})


async def broadcast(run_id: str, event: str, payload: dict | None = None) -> None:
    run = run_store.get(run_id)
    if run is None:
        return

    message = {"event": event, "run": run.model_dump(mode="json"), "payload": payload or {}}
    stale: list[WebSocket] = []
    for websocket in list(_connections.get(run_id, set())):
        try:
            await websocket.send_json(message)
        except Exception:
            stale.append(websocket)

    for websocket in stale:
        await disconnect(run_id, websocket)


def broadcast_sync(run_id: str, event: str, payload: dict | None = None) -> None:
    if _event_loop is None:
        return
    future = asyncio.run_coroutine_threadsafe(broadcast(run_id, event, payload), _event_loop)
    future.add_done_callback(lambda completed: completed.exception())
