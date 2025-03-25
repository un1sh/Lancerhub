from pydantic import BaseModel, HttpUrl
from typing import Optional, List, Dict
from app.schemas.category import CategoryResponse
from datetime import date, datetime

class FreelancerProfileBase(BaseModel):
    bio: Optional[str] = None
    location: Optional[str] = None  # Store as "lat,lng" string
    portfolio_url: Optional[HttpUrl] = None  # Expect a valid URL
    category_names: Optional[List[str]] = None  # List of category names (skills)
    experience: Optional[int] = None  # Years of experience
    kyc_verified: Optional[bool] = False  # KYC status
    rating: Optional[float] = None
    total_reviews: Optional[int] = None

class FreelancerProfileCreate(FreelancerProfileBase):
    pass

class FreelancerProfileUpdate(BaseModel):
    bio: Optional[str] = None
    location: Optional[str] = None  # Store as "lat,lng" string
    portfolio_url: Optional[HttpUrl] = None  # Expect a valid URL
    category_names: Optional[List[str]] = None  # List of category names (skills)
    experience: Optional[int] = None  # Years of experience
    kyc_verified: Optional[str] = None  # KYC status
    rating: Optional[float] = None
    total_reviews: Optional[int] = None

class FreelancerProfileResponse(BaseModel):
    id: str
    user_id: str
    freelancer_id: str  # Add freelancer_id field
    bio: Optional[str] = None
    location: Optional[str] = None
    portfolio_url: Optional[HttpUrl] = None
    rating: Optional[float] = None
    total_reviews: Optional[int] = None
    categories: List[str] = []
    kyc_verified: bool = False

    class Config:
        from_attributes = True

class UserBase(BaseModel):
    id: str
    email: str
    name: str  # Changed from full_name to name
    is_active: bool

class AdBase(BaseModel):
    id: str
    title: str
    description: str
    price: float
    status: str
    created_at: datetime
    images: List[str]

class FreelancerDetailResponse(BaseModel):
    id: str
    user: UserBase
    bio: Optional[str] = None
    location: Optional[str] = None
    portfolio_url: Optional[HttpUrl] = None
    rating: Optional[float] = None
    total_reviews: Optional[int] = None
    categories: List[str] = []
    kyc_verified: bool = False
    ads: List[AdBase] = []

    class Config:
        from_attributes = True 