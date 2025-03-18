from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from app.schemas.category import CategoryResponse
from datetime import date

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

class FreelancerProfileResponse(FreelancerProfileBase):
    id: int
    user_id: int
    bio: Optional[str]
    location: Optional[str]  # Store as "lat,lng" string
    portfolio_url: Optional[HttpUrl]
    rating: Optional[float]
    total_reviews: Optional[int]
    categories: List[str]  # List of category names
    kyc_verified: str  # Add this line to include the KYC status

    class Config:
        orm_mode = True 