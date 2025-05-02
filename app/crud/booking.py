from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import datetime, timezone, timedelta, date, time
from sqlalchemy import and_, or_
from fastapi import HTTPException, status
from sqlalchemy.orm import joinedload
import json

from app.models.booking import Booking, BookingStatus
from app.models.payment import Payment, PaymentStatus
from app.models.ad import Ad
from app.models.user import User
from app.models.freelancer_profile import FreelancerProfile
from app.models.availability import FreelancerSpecificAvailability
from app.crud.availability import get_available_slots
from app.schemas.booking import BookingCreate, BookingUpdate, BookingResponse, BookingStatusUpdate
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.utils.logger import logger

def create_booking(db: Session, booking_in: BookingCreate, client: User) -> BookingResponse:
    """
    Create a new booking.
    """
    # Check if the ad exists and is available
    ad = db.query(Ad).filter(Ad.id == booking_in.ad_id).first()
    if not ad:
        raise ValueError("Ad not found")
    
    # Check if the booking date is in the future
    current_time = datetime.now(timezone.utc)
    if booking_in.booking_date < current_time:
        raise ValueError("Booking date must be in the future")
    
    # Create payment record if payment information is provided
    payment_id = None
    if booking_in.payment_intent_id:
        # Check if payment already exists
        existing_payment = db.query(Payment).filter(Payment.payment_id == booking_in.payment_intent_id).first()
        
        if existing_payment:
            payment_id = existing_payment.id
        else:
            db_payment = Payment(
                payment_id=booking_in.payment_intent_id,
                amount=booking_in.amount,
                currency=booking_in.currency,
                payment_method=booking_in.payment_method,
                status=booking_in.payment_status or PaymentStatus.pending,
                payment_details=None  # Can be updated later if needed
            )
            db.add(db_payment)
            db.commit()
            db.refresh(db_payment)
            payment_id = db_payment.id
    
    # Create a new booking
    db_booking = Booking(
        ad_id=booking_in.ad_id,
        user_id=client.id,
        booking_date=booking_in.booking_date,
        time_slot=booking_in.time_slot,
        notes=booking_in.notes,
        payment_id=payment_id,
        status=BookingStatus.pending
    )
    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    
    return db_booking

def get_user_bookings(db: Session, clerk_id: str) -> List[BookingResponse]:
    """
    Get all bookings for a user by their Clerk ID.
    """
    # First get the user by clerk_id
    user = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    # Get all bookings for this user
    return db.query(Booking).filter(Booking.user_id == user.id).all()

def get_booking(db: Session, booking_id: int, current_user: User) -> Optional[BookingResponse]:
    """
    Get a specific booking by ID.
    """
    booking = db.query(Booking).filter(
        or_(
            Booking.user_id == current_user.id,  # Client
            Booking.ad.has(Ad.freelancer_id == current_user.id)  # Freelancer
        ),
        Booking.id == booking_id
    ).first()
    
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    
    return booking

def update_booking(
    db: Session,
    booking_id: int,
    booking_in: BookingUpdate,
    current_user: User
) -> BookingResponse:
    """
    Update a booking.
    """
    booking = get_booking(db, booking_id, current_user)
    
    # Only allow status updates if the booking is not completed or canceled
    if booking_in.status and booking.status in [BookingStatus.completed, BookingStatus.canceled]:
        raise ValueError("Cannot update status of completed or canceled booking")
    
    for field, value in booking_in.dict(exclude_unset=True).items():
        setattr(booking, field, value)
    
    db.commit()
    db.refresh(booking)
    return booking

