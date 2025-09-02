from fastapi import APIRouter, WebSocket, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.websocket import manager
from app.database import db_conn
from app.models import Conversation, User
from datetime import datetime
from app.auth import get_current_user, verify_token
import json
import logging

router = APIRouter(prefix="/chat", tags=["Chat"])

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@router.websocket("/ws")
async def chat_websocket(
    websocket: WebSocket,
    token: str = Query(...),
    db: Session = Depends(db_conn)
):
    user = verify_token(token, db)
    if not user:
        await websocket.close(code=1008)
        return

    user_id = user.id
    await manager.connect(user_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()

            if "typing" in data:
                recipient_id = data["recipient_id"]
                if recipient_id in manager.active_connections:
                    await manager.send_message(recipient_id, {"typing": True})
                continue

            recipient_id = data.get("recipient_id")
            message_text = data.get("message")

            if not recipient_id or not message_text:
                continue  # Ignore invalid messages

            # Find or create conversation
            conversation = (
                db.query(Conversation)
                .filter(
                    ((Conversation.user1_id == user_id) & (Conversation.user2_id == recipient_id)) |
                    ((Conversation.user1_id == recipient_id)
                     & (Conversation.user2_id == user_id))
                )
                .first()
            )

            if not conversation:
                conversation = Conversation(
                    user1_id=user_id, user2_id=recipient_id, messages="[]")
                db.add(conversation)
                db.commit()
                db.refresh(conversation)

            # Convert messages field to a list (if stored as a JSON string)
            messages = json.loads(conversation.messages) if isinstance(
                conversation.messages, str) else conversation.messages

            # Append new message
            new_message = {
                "sender_id": user_id,
                "message": message_text,
                "timestamp": datetime.utcnow().isoformat(),
                "delivered": False
            }
            messages.append(new_message)
            conversation.messages = json.dumps(
                messages)  # Store as JSON string
            db.commit()
            db.refresh(conversation)

            # Send message in real-time
            if recipient_id in manager.active_connections:
                await manager.send_message(recipient_id, new_message)
                messages[-1]["delivered"] = True  # Mark as delivered
                conversation.messages = json.dumps(messages)
                db.commit()

    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await manager.disconnect(user_id)


@router.get("/messages/history")
async def get_chat_history(friend_id: int, user=Depends(get_current_user), db: Session = Depends(db_conn)):
    conversation = (
        db.query(Conversation)
        .filter(
            ((Conversation.user1_id == user.id) & (Conversation.user2_id == friend_id)) |
            ((Conversation.user1_id == friend_id)
             & (Conversation.user2_id == user.id))
        )
        .first()
    )

    if not conversation:
        return {"messages": []}

    # Ensure messages is a list
    messages = json.loads(conversation.messages) if isinstance(
        conversation.messages, str) else conversation.messages

    # Mark all messages from friend as "delivered" and "read"
    updated = False
    for message in messages:
        if message["sender_id"] == friend_id:
            if not message.get("delivered", False):
                message["delivered"] = True
                updated = True
            if not message.get("read", False):
                message["read"] = True
                updated = True

    if updated:
        conversation.messages = json.dumps(messages)
        db.commit()

    return {"messages": messages}
