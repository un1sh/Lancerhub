from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile_image_url: Optional[HttpUrl] = None
    username: Optional[str] = None

class UserCreate(UserBase):
    clerk_id: str
    email: EmailStr
    first_name: str
    last_name: str
    profile_image_url: Optional[HttpUrl] = None
    username: Optional[str] = None

class UserUpdate(UserBase):
    pass

class UserResponse(UserBase):
    id: str
    clerk_id: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True