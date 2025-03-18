from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload
from typing import Any, Union
from app.api import deps
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate, FreelancerProfileResponse
from app.crud.freelancerprofile import freelancerprofile_crud
from app.crud.user import user_crud
from app.models.freelancerprofile import FreelancerProfile
import traceback  # Import traceback for detailed error logging

router = APIRouter()

@router.get("/{clerk_id}/freelancer-profile", response_model=Union[bool, FreelancerProfileResponse])
def check_freelancer_profile(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Check if the user has a freelancer profile and return the profile if it exists"""
    try:
        print(f"Fetching user with clerk_id: {clerk_id}")
        user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
        if not user:
            print("User not found")
            return JSONResponse(status_code=404, content={"error": "User not found"})

        # Ensure the user has a freelancer profile
        freelancer_profile = (
            db.query(FreelancerProfile)
            .options(joinedload(FreelancerProfile.categories))
            .filter(FreelancerProfile.user_id == user.id)
            .first()
        )
        if not freelancer_profile:
            print("Freelancer profile not found")
            return JSONResponse(status_code=404, content={"error": "Freelancer profile not found"})

        # Extract category names as a list of strings
        category_names = [category.name for category in freelancer_profile.categories]
        return FreelancerProfileResponse(
            id=freelancer_profile.id,
            user_id=freelancer_profile.user_id,
            bio=freelancer_profile.bio,
            location=freelancer_profile.location,
            portfolio_url=freelancer_profile.portfolio_url,
            rating=freelancer_profile.rating,
            total_reviews=freelancer_profile.total_reviews,
            categories=category_names,  # Pass the list of category names
            kyc_verified=freelancer_profile.kyc_verified  # Include the kyc_verified field
        )
    except Exception as e:
        # Log the error for debugging
        print(f"Error fetching freelancer profile: {str(e)}")
        traceback.print_exc()  # Print the full traceback for detailed debugging
        return JSONResponse(status_code=500, content={"error": "Internal server error"})

@router.post("/{clerk_id}/freelancer-profile", response_model=FreelancerProfileResponse)
def create_freelancer_profile(
    clerk_id: str,
    profile_in: FreelancerProfileCreate,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Create a new freelancer profile for the user"""
    print (FreelancerProfileResponse)
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.freelancerprofile:
        raise HTTPException(status_code=400, detail="Freelancer profile already exists")
    
    # Create the freelancer profile
    freelancer_profile = freelancerprofile_crud.create(db, obj_in=profile_in, user_id=user.id)
    return freelancer_profile

@router.patch("/{clerk_id}/freelancer-profile", response_model=FreelancerProfileResponse)
def update_freelancer_profile(
    clerk_id: str,
    profile_in: FreelancerProfileUpdate,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Update an existing freelancer profile for the user"""
    print("Received payload:", profile_in.dict())  # Log the received payload
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.freelancerprofile:
        raise HTTPException(status_code=404, detail="Freelancer profile not found")
    
    # Convert HttpUrl to string
    if profile_in.portfolio_url:
        profile_in.portfolio_url = str(profile_in.portfolio_url)

    # Update the freelancer profile
    updated_profile = freelancerprofile_crud.update(db, db_obj=user.freelancerprofile, obj_in=profile_in)
    # Extract category names as a list of strings
    category_names = [category.name for category in updated_profile.categories]
    return FreelancerProfileResponse(
        id=updated_profile.id,
        user_id=updated_profile.user_id,
        bio=updated_profile.bio,
        location=updated_profile.location,
        portfolio_url=updated_profile.portfolio_url,
        rating=updated_profile.rating,
        total_reviews=updated_profile.total_reviews,
        categories=category_names,  # Pass the list of category names
        kyc_verified=updated_profile.kyc_verified  # Include the kyc_verified field
    ) 