from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.booking import BookingStatus
from app.schemas.payment import PaymentResponse
from app.schemas.ad import AdResponse
from app.schemas.user import UserResponse
from app.models.payment import PaymentStatus

class BookingBase(BaseModel):
    ad_id: int
    booking_date: datetime
    time_slot: str
    notes: Optional[str] = None
    payment_intent_id: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = "usd"
    payment_status: Optional[PaymentStatus] = None
    payment_method: Optional[str] = None

class BookingCreate(BookingBase):
    pass

class BookingUpdate(BaseModel):
    status: Optional[BookingStatus] = None
    notes: Optional[str] = None

class BookingResponse(BookingBase):
    id: int
    user_id: int
    payment_id: Optional[int] = None
    status: BookingStatus
    created_at: datetime
    updated_at: datetime
    payment: Optional[PaymentResponse] = None

    class Config:
        from_attributes = True

class FreelancerBookingResponse(BookingResponse):
    """Response schema for freelancer bookings with ad and user details"""
    ad: AdResponse
    client: UserResponse
    freelancer: UserResponse

    class Config:
        from_attributes = True

class TimeSlotResponse(BaseModel):
    available_slots: List[str] = Field(..., description="List of available time slots in 24-hour format")

class BookingStatusUpdate(BaseModel):
    status: BookingStatus = Field(..., description="New status for the booking (active, completed, or canceled)") 