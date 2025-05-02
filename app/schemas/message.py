from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
from .user import UserResponse

class MessageBase(BaseModel):
    content: str

class MessageCreate(MessageBase):
    chat_id: int

class MessageResponse(MessageBase):
    id: int
    chat_id: int
    sender_id: int
    created_at: datetime
    is_read: bool
    sender: UserResponse

    class Config:
        from_attributes = True

class MessageListResponse(BaseModel):
    messages: List[MessageResponse]
    total: int
    has_more: bool 