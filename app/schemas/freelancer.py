from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from app.schemas.category import CategoryResponse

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

class FreelancerProfileUpdate(FreelancerProfileBase):
    pass

class FreelancerProfileResponse(FreelancerProfileBase):
    id: int
    user_id: int
    categories: List[str]  # List of category names

    class Config:
        from_attributes = True 