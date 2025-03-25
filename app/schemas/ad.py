from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from app.schemas.user import UserResponse
from enum import Enum

class AdStatus(str, Enum):
    active = "active"
    on_hold = "on hold"
    inactive = "inactive"

class AdCreate(BaseModel):
    title: str
    description: str
    price: float
    travel_distance: int
    categories: List[str]
    status: AdStatus = AdStatus.active
    freelancer_id: str

class AdCreateRequest(BaseModel):
    title: str
    description: str
    price: float
    travel_distance: int
    categories: List[str]
    status: AdStatus
    freelancer_id: int
    image_urls: List[str]

class AdUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None

class AdResponse(BaseModel):
    id: str
    title: str
    description: str
    price: float
    freelancer_id: str
    status: AdStatus
    travel_distance: int
    categories: List[str]
    images: List[str]

    class Config:
        from_attributes = True

class AdWithFreelancerResponse(AdResponse):
    freelancer: UserResponse 