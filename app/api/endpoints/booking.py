from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import date
from app.utils.logger import logger

from app.api import deps
from app.schemas.availability import (
    AvailabilityResponse,
    FreelancerSpecificAvailability,
    DateRangeAvailability,
    BulkAvailabilityUpdate
)
from app.schemas.booking import BookingCreate, BookingResponse, BookingUpdate, FreelancerBookingResponse, BookingStatusUpdate
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.crud import booking as booking_crud
from app.crud import availability as availability_crud
from app.models.user import User
from app.models.booking import Booking, BookingStatus
from app.models.ad import Ad
from app.models.freelancer_profile import FreelancerProfile
from sqlalchemy.orm import joinedload

router = APIRouter()

@router.get("/available-slots", response_model=List[str])
def get_available_slots(
    *,
    db: Session = Depends(deps.get_db),
    ad_id: int = Query(...),
    date: date = Query(...)
) -> List[str]:
    """
    Get available time slots for a specific ad on a specific date.
    """
    return availability_crud.get_available_slots(db, ad_id, date)

@router.get("/specific", response_model=DateRangeAvailability)
def get_specific_availability(
    *,
    db: Session = Depends(deps.get_db),
    start_date: date = Query(...),
    end_date: date = Query(...),
    current_user: User = Depends(deps.get_current_user)
) -> DateRangeAvailability:
    """
    Get specific availability for the current freelancer within a date range.
    Returns a dictionary with dates as keys and lists of availability slots as values.
    """
    availabilities = availability_crud.get_specific_availability(
        db=db,
        freelancer_id=current_user.id,
        start_date=start_date,
        end_date=end_date
    )
    return DateRangeAvailability(availabilities=availabilities)

@router.post("", response_model=BookingResponse)
def create_booking(
    *,
    db: Session = Depends(deps.get_db),
    booking_in: BookingCreate,
    current_user: User = Depends(deps.get_current_user)
) -> BookingResponse:
    """
    Create a new booking.
    """
    return booking_crud.create_booking(db, booking_in=booking_in, client=current_user)

@router.get("/{booking_id}", response_model=FreelancerBookingResponse)
def get_booking(
    *,
    db: Session = Depends(deps.get_db),
    booking_id: int,
    current_user: User = Depends(deps.get_current_user)
) -> FreelancerBookingResponse:
    """
    Get booking details by ID.
    """
    try:
        booking = booking_crud.get_booking_details(db, booking_id=booking_id, current_user=current_user)
        return booking
    except ValueError as e:
        if str(e) == "Booking not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        elif str(e) == "Not authorized to view this booking":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this booking"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.put("/{booking_id}", response_model=BookingResponse)
def update_booking(
    *,
    db: Session = Depends(deps.get_db),
    booking_id: int,
    booking_in: BookingUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> BookingResponse:
    """
    Update a booking.
    """
    return booking_crud.update_booking(
        db, booking_id=booking_id, booking_in=booking_in, current_user=current_user
    )

@router.post("/{booking_id}/payment", response_model=PaymentResponse)
def add_payment(
    *,
    db: Session = Depends(deps.get_db),
    booking_id: int,
    payment_in: PaymentCreate,
    current_user: User = Depends(deps.get_current_user)
) -> PaymentResponse:
    """
    Add payment information to a booking.
    """
    return booking_crud.add_payment(
        db, booking_id=booking_id, payment_in=payment_in, current_user=current_user
    )

@router.post("/bulk-availability", response_model=List[FreelancerSpecificAvailability])
def set_bulk_availability(
    *,
    db: Session = Depends(deps.get_db),
    bulk_update: BulkAvailabilityUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> List[FreelancerSpecificAvailability]:
    """
    Set bulk availability for multiple dates.
    For each date, marks specified time slots as unavailable.
    """
    logger.info(f"Setting bulk availability for {current_user.id} with dates: {bulk_update}")
    return availability_crud.set_bulk_availability(
        db=db,
        freelancer_id=current_user.id,
        bulk_update=bulk_update
    )

@router.post("/user/bookings", response_model=List[BookingResponse])
def get_customer_bookings(
    *,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> List[BookingResponse]:
    """
    Get all bookings for a specific customer.
    """
    # Get bookings for the user using clerk_id
    bookings = booking_crud.get_user_bookings(db, clerk_id=current_user.clerk_id)
    
    # Sort bookings by date in descending order (newest first)
    bookings.sort(key=lambda x: x.booking_date, reverse=True)
    
    return bookings

@router.get("/freelancer/bookings", response_model=List[FreelancerBookingResponse])
def get_freelancer_bookings(
    *,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> List[FreelancerBookingResponse]:
    """
    Get all bookings for ads posted by the current freelancer.
    First gets user_id from clerk_id, then freelancer_id from freelancer_profiles,
    and finally gets all bookings for those ads.
    """
    print(f"Debug: Current user clerk_id: {current_user.clerk_id}")
    # Get bookings for the freelancer's ads using clerk_id
    bookings = booking_crud.get_freelancer_bookings(db, clerk_id=current_user.clerk_id)
    
    return bookings

@router.put("/{booking_id}/status", response_model=FreelancerBookingResponse)
def update_booking_status(
    *,
    db: Session = Depends(deps.get_db),
    booking_id: int,
    status_update: BookingStatusUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> FreelancerBookingResponse:
    """
    Update booking status (e.g., active, completed, canceled).
    Only the freelancer associated with the booking's ad can update the status.
    Allowed transitions:
    - pending -> active / canceled
    - active -> completed / canceled
    """
    logger.info("Received request to update booking status", extra={
        "booking_id": booking_id,
        "new_status": status_update.status.value,
        "user_id": current_user.id
    })
    try:
        # Call the updated CRUD function which returns a dict matching FreelancerBookingResponse
        updated_booking_dict = booking_crud.update_booking_status(
            db, 
            booking_id=booking_id, 
            new_status=status_update.status,
            current_user=current_user
        )
        # Pydantic will automatically validate and convert the dict to the response model
        return updated_booking_dict 
    except ValueError as e:
        error_message = str(e)
        logger.warning("Error updating booking status", extra={
            "booking_id": booking_id,
            "error": error_message
        })
        if error_message == "Booking not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_message
            )
        elif "Only the freelancer" in error_message:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error_message
            )
        elif "Cannot change status from" in error_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_message
            )
        # Catch-all for other ValueErrors from CRUD
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )
    except Exception as e:
        # Catch unexpected errors
        logger.error("Unexpected error updating booking status", exc_info=True, extra={
            "booking_id": booking_id
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred."
        )

@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    *,
    db: Session = Depends(deps.get_db),
    booking_id: int,
    current_user: User = Depends(deps.get_current_user)
) -> BookingResponse:
    """
    Cancel a booking. Only the client or freelancer can cancel the booking.
    If the booking has a payment, it will be marked as refunded.
    """
    return booking_crud.cancel_booking(
        db, booking_id=booking_id, current_user=current_user
    ) 