from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.broadcast import connect, disconnect, push_snapshot


router = APIRouter(tags=["websocket"])


@router.websocket("/ws/runs/{run_id}")
async def run_websocket(websocket: WebSocket, run_id: str) -> None:
    await connect(run_id, websocket)
    await push_snapshot(run_id, websocket)
    try:
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await disconnect(run_id, websocket)
