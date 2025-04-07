from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date
from app.api import deps
from app.crud import availability as availability_crud
from app.schemas.availability import (
    FreelancerSpecificAvailabilityCreate,
    FreelancerSpecificAvailability,
    AvailabilityResponse
)
from app.models.user import User

router = APIRouter()

def check_freelancer_profile(user: User):
    """
    Check if the user has a freelancer profile.
    Raises HTTPException if not.
    """
    if not user.freelancerprofile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not have a freelancer profile"
        )

@router.get("/available-slots/{ad_id}", response_model=AvailabilityResponse)
def get_available_slots(
    ad_id: int,
    date: date,
    db: Session = Depends(deps.get_db)
):
    """
    Get available time slots for a freelancer's ad on a specific date.
    Returns default slots (9 AM to 6 PM) if no specific availability is set.
    """
    available_slots = availability_crud.get_available_slots(
        db=db,
        freelancer_id=ad_id,
        target_date=date
    )
    return AvailabilityResponse(
        date=date,
        available_slots=available_slots
    )

@router.get("/default", response_model=List[str])
def get_default_availability():
    """
    Get the default available time slots (9 AM to 6 PM).
    """
    return availability_crud.get_default_available_slots()

@router.post("/specific", response_model=List[FreelancerSpecificAvailability])
def set_specific_availability(
    availabilities: List[FreelancerSpecificAvailabilityCreate],
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Set specific day availability for the current freelancer.
    This will replace all existing availabilities for the specified dates.
    """
    check_freelancer_profile(current_user)
    return availability_crud.set_specific_availability(
        db=db,
        freelancer_id=current_user.id,
        availabilities=availabilities
    )

@router.get("/specific", response_model=List[FreelancerSpecificAvailability])
def get_specific_availability(
    start_date: date,
    end_date: date,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Get specific day availability for the current freelancer within a date range.
    """
    check_freelancer_profile(current_user)
    return availability_crud.get_specific_availability(
        db=db,
        freelancer_id=current_user.id,
        start_date=start_date,
        end_date=end_date
    ) 