def add_payment(
    db: Session,
    booking_id: int,
    payment_in: PaymentCreate,
    current_user: User
) -> PaymentResponse:
    """
    Add payment information to a booking.
    """
    booking = get_booking(db, booking_id, current_user)
    
    if booking.payment_id:
        raise ValueError("Booking already has payment information")
    
    # Create payment record
    db_payment = Payment(
        payment_id=payment_in.payment_id,
        amount=payment_in.amount,
        currency=payment_in.currency,
        payment_method=payment_in.payment_method,
        payment_details=payment_in.payment_details,
        status=PaymentStatus.pending
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    
    # Update booking with payment ID
    booking.payment_id = db_payment.id
    booking.status = BookingStatus.active
    db.commit()
    db.refresh(booking)
    
    return db_payment

def get_available_time_slots(db: Session, ad_id: int, date: date) -> List[str]:
    """
    Get available time slots for a freelancer on a specific date.
    Returns default slots (9 AM to 6 PM) if no specific availability is set.
    """
    # Get the ad and check if it exists
    ad = db.query(Ad).filter(Ad.id == ad_id).first()
    if not ad:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ad not found"
        )
    
    # Get the freelancer profile
    freelancer_profile = ad.freelancer
    if not freelancer_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Freelancer profile not found"
        )
    
    # Get available slots using the new availability system
    return get_available_slots(db, freelancer_profile.user_id, date)

def check_slot_availability(
    db: Session,
    freelancer_profile: FreelancerProfile,
    target_date: date,
    time_slot: str
) -> bool:
    """
    Check if a specific time slot is available for booking.
    """
    # Get all available slots for the date
    available_slots = get_available_slots(db, freelancer_profile.user_id, target_date)
    
    # Check if the requested time slot is in the available slots
    return time_slot in available_slots

def get_freelancer_bookings(db: Session, clerk_id: str) -> List[BookingResponse]:
    """
    Get all bookings for ads posted by a freelancer.
    First gets user_id from clerk_id, then freelancer_id from freelancer_profiles,
    and finally gets all bookings for those ads.
    """
    print(f"Debug: Looking up user with clerk_id: {clerk_id}")
    # First get the user_id from clerk_id
    user = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not user:
        print("Debug: User not found")
        raise ValueError("User not found")
    print(f"Debug: Found user with id: {user.id}")
    
    # Then get the freelancer_id from freelancer_profiles
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user.id).first()
    if not freelancer_profile:
        print("Debug: Freelancer profile not found")
        raise ValueError("Freelancer profile not found")
    print(f"Debug: Found freelancer profile with id: {freelancer_profile.id}")
    
    # Finally get all bookings for the freelancer's ads with all required relationships
    bookings = db.query(Booking)\
        .join(Ad, Booking.ad_id == Ad.id)\
        .join(User, Booking.user_id == User.id)\
        .join(FreelancerProfile, Ad.freelancer_id == FreelancerProfile.id)\
        .filter(
            Ad.freelancer_id == freelancer_profile.id
        )\
        .options(
            joinedload(Booking.ad),
            joinedload(Booking.user),
            joinedload(Booking.payment)
        )\
        .all()
    
    # Sort bookings by date in descending order (newest first)
    bookings.sort(key=lambda x: x.booking_date, reverse=True)
    
    # Convert the bookings to the response format
    response_bookings = []
    for booking in bookings:
        # Eager load necessary relationships if not already loaded by the query
        # (Assuming the query in get_freelancer_bookings loads them - check that if issues persist)
        
        # Get the freelancer profile (needed for freelancer details)
        freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.id == booking.ad.freelancer_id).first()
        freelancer_user = db.query(User).filter(User.id == freelancer_profile.user_id).first() if freelancer_profile else None
        
        # Safely parse ad images
        ad_images = []
        if isinstance(booking.ad.images, str):
            try:
                parsed_images = json.loads(booking.ad.images)
                if isinstance(parsed_images, list):
                    ad_images = parsed_images
                else:
                    logger.warning("Parsed ad images is not a list", extra={"ad_id": booking.ad.id, "raw_images": booking.ad.images})
            except json.JSONDecodeError:
                logger.warning("Failed to decode ad images JSON string", extra={"ad_id": booking.ad.id, "raw_images": booking.ad.images})
        elif isinstance(booking.ad.images, list):
            ad_images = booking.ad.images

        # Convert to response format
        response_booking = {
            "id": str(booking.id),
            "ad_id": str(booking.ad_id),
            "user_id": str(booking.user_id),
            "payment_id": str(booking.payment_id) if booking.payment_id else None,
            "booking_date": booking.booking_date,
            "time_slot": booking.time_slot,
            "status": booking.status,
            "notes": booking.notes,
            "created_at": booking.created_at,
            "updated_at": booking.updated_at,
            "payment": booking.payment, # Assuming payment is loaded
            "ad": {
                "id": str(booking.ad.id),
                "title": booking.ad.title,
                "description": booking.ad.description,
                "price": booking.ad.price,
                "categories": [cat.name for cat in booking.ad.categories], # Assuming categories are loaded
                "freelancer_id": str(booking.ad.freelancer_id),
                "status": booking.ad.status,
                "travel_distance": booking.ad.travel_distance,
                "created_at": booking.ad.created_at,
                "updated_at": booking.ad.updated_at,
                "images": ad_images # Use the parsed images list
            },
            "client": { # Assuming client (user) is loaded
                "id": str(booking.user.id),
                "clerk_id": booking.user.clerk_id,
                "email": booking.user.email,
                "first_name": booking.user.first_name,
                "last_name": booking.user.last_name,
                "profile_image_url": booking.user.profile_image_url,
                "is_active": booking.user.is_active,
                "created_at": booking.user.created_at,
                "updated_at": booking.user.updated_at,
                # Add location if needed in response schema
                # "location": booking.user.location 
            },
            "freelancer": { # Using fetched freelancer details
                "id": str(freelancer_user.id) if freelancer_user else None,
                "clerk_id": freelancer_user.clerk_id if freelancer_user else None,
                "email": freelancer_user.email if freelancer_user else None,
                "first_name": freelancer_user.first_name if freelancer_user else None,
                "last_name": freelancer_user.last_name if freelancer_user else None,
                "profile_image_url": freelancer_user.profile_image_url if freelancer_user else None,
                "is_active": freelancer_user.is_active if freelancer_user else None,
                "created_at": freelancer_user.created_at if freelancer_user else None,
                "updated_at": freelancer_user.updated_at if freelancer_user else None,
                "location": freelancer_profile.location if freelancer_profile else None
            }
        }
        response_bookings.append(response_booking)
    
    print(f"Debug: Found {len(response_bookings)} bookings")
    return response_bookings

