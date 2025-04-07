from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime
from typing import Optional

# New schema for user details within a review
class ReviewUserResponse(BaseModel):
    id: int # Include internal user ID if needed
    clerk_id: Optional[str] = None # Clerk ID might be null depending on your setup
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile_image_url: Optional[HttpUrl] = None

    class Config:
        from_attributes = True

class ReviewBase(BaseModel):
    rating: float = Field(..., ge=1, le=5, description="Rating between 1 and 5")
    comment: Optional[str] = None
    image_url: Optional[HttpUrl] = None

class ReviewCreate(ReviewBase):
    booking_id: int

class ReviewUpdate(ReviewBase):
    pass # Inherits all fields from ReviewBase for update

class ReviewResponse(ReviewBase):
    id: int
    booking_id: int
    ad_id: int
    # user_id: int # Keep or remove based on frontend needs
    created_at: datetime
    updated_at: datetime
    user: ReviewUserResponse # Add the nested user object

    class Config:
        from_attributes = True # Use orm_mode = True for older Pydantic versions 