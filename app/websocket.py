"""
WebSocket Connection Manager
Real-time test result streaming
"""

from fastapi import WebSocket
from typing import List, Dict, Any
import json
import asyncio


class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket):
        """Accept and store new WebSocket connection"""
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def send_personal(self, message: Dict[str, Any], websocket: WebSocket):
        """Send message to specific client"""
        try:
            await websocket.send_json(message)
        except Exception:
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)
    
    async def broadcast_test_result(self, result: Dict[str, Any]):
        """Broadcast test result to all clients"""
        await self.broadcast({
            "type": "test_result",
            "data": result
        })
    
    async def broadcast_progress(self, current: int, total: int, percentage: float):
        """Broadcast test progress update"""
        await self.broadcast({
            "type": "progress",
            "data": {
                "current": current,
                "total": total,
                "percentage": percentage
            }
        })
    
    async def broadcast_completion(self, summary: Dict[str, Any]):
        """Broadcast test completion with summary"""
        await self.broadcast({
            "type": "complete",
            "data": summary
        })
    
    async def broadcast_error(self, error: str):
        """Broadcast error message"""
        await self.broadcast({
            "type": "error",
            "message": error
        })
    
    @property
    def connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)


# Global instance for use across the application
manager = ConnectionManager()
