from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID

from app.api import deps
from app.crud import message as crud_message, chat as crud_chat
from app.schemas.message import MessageBase, MessageCreate, MessageResponse, MessageListResponse

router = APIRouter()

@router.get("/{chat_id}/messages", response_model=MessageListResponse)
def get_chat_messages(
    chat_id: int,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user_from_header),
    skip: int = 0,
    limit: int = 50
):
    """
    Get messages for a specific chat.
    """
    # Verify chat exists and user has access
    chat = crud_chat.chat.get(db=db, id=chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    if chat.participant1_id != current_user.id and chat.participant2_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    messages = crud_message.message.get_chat_messages(
        db=db, chat_id=chat_id, skip=skip, limit=limit
    )
    total = len(messages)
    has_more = total == limit
    return MessageListResponse(messages=messages, total=total, has_more=has_more)

@router.post("/{chat_id}/messages", response_model=MessageResponse)
def create_message(
    chat_id: int,
    *,
    db: Session = Depends(deps.get_db),
    message_in: MessageBase,
    current_user = Depends(deps.get_current_user_from_header)
):
    """
    Create new message in a chat.
    """
    # Verify chat exists and user has access
    chat = crud_chat.chat.get(db=db, id=chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    if chat.participant1_id != current_user.id and chat.participant2_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    # Create a MessageCreate object with the chat_id from the URL
    message_create = MessageCreate(content=message_in.content, chat_id=chat_id)
    
    message = crud_message.message.create_with_sender(
        db=db, obj_in=message_create, sender_id=current_user.id
    )
    return message

@router.put("/{chat_id}/messages/read")
def mark_messages_as_read(
    chat_id: int,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user_from_header)
):
    """
    Mark all unread messages in a chat as read.
    """
    # Verify chat exists and user has access
    chat = crud_chat.chat.get(db=db, id=chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    if chat.participant1_id != current_user.id and chat.participant2_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    updated_count = crud_message.message.mark_as_read(
        db=db, chat_id=chat_id, user_id=current_user.id
    )
    return {"updated_count": updated_count} 