def get_booking_details(db: Session, booking_id: int, current_user: User) -> Dict:
    """
    Get detailed booking information by ID.
    Includes ad details, client details, and freelancer details.
    """
    # Get the booking with all required relationships
    booking = db.query(Booking)\
        .join(Ad, Booking.ad_id == Ad.id)\
        .join(User, Booking.user_id == User.id)\
        .join(FreelancerProfile, Ad.freelancer_id == FreelancerProfile.id)\
        .filter(Booking.id == booking_id)\
        .options(
            joinedload(Booking.ad),
            joinedload(Booking.user),
            joinedload(Booking.payment)
        )\
        .first()
    
    if not booking:
        raise ValueError("Booking not found")
    
    # Get the freelancer profile for the current user
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == current_user.id).first()
    
    # Check if the current user is either the client or the freelancer
    is_client = booking.user_id == current_user.id
    is_freelancer = freelancer_profile and booking.ad.freelancer_id == freelancer_profile.id
    
    if not (is_client or is_freelancer):
        raise ValueError("Not authorized to view this booking")
    
    # Get the freelancer user
    freelancer_user = db.query(User).join(FreelancerProfile).filter(FreelancerProfile.id == booking.ad.freelancer_id).first()
    
    # Safely parse ad images
    ad_images = []
    if isinstance(booking.ad.images, str):
        try:
            parsed_images = json.loads(booking.ad.images)
            if isinstance(parsed_images, list):
                ad_images = parsed_images
            else:
                logger.warning("Parsed ad images is not a list", extra={"ad_id": booking.ad.id, "raw_images": booking.ad.images})
        except json.JSONDecodeError:
            logger.warning("Failed to decode ad images JSON string", extra={"ad_id": booking.ad.id, "raw_images": booking.ad.images})
    elif isinstance(booking.ad.images, list):
        ad_images = booking.ad.images
        
    # Convert to response format
    response_booking = {
        "id": str(booking.id),
        "ad_id": str(booking.ad_id),
        "user_id": str(booking.user_id),
        "payment_id": str(booking.payment_id) if booking.payment_id else None,
        "booking_date": booking.booking_date,
        "time_slot": booking.time_slot,
        "status": booking.status,
        "notes": booking.notes,
        "created_at": booking.created_at,
        "updated_at": booking.updated_at,
        "payment": booking.payment,
        "ad": {
            "id": str(booking.ad.id),
            "title": booking.ad.title,
            "description": booking.ad.description,
            "price": booking.ad.price,
            "categories": [cat.name for cat in booking.ad.categories],
            "freelancer_id": str(booking.ad.freelancer_id),
            "status": booking.ad.status,
            "travel_distance": booking.ad.travel_distance,
            "created_at": booking.ad.created_at,
            "updated_at": booking.ad.updated_at,
            "images": ad_images # Use the parsed images list
        },
        "client": {
            "id": str(booking.user.id),
            "clerk_id": booking.user.clerk_id,
            "email": booking.user.email,
            "first_name": booking.user.first_name,
            "last_name": booking.user.last_name,
            "profile_image_url": booking.user.profile_image_url,
            "is_active": booking.user.is_active,
            "created_at": booking.user.created_at,
            "updated_at": booking.user.updated_at
        },
        "freelancer": {
            "id": str(freelancer_user.id),
            "clerk_id": freelancer_user.clerk_id,
            "email": freelancer_user.email,
            "first_name": freelancer_user.first_name,
            "last_name": freelancer_user.last_name,
            "profile_image_url": freelancer_user.profile_image_url,
            "is_active": freelancer_user.is_active,
            "created_at": freelancer_user.created_at,
            "updated_at": freelancer_user.updated_at
        }
    }
    
    return response_booking

def update_booking_status(db: Session, booking_id: int, new_status: BookingStatus, current_user: User) -> Dict:
    """
    Update booking status based on allowed transitions.
    Only the freelancer associated with the booking's ad can update the status.
    Allowed transitions:
    - pending -> active
    - pending -> canceled
    - active -> completed
    - active -> canceled
    """
    logger.info("Attempting to update booking status", extra={
        "booking_id": booking_id,
        "new_status": new_status.value,
        "user_id": current_user.id
    })
    
    # Get the booking with all required relationships
    booking = db.query(Booking)\
        .join(Ad, Booking.ad_id == Ad.id)\
        .join(User, Booking.user_id == User.id)\
        .join(FreelancerProfile, Ad.freelancer_id == FreelancerProfile.id)\
        .filter(Booking.id == booking_id)\
        .options(
            joinedload(Booking.ad).joinedload(Ad.categories), # Load ad categories
            joinedload(Booking.user),
            joinedload(Booking.payment)
        )\
        .first()
    
    if not booking:
        logger.warning("Booking not found", extra={"booking_id": booking_id})
        raise ValueError("Booking not found")
    
    # Get the freelancer profile for the current user
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == current_user.id).first()
    
    # Check if the current user is the freelancer associated with the ad
    is_freelancer = freelancer_profile and booking.ad.freelancer_id == freelancer_profile.id
    
    if not is_freelancer:
        logger.warning("Unauthorized status update attempt", extra={
            "booking_id": booking_id,
            "user_id": current_user.id,
            "required_freelancer_id": booking.ad.freelancer_id
        })
        raise ValueError("Only the freelancer associated with this booking can update the status")

    current_status = booking.status
    logger.info("Current booking status", extra={
        "booking_id": booking_id,
        "current_status": current_status.value
    })

    # Check allowed transitions
    allowed_transitions = {
        BookingStatus.pending: [BookingStatus.active, BookingStatus.canceled],
        BookingStatus.active: [BookingStatus.completed, BookingStatus.canceled]
    }

    if current_status not in allowed_transitions or new_status not in allowed_transitions.get(current_status, []):
        logger.warning("Invalid status transition attempted", extra={
            "booking_id": booking_id,
            "current_status": current_status.value,
            "new_status": new_status.value
        })
        raise ValueError(f"Cannot change status from {current_status.value} to {new_status.value}")
    
    # Update the status
    booking.status = new_status
    db.commit()
    db.refresh(booking)
    logger.info("Booking status updated successfully", extra={
        "booking_id": booking_id,
        "new_status": new_status.value
    })
    
    # Get the freelancer user
    freelancer_user = db.query(User).join(FreelancerProfile).filter(FreelancerProfile.id == booking.ad.freelancer_id).first()
    
    # Ensure images are loaded correctly
    ad_images = json.loads(booking.ad.images) if isinstance(booking.ad.images, str) else booking.ad.images
    
    # Convert to response format (using FreelancerBookingResponse structure implicitly)
    response_booking = {
        "id": str(booking.id),
        "ad_id": str(booking.ad_id),
        "user_id": str(booking.user_id),
        "payment_id": str(booking.payment_id) if booking.payment_id else None,
        "booking_date": booking.booking_date,
        "time_slot": booking.time_slot,
        "status": booking.status,
        "notes": booking.notes,
        "created_at": booking.created_at,
        "updated_at": booking.updated_at,
        "payment": booking.payment, # Assuming PaymentResponse schema or similar
        "ad": {
            "id": str(booking.ad.id),
            "title": booking.ad.title,
            "description": booking.ad.description,
            "price": booking.ad.price,
            "categories": [cat.name for cat in booking.ad.categories], # Ensure categories are loaded and formatted
            "freelancer_id": str(booking.ad.freelancer_id),
            "status": booking.ad.status, # AdStatus
            "travel_distance": booking.ad.travel_distance,
            "created_at": booking.ad.created_at,
            "updated_at": booking.ad.updated_at,
            "images": ad_images # Use the loaded images
        },
        "client": {
            "id": str(booking.user.id),
            "clerk_id": booking.user.clerk_id,
            "email": booking.user.email,
            "first_name": booking.user.first_name,
            "last_name": booking.user.last_name,
            "profile_image_url": booking.user.profile_image_url,
            "is_active": booking.user.is_active,
            "created_at": booking.user.created_at,
            "updated_at": booking.user.updated_at
        },
        "freelancer": {
            "id": str(freelancer_user.id),
            "clerk_id": freelancer_user.clerk_id,
            "email": freelancer_user.email,
            "first_name": freelancer_user.first_name,
            "last_name": freelancer_user.last_name,
            "profile_image_url": freelancer_user.profile_image_url,
            "is_active": freelancer_user.is_active,
            "created_at": freelancer_user.created_at,
            "updated_at": freelancer_user.updated_at
        }
    }
    
    return response_booking

def cancel_booking(
    db: Session,
    booking_id: int,
    current_user: User
) -> BookingResponse:
    """
    Cancel a booking. Only the client or freelancer can cancel the booking.
    If the booking has a payment, it will be marked as refunded.
    """
    # Get the booking with all required relationships
    booking = db.query(Booking)\
        .join(Ad, Booking.ad_id == Ad.id)\
        .join(User, Booking.user_id == User.id)\
        .join(FreelancerProfile, Ad.freelancer_id == FreelancerProfile.id)\
        .filter(Booking.id == booking_id)\
        .options(
            joinedload(Booking.ad),
            joinedload(Booking.user),
            joinedload(Booking.payment)
        )\
        .first()
    
    if not booking:
        raise ValueError("Booking not found")
    
    # Check if the current user is either the client or the freelancer
    is_client = booking.user_id == current_user.id
    is_freelancer = booking.ad.freelancer_id == current_user.id
    
    if not (is_client or is_freelancer):
        raise ValueError("Not authorized to cancel this booking")
    
    # Check if the booking can be cancelled
    if booking.status == BookingStatus.canceled:
        raise ValueError("Booking is already cancelled")
    
    if booking.status == BookingStatus.completed:
        raise ValueError("Cannot cancel a completed booking")
    
    # If there's a payment, mark it as refunded
    if booking.payment:
        booking.payment.status = PaymentStatus.refunded
        db.commit()
    
    # Update booking status
    booking.status = BookingStatus.canceled
    db.commit()
    db.refresh(booking)
    
    return booking 