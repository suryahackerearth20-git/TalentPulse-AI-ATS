from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.ws_manager import ws_manager

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/{org_id}")
async def websocket_org_updates(websocket: WebSocket, org_id: int):
    await ws_manager.connect(websocket, org_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, org_id)
    except Exception:
        ws_manager.disconnect(websocket, org_id)
