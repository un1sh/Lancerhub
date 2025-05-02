from typing import List, Optional
import logging
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.chat import Chat
from app.schemas.chat import ChatCreate, ChatResponse

logger = logging.getLogger(__name__)

class CRUDChat(CRUDBase[Chat, ChatCreate, ChatResponse]):
    def get_by_participants(
        self, db: Session, *, participant1_id: int, participant2_id: int
    ) -> Optional[Chat]:
        logger.debug(f"Looking for chat between participants: {participant1_id} and {participant2_id}")
        chat = db.query(self.model).filter(
            ((self.model.participant1_id == participant1_id) & (self.model.participant2_id == participant2_id)) |
            ((self.model.participant1_id == participant2_id) & (self.model.participant2_id == participant1_id))
        ).first()
        if chat:
            logger.debug(f"Found existing chat with ID: {chat.id}")
        else:
            logger.debug("No existing chat found between these participants")
        return chat

    def get_user_chats(
        self, db: Session, *, user_id: int, skip: int = 0, limit: int = 100
    ) -> List[Chat]:
        logger.debug(f"Getting chats for user ID: {user_id} (skip: {skip}, limit: {limit})")
        chats = db.query(self.model).filter(
            (self.model.participant1_id == user_id) | (self.model.participant2_id == user_id)
        ).offset(skip).limit(limit).all()
        logger.debug(f"Found {len(chats)} chats for user ID: {user_id}")
        return chats

    def create_with_participants(
        self, db: Session, *, obj_in: ChatCreate, participant1_id: int
    ) -> Chat:
        logger.debug(f"Creating new chat between participants: {participant1_id} and {obj_in.participant2_id}")
        try:
            db_obj = Chat(
                participant1_id=participant1_id,
                participant2_id=obj_in.participant2_id
            )
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
            logger.debug(f"Successfully created chat with ID: {db_obj.id}")
            return db_obj
        except Exception as e:
            logger.error(f"Error creating chat: {str(e)}")
            db.rollback()
            raise

    def get(self, db: Session, id: int) -> Optional[Chat]:
        logger.debug(f"Getting chat with ID: {id}")
        chat = super().get(db, id)
        if chat:
            logger.debug(f"Found chat with ID: {id}")
        else:
            logger.debug(f"Chat with ID {id} not found")
        return chat

chat = CRUDChat(Chat) 