from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.schemas.user import UserResponse

class AdBase(BaseModel):
    title: str
    description: str
    price: float

class AdCreate(AdBase):
    freelancer_id: str

class AdUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None

class AdResponse(AdBase):
    id: str
    freelancer_id: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class AdWithFreelancerResponse(AdResponse):
    freelancer: UserResponse 