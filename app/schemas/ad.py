from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from app.schemas.user import UserResponse
from enum import Enum
from pydantic import validator, field_validator
from app.schemas.review import ReviewResponse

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
    travel_distance: str
    categories: List[str]
    status: AdStatus
    freelancer_id: str
    image_urls: List[str]

    @field_validator('travel_distance')
    @classmethod
    def validate_travel_distance(cls, v: str) -> int:
        try:
            return int(v)
        except ValueError:
            raise ValueError('travel_distance must be a valid integer')

    @field_validator('freelancer_id')
    @classmethod
    def validate_freelancer_id(cls, v: str) -> int:
        try:
            return int(v)
        except ValueError:
            raise ValueError('freelancer_id must be a valid integer')

class AdUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    travel_distance: Optional[int] = None
    status: Optional[AdStatus] = None
    categories: Optional[List[str]] = None
    images: Optional[List[str]] = None

class AdResponse(BaseModel):
    id: str
    title: str
    description: str
    price: float
    freelancer_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    status: AdStatus
    travel_distance: int
    images: List[str]
    categories: List[str]

    class Config:
        from_attributes = True

class AdWithFreelancerResponse(AdResponse):
    freelancer: UserResponse

# New schema for ad ratings response
class AdRatingsResponse(BaseModel):
    total_ratings: int
    average_rating: float = Field(default=0.0)
    reviews: List[ReviewResponse] 