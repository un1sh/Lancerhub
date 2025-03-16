from pydantic import BaseModel
from typing import Optional

class ProfileBase(BaseModel):
    bio: Optional[str] = None
    location: Optional[str] = None
    skills: Optional[str] = None
    portfolio_url: Optional[str] = None
    rating: Optional[float] = None
    total_reviews: Optional[int] = None

class ProfileCreate(ProfileBase):
    user_id: int

class ProfileUpdate(ProfileBase):
    pass

class ProfileResponse(ProfileBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True 