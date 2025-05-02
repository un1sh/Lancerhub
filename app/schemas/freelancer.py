from pydantic import BaseModel, HttpUrl, EmailStr, Field
from typing import Optional, List, Dict
from app.schemas.category import CategoryResponse
from datetime import date, datetime
from app.schemas.user import UserBase, UserResponse
from app.schemas.review import ReviewResponse

class FreelancerProfileBase(BaseModel):
    bio: Optional[str] = None
    location: Optional[str] = None  # Store as "lat,lng" string
    portfolio_url: Optional[HttpUrl] = None  # Expect a valid URL
    category_names: Optional[List[str]] = None  # List of category names (skills)
    experience: Optional[int] = None  # Years of experience
    kyc_verified: Optional[str] = "not verified"  # KYC status as string enum: "verified", "pending", "not verified"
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
    kyc_verified: str = "not verified"  # Changed from boolean to string enum

    class Config:
        from_attributes = True

class AdBase(BaseModel):
    id: str
    title: str

# New schema for enriched Ad details within FreelancerDetailResponse
class EnrichedAdResponse(BaseModel):
    id: str
    title: str
    description: str
    price: float
    status: str # Or use AdStatus enum if available/imported
    created_at: datetime
    images: List[str]
    categories: List[str] # Add categories to ad details
    total_ratings: int
    average_rating: float = Field(default=0.0)

    class Config:
        from_attributes = True

class FreelancerDetailResponse(BaseModel):
    id: str
    user: UserBase
    bio: Optional[str] = None
    location: Optional[str] = None
    portfolio_url: Optional[str] = None
    average_rating: float = Field(default=0.0)
    total_ratings: int
    rating_distribution: Dict[str, int] = Field(default_factory=lambda: {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0})
    categories: List[str] = []
    kyc_verified: str = "not verified"  # Changed from boolean to string enum
    ads: List[EnrichedAdResponse] = []
    reviews: List[ReviewResponse] = []

    class Config:
        from_attributes = True

# New schema for the freelancer ratings response
class FreelancerRatingsResponse(BaseModel):
    total_ratings: int
    average_rating: float = Field(default=0.0) # Default to 0 if no ratings
    reviews: List[ReviewResponse]

    class Config:
        from_attributes = True

# New schema for freelancer dashboard stats
class FreelancerDashboardStats(BaseModel):
    totalServices: int
    activeBookings: int
    totalEarnings: float

# ... (keep FreelancerRatingsResponse if still needed) 