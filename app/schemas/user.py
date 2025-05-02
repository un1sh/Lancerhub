from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, List
from datetime import datetime

class UserBase(BaseModel):
    id: int
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile_image_url: Optional[str] = None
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

class UserResponse(BaseModel):
    id: int
    clerk_id: str
    email: str
    first_name: str
    last_name: str
    profile_image_url: str
    username: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    location: Optional[str] = None

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None