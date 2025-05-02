from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class UserBasic(BaseModel):
    id: int
    username: Optional[str] = None
    profile_image_url: Optional[str] = None
    
    class Config:
        from_attributes = True

class ChatBase(BaseModel):
    participant2_id: int

class ChatCreate(ChatBase):
    pass

class ChatResponse(BaseModel):
    id: int
    participant1_id: int
    participant2_id: int
    created_at: datetime
    updated_at: datetime
    is_active: Optional[bool] = True
    participant1: UserBasic
    participant2: UserBasic

    class Config:
        from_attributes = True

class ChatListResponse(BaseModel):
    chats: List[ChatResponse]
    total: int 