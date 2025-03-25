from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload
from typing import Any, Union
from app.api import deps
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate, FreelancerProfileResponse, FreelancerDetailResponse
from app.crud.freelancerprofile import freelancerprofile_crud
from app.crud.user import user_crud
from app.models.freelancer_profile import FreelancerProfile, FreelancerCategory
from app.models.user import User
from app.models.category import Category
from app.models.ad import Ad
import traceback  # Import traceback for detailed error logging
from pydantic import HttpUrl, ValidationError
from app.utils.logger import logger
import json

router = APIRouter()

@router.get("/{clerk_id}", response_model=Union[bool, FreelancerProfileResponse])
def check_freelancer_profile(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Check if the user has a freelancer profile and return the profile if it exists"""
    logger.info("Checking freelancer profile", extra={"clerk_id": clerk_id})
    try:
        logger.info(f"Fetching user with clerk_id: {clerk_id}")
        user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
        if not user:
            logger.error("User not found", extra={"clerk_id": clerk_id})
            return JSONResponse(status_code=404, content={"error": "User not found"})

        # Ensure the user has a freelancer profile
        freelancer_profile = (
            db.query(FreelancerProfile)
            .options(joinedload(FreelancerProfile.freelancer_categories))
            .filter(FreelancerProfile.user_id == user.id)
            .first()
        )
        if not freelancer_profile:
            logger.error("Freelancer profile not found", extra={"clerk_id": clerk_id})
            return JSONResponse(status_code=404, content={"error": "Freelancer profile not found"})

        # Extract category names as a list of strings
        category_names = [category.category.name for category in freelancer_profile.freelancer_categories]
        
        # Convert kyc_verified to boolean
        kyc_status = True if freelancer_profile.kyc_verified == "verified" else False
        
        return FreelancerProfileResponse(
            id=str(freelancer_profile.id),
            user_id=str(freelancer_profile.user_id),
            freelancer_id=str(freelancer_profile.id),
            bio=freelancer_profile.bio,
            location=freelancer_profile.location,
            portfolio_url=freelancer_profile.portfolio_url,
            rating=freelancer_profile.rating,
            total_reviews=freelancer_profile.total_reviews,
            categories=category_names,
            kyc_verified=kyc_status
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
    logger.info("Creating a new freelancer profile", extra={"clerk_id": clerk_id})
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        logger.error("User not found", extra={"clerk_id": clerk_id})
        raise HTTPException(status_code=404, detail="User not found")
    if user.freelancerprofile:
        logger.error("Freelancer profile already exists", extra={"clerk_id": clerk_id})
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
    logger.info("Updating freelancer profile", extra={"clerk_id": clerk_id})
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        logger.error("User not found", extra={"clerk_id": clerk_id})
        raise HTTPException(status_code=404, detail="User not found")
    if not user.freelancerprofile:
        logger.error("Freelancer profile not found", extra={"clerk_id": clerk_id})
        raise HTTPException(status_code=404, detail="Freelancer profile not found")
    
    # Convert HttpUrl to string if necessary
    if profile_in.portfolio_url:
        try:
            profile_in.portfolio_url = HttpUrl(profile_in.portfolio_url)
        except ValidationError as e:
            logger.error("Invalid URL", extra={"clerk_id": clerk_id, "error": str(e)})
            raise HTTPException(status_code=400, detail=f"Invalid URL: {e}")

    # Update the freelancer profile
    updated_profile = freelancerprofile_crud.update(db, db_obj=user.freelancerprofile, obj_in=profile_in)
    logger.info("Freelancer profile updated successfully", extra={"clerk_id": clerk_id})
    # Extract category names as a list of strings
    category_names = [category.category.name for category in updated_profile.freelancer_categories]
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

@router.get("/profile/{freelancer_id}", response_model=FreelancerDetailResponse)
def fetch_freelancer_profile(
    freelancer_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Fetch detailed freelancer profile information including related data"""
    logger.info("Fetching detailed freelancer profile", extra={"freelancer_id": freelancer_id})
    try:
        # Query freelancer profile with all related data
        freelancer_profile = (
            db.query(FreelancerProfile)
            .options(
                joinedload(FreelancerProfile.user),  # Join user data
                joinedload(FreelancerProfile.freelancer_categories),  # Join categories
                joinedload(FreelancerProfile.ads)  # Join ads
            )
            .filter(FreelancerProfile.id == freelancer_id)
            .first()
        )

        if not freelancer_profile:
            logger.error("Freelancer profile not found", extra={"freelancer_id": freelancer_id})
            raise HTTPException(status_code=404, detail="Freelancer profile not found")

        # Extract category names
        category_names = [fc.category.name for fc in freelancer_profile.freelancer_categories]
        
        # Extract ads data
        ads_data = [{
            "id": str(ad.id),
            "title": ad.title,
            "description": ad.description,
            "price": ad.price,
            "status": ad.status,
            "created_at": ad.created_at,
            "images": json.loads(ad.images) if isinstance(ad.images, str) else (ad.images or [])
        } for ad in freelancer_profile.ads]

        # Extract user data
        user_data = {
            "id": str(freelancer_profile.user.id),
            "email": freelancer_profile.user.email,
            "name": f"{freelancer_profile.user.first_name} {freelancer_profile.user.last_name}".strip(),
            "is_active": freelancer_profile.user.is_active
        }

        return FreelancerDetailResponse(
            id=str(freelancer_profile.id),
            user=user_data,
            bio=freelancer_profile.bio,
            location=freelancer_profile.location,
            portfolio_url=freelancer_profile.portfolio_url,
            rating=freelancer_profile.rating,
            total_reviews=freelancer_profile.total_reviews,
            categories=category_names,
            kyc_verified=True if freelancer_profile.kyc_verified == "verified" else False,
            ads=ads_data
        )

    except Exception as e:
        logger.error(f"Error fetching freelancer profile details: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal server error")