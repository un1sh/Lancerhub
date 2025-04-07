from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Dict
from datetime import datetime, date, timedelta
from app.models.availability import FreelancerSpecificAvailability
from app.schemas.availability import FreelancerSpecificAvailabilityCreate, BulkAvailabilityUpdate

def get_default_available_slots() -> List[str]:
    """
    Returns the default available time slots (9 AM to 6 PM).
    """
    slots = []
    for hour in range(9, 18):  # 9 AM to 6 PM
        slots.append(f"{hour:02d}:00")
    return slots

def get_available_slots(
    db: Session,
    freelancer_id: int,
    target_date: date
) -> List[str]:
    """
    Get available time slots for a freelancer on a specific date.
    Returns default slots (9 AM to 6 PM) if no specific availability is set.
    """
    # Get specific availability for the date
    specific_slots = db.query(FreelancerSpecificAvailability).filter(
        and_(
            FreelancerSpecificAvailability.freelancer_id == freelancer_id,
            FreelancerSpecificAvailability.date == target_date,
            FreelancerSpecificAvailability.is_available == True
        )
    ).all()
    
    # If there are specific availabilities, use those
    if specific_slots:
        return [slot.time_slot for slot in specific_slots]
    
    # Otherwise, return default slots
    return get_default_available_slots()

def set_specific_availability(
    db: Session,
    freelancer_id: int,
    availabilities: List[FreelancerSpecificAvailabilityCreate]
) -> List[FreelancerSpecificAvailability]:
    """
    Set specific day availability for a freelancer.
    This will replace all existing availabilities for the specified dates.
    """
    # Delete existing availabilities for the specified dates
    dates = [a.date for a in availabilities]
    db.query(FreelancerSpecificAvailability).filter(
        and_(
            FreelancerSpecificAvailability.freelancer_id == freelancer_id,
            FreelancerSpecificAvailability.date.in_(dates)
        )
    ).delete()
    
    # Create new availabilities
    db_availabilities = []
    for availability in availabilities:
        db_availability = FreelancerSpecificAvailability(
            freelancer_id=freelancer_id,
            **availability.dict()
        )
        db.add(db_availability)
        db_availabilities.append(db_availability)
    
    db.commit()
    for availability in db_availabilities:
        db.refresh(availability)
    
    return db_availabilities

def get_specific_availability(
    db: Session,
    freelancer_id: int,
    start_date: date,
    end_date: date
) -> Dict[str, List[FreelancerSpecificAvailability]]:
    """
    Get specific day availability for a freelancer within a date range.
    Returns a dictionary with dates as keys and lists of availability slots as values.
    """
    # Get all specific availabilities in the date range
    specific_availabilities = db.query(FreelancerSpecificAvailability).filter(
        and_(
            FreelancerSpecificAvailability.freelancer_id == freelancer_id,
            FreelancerSpecificAvailability.date >= start_date,
            FreelancerSpecificAvailability.date <= end_date
        )
    ).all()
    
    # Create a dictionary to store availabilities by date
    availabilities_by_date: Dict[str, List[FreelancerSpecificAvailability]] = {}
    
    # Add specific availabilities to the dictionary
    for availability in specific_availabilities:
        date_str = availability.date.isoformat()
        if date_str not in availabilities_by_date:
            availabilities_by_date[date_str] = []
        availabilities_by_date[date_str].append(availability)
    
    # Add default slots for dates without specific availabilities
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.isoformat()
        if date_str not in availabilities_by_date:
            # Create default slots for this date
            default_slots = []
            for time_slot in get_default_available_slots():
                default_slot = FreelancerSpecificAvailability(
                    id=0,  # Temporary ID for default slots
                    freelancer_id=freelancer_id,
                    date=current_date,
                    time_slot=time_slot,
                    is_available=True
                )
                default_slots.append(default_slot)
            availabilities_by_date[date_str] = default_slots
        
        current_date += timedelta(days=1)
    
    return availabilities_by_date

def set_bulk_availability(
    db: Session,
    freelancer_id: int,
    bulk_update: BulkAvailabilityUpdate
) -> List[FreelancerSpecificAvailability]:
    """
    Set bulk availability for multiple dates.
    Handles both marking slots as unavailable and available.
    """
    # Get unique dates from both available and unavailable slots
    unique_dates = {slot.date for slot in bulk_update.unavailable_slots + bulk_update.available_slots}
    
    # Delete existing availabilities for the specified dates
    db.query(FreelancerSpecificAvailability).filter(
        and_(
            FreelancerSpecificAvailability.freelancer_id == freelancer_id,
            FreelancerSpecificAvailability.date.in_(unique_dates)
        )
    ).delete()
    
    # Create new availabilities
    db_availabilities = []
    
    # Create sets of date-time pairs for quick lookup
    unavailable_pairs = {(slot.date, slot.time_slot) for slot in bulk_update.unavailable_slots}
    available_pairs = {(slot.date, slot.time_slot) for slot in bulk_update.available_slots}
    
    for target_date in unique_dates:
        # Get all default slots
        default_slots = get_default_available_slots()
        
        # Create availability entries for each time slot
        for time_slot in default_slots:
            # Determine if the slot should be available
            if (target_date, time_slot) in available_pairs:
                is_available = True
            elif (target_date, time_slot) in unavailable_pairs:
                is_available = False
            else:
                # If not in either set, use default availability
                is_available = True
            
            db_availability = FreelancerSpecificAvailability(
                freelancer_id=freelancer_id,
                date=target_date,
                time_slot=time_slot,
                is_available=is_available
            )
            db.add(db_availability)
            db_availabilities.append(db_availability)
    
    db.commit()
    for availability in db_availabilities:
        db.refresh(availability)
    
    return db_availabilities 