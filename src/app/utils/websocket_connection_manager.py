from fastapi import WebSocket


class ConnectionManager:
    """
    Tracks active websocket connections per project chat room.
    project_id -> list of connected websockets. Supports multiple
    connections per project (one per connected user/device).
    """

    def __init__(self):
        self._connections: dict[int, list[WebSocket]] = {}

    async def connect(self, project_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(project_id, []).append(websocket)

    def disconnect(self, project_id: int, websocket: WebSocket) -> None:
        if project_id in self._connections:
            self._connections[project_id] = [ws for ws in self._connections[project_id] if ws is not websocket]
            if not self._connections[project_id]:
                del self._connections[project_id]

    async def broadcast(self, project_id: int, message: dict) -> None:
        for websocket in self._connections.get(project_id, []):
            try:
                await websocket.send_json(message)
            except Exception:
                pass  # dead connection — will be cleaned up on its own disconnect


connection_manager = ConnectionManager()