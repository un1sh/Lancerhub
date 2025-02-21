from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class UserCreate(UserBase):
    clerk_id: str
    email: EmailStr

class UserUpdate(UserBase):
    pass

class UserResponse(UserBase):
    id: str
    clerk_id: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True