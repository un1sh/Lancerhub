from typing import Dict, Set
import logging
from fastapi import WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
import json

from app.api import deps
from app.crud import message as crud_message, chat as crud_chat
from app.schemas.message import MessageCreate
from app.models.user import User

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        logger.info("WebSocket connection manager initialized")

    async def connect(self, websocket: WebSocket, user_id: int):
        logger.debug(f"WebSocket connection request from user ID: {user_id}")
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.debug(f"WebSocket connection established for user ID: {user_id}. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket, user_id: int):
        logger.debug(f"WebSocket disconnection for user ID: {user_id}")
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
            logger.debug(f"WebSocket disconnected for user ID: {user_id}. Remaining connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        logger.debug("Sending personal WebSocket message")
        await websocket.send_text(message)

    async def broadcast_to_chat(self, message: str, chat_id: int, sender_id: int, db: Session):
        logger.debug(f"Broadcasting message to chat ID: {chat_id} from sender ID: {sender_id}")
        # Get chat participants
        chat = crud_chat.chat.get(db=db, id=chat_id)
        if not chat:
            logger.warning(f"Chat ID {chat_id} not found. Cannot broadcast message.")
            return

        participants = {chat.participant1_id, chat.participant2_id}
        logger.debug(f"Chat participants: {participants}")
        
        # Send message to all connected participants except sender
        for participant_id in participants:
            if participant_id != sender_id and participant_id in self.active_connections:
                for connection in self.active_connections[participant_id]:
                    await connection.send_text(message)
                    logger.debug(f"Message sent to participant ID: {participant_id}")

manager = ConnectionManager()

async def websocket_endpoint(websocket: WebSocket, user_id: int):
    logger.info(f"WebSocket endpoint called for user ID: {user_id}")
    
    # Verify user exists
    db = next(deps.get_db())
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.error(f"WebSocket connection rejected: User ID {user_id} not found")
        await websocket.close(code=4001)
        return
    
    await manager.connect(websocket, user_id)
    try:
        try:
            while True:
                data = await websocket.receive_json()
                logger.debug(f"Received WebSocket data from user ID {user_id}: {data}")
                
                # Handle different message types
                if data["type"] == "message":
                    try:
                        message_in = MessageCreate(
                            chat_id=data["chat_id"],
                            content=data["content"]
                        )
                        
                        # Create message in database
                        message = crud_message.message.create_with_sender(
                            db=db, obj_in=message_in, sender_id=user_id
                        )
                        logger.debug(f"Created message with ID: {message.id} in chat ID: {data['chat_id']}")
                        
                        # Broadcast message to chat participants
                        message_dict = {
                            "type": "message",
                            "id": message.id,
                            "chat_id": message.chat_id,
                            "sender_id": message.sender_id,
                            "content": message.content,
                            "created_at": message.created_at.isoformat(),
                            "is_read": message.is_read
                        }
                        
                        await manager.broadcast_to_chat(
                            message=json.dumps(message_dict),
                            chat_id=data["chat_id"],
                            sender_id=user_id,
                            db=db
                        )
                    except Exception as e:
                        logger.error(f"Error processing message from user ID {user_id}: {str(e)}")
                    
                elif data["type"] == "typing":
                    try:
                        # Broadcast typing indicator
                        typing_data = {
                            "type": "typing", 
                            "user_id": user_id, 
                            "chat_id": data["chat_id"]
                        }
                        
                        await manager.broadcast_to_chat(
                            message=json.dumps(typing_data),
                            chat_id=data["chat_id"],
                            sender_id=user_id,
                            db=db
                        )
                        logger.debug(f"Broadcast typing indicator for user ID: {user_id} in chat ID: {data['chat_id']}")
                    except Exception as e:
                        logger.error(f"Error broadcasting typing indicator from user ID {user_id}: {str(e)}")
        finally:
            db.close()
            logger.debug(f"Closed database connection for WebSocket user ID: {user_id}")
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user ID: {user_id}")
        manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket connection for user ID {user_id}: {str(e)}")
        manager.disconnect(websocket, user_id) 