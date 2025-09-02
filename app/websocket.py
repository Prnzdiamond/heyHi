from fastapi import WebSocket
from typing import Dict
from sqlalchemy.orm import Session
from .models import Message
from .database import db_conn


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int,
                                      WebSocket] = {}  # Track online users

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    async def disconnect(self, user_id: int):
        self.active_connections.pop(user_id, None)

    async def send_message(self, recipient_id: int, message: dict):
        if recipient_id in self.active_connections:
            await self.active_connections[recipient_id].send_json(message)

    def get_active_users(self):
        return list(self.active_connections.keys())


manager = ConnectionManager()
