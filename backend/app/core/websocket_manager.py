import asyncio
import json
import logging
from collections import defaultdict
from typing import Any
from uuid import UUID

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Manages WebSocket connections scoped per company.
    Supports broadcast to all connections within a company.
    """

    def __init__(self):
        # company_id -> list of active WebSocket connections
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, company_id: str | UUID) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[str(company_id)].append(websocket)
        logger.info("WS connected: company=%s total=%d", company_id, len(self._connections[str(company_id)]))

    async def disconnect(self, websocket: WebSocket, company_id: str | UUID) -> None:
        async with self._lock:
            conns = self._connections.get(str(company_id), [])
            if websocket in conns:
                conns.remove(websocket)
        logger.info("WS disconnected: company=%s", company_id)

    async def broadcast(self, company_id: str | UUID, event: str, data: Any) -> None:
        """Send JSON event to all connections for a company."""
        message = json.dumps({"event": event, "data": data})
        dead: list[WebSocket] = []

        for ws in list(self._connections.get(str(company_id), [])):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        # Clean up broken connections
        if dead:
            async with self._lock:
                for ws in dead:
                    conns = self._connections.get(str(company_id), [])
                    if ws in conns:
                        conns.remove(ws)

    async def broadcast_recognition(self, company_id: str | UUID, result: dict) -> None:
        await self.broadcast(company_id, "recognition", result)

    async def broadcast_attendance(self, company_id: str | UUID, log: dict) -> None:
        await self.broadcast(company_id, "attendance", log)

    async def broadcast_stats(self, company_id: str | UUID, stats: dict) -> None:
        await self.broadcast(company_id, "stats", stats)


# Singleton instance shared across the application
ws_manager = WebSocketManager()
