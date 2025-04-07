from pydantic import BaseModel, Field
from typing import List, Dict
from datetime import date

class FreelancerSpecificAvailabilityBase(BaseModel):
    date: date
    time_slot: str = Field(..., pattern="^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$")
    is_available: bool = True

class FreelancerSpecificAvailabilityCreate(FreelancerSpecificAvailabilityBase):
    pass

class FreelancerSpecificAvailabilityUpdate(FreelancerSpecificAvailabilityBase):
    pass

class FreelancerSpecificAvailability(FreelancerSpecificAvailabilityBase):
    id: int
    freelancer_id: int

    class Config:
        from_attributes = True

class AvailabilityResponse(BaseModel):
    date: date
    available_slots: List[str]

class DateAvailability(BaseModel):
    date: date
    slots: List[FreelancerSpecificAvailability]

class DateRangeAvailability(BaseModel):
    availabilities: Dict[str, List[FreelancerSpecificAvailability]] = Field(
        ..., 
        description="Dictionary with dates as keys and lists of availability slots as values"
    )

class TimeSlot(BaseModel):
    date: date
    time_slot: str = Field(..., pattern="^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$")

class BulkAvailabilityUpdate(BaseModel):
    unavailable_slots: List[TimeSlot] = Field(
        default_factory=list,
        description="List of date-time pairs to mark as unavailable"
    )
    available_slots: List[TimeSlot] = Field(
        default_factory=list,
        description="List of date-time pairs to mark as available"
    ) 