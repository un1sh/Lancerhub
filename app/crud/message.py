from typing import List, Optional
import logging
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageResponse

logger = logging.getLogger(__name__)

class CRUDMessage(CRUDBase[Message, MessageCreate, MessageResponse]):
    def get_chat_messages(
        self, db: Session, *, chat_id: int, skip: int = 0, limit: int = 50
    ) -> List[Message]:
        logger.debug(f"Getting messages for chat ID: {chat_id} (skip: {skip}, limit: {limit})")
        messages = db.query(self.model).filter(
            self.model.chat_id == chat_id
        ).order_by(self.model.created_at.desc()).offset(skip).limit(limit).all()
        logger.debug(f"Found {len(messages)} messages for chat ID: {chat_id}")
        return messages

    def create_with_sender(
        self, db: Session, *, obj_in: MessageCreate, sender_id: int
    ) -> Message:
        logger.debug(f"Creating message for chat ID: {obj_in.chat_id} from sender ID: {sender_id}")
        try:
            db_obj = Message(
                chat_id=obj_in.chat_id,
                sender_id=sender_id,
                content=obj_in.content
            )
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
            logger.debug(f"Successfully created message with ID: {db_obj.id}")
            return db_obj
        except Exception as e:
            logger.error(f"Error creating message: {str(e)}")
            db.rollback()
            raise

    def mark_as_read(
        self, db: Session, *, chat_id: int, user_id: int
    ) -> int:
        """Mark all unread messages sent by the other user as read."""
        logger.debug(f"Marking messages as read for chat ID: {chat_id} and user ID: {user_id}")
        try:
            # Get messages sent to the current user (where they are not the sender)
            result = db.query(self.model).filter(
                self.model.chat_id == chat_id,
                self.model.sender_id != user_id,
                self.model.is_read == False
            ).update({"is_read": True})
            db.commit()
            logger.debug(f"Marked {result} messages as read in chat ID: {chat_id}")
            return result
        except Exception as e:
            logger.error(f"Error marking messages as read: {str(e)}")
            db.rollback()
            raise

    def get(self, db: Session, id: int) -> Optional[Message]:
        logger.debug(f"Getting message with ID: {id}")
        message = super().get(db, id)
        if message:
            logger.debug(f"Found message with ID: {id}")
        else:
            logger.debug(f"Message with ID {id} not found")
        return message

message = CRUDMessage(Message) 