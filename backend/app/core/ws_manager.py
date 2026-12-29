import json
from typing import Dict, List

from fastapi import WebSocket


class ConnectionManager:
    """Manages active WebSocket connections scoped by organization."""

    def __init__(self) -> None:
        self._org_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, org_id: int) -> None:
        await websocket.accept()
        self._org_connections.setdefault(org_id, []).append(websocket)

    def disconnect(self, websocket: WebSocket, org_id: int) -> None:
        conns = self._org_connections.get(org_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns and org_id in self._org_connections:
            del self._org_connections[org_id]

    async def broadcast_to_org(self, org_id: int, event_type: str, payload: dict) -> None:
        message = json.dumps({"event": event_type, "data": payload})
        stale: List[WebSocket] = []
        for ws in list(self._org_connections.get(org_id, [])):
            try:
                await ws.send_text(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws, org_id)


ws_manager = ConnectionManager()
