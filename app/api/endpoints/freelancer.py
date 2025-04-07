from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload
from typing import Any, Union, List, Optional, Dict
from app.api import deps
from app.schemas.freelancer import (
    FreelancerProfileCreate,
    FreelancerProfileUpdate,
    FreelancerProfileResponse,
    FreelancerDetailResponse,
    FreelancerRatingsResponse,
    EnrichedAdResponse
)
from app.crud.user import user_crud
from app.crud.freelancer import freelancer_profile_crud
from app.crud.review import review_crud
from app.models.freelancer_profile import FreelancerProfile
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
            .options(joinedload(FreelancerProfile.categories))
            .filter(FreelancerProfile.user_id == user.id)
            .first()
        )
        if not freelancer_profile:
            logger.error("Freelancer profile not found", extra={"clerk_id": clerk_id})
            return JSONResponse(status_code=404, content={"error": "Freelancer profile not found"})

        # Extract category names as a list of strings
        category_names = [category.name for category in freelancer_profile.categories]
        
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
    
    # Use the correct create method
    freelancer_profile = freelancer_profile_crud.create_with_user(db=db, obj_in=profile_in, user_id=user.id)
    
    # Manually construct response if needed, or ensure create_with_user returns matching object
    # Assuming create_with_user returns the ORM object and needs formatting
    category_names = [category.name for category in freelancer_profile.categories]
    kyc_status = True if freelancer_profile.kyc_verified == "verified" else False

    return FreelancerProfileResponse(
        id=str(freelancer_profile.id),
        user_id=str(freelancer_profile.user_id),
        freelancer_id=str(freelancer_profile.id), # Use profile id as freelancer_id
        bio=freelancer_profile.bio,
        location=freelancer_profile.location,
        portfolio_url=str(freelancer_profile.portfolio_url) if freelancer_profile.portfolio_url else None,
        rating=freelancer_profile.rating,
        total_reviews=freelancer_profile.total_reviews,
        categories=category_names,
        kyc_verified=kyc_status
    )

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
    updated_profile = freelancer_profile_crud.update(db, db_obj=user.freelancerprofile, obj_in=profile_in)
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
    freelancer_id: int, 
    db: Session = Depends(deps.get_db)
) -> Any:
    """Fetch detailed freelancer profile information including aggregated ratings and enriched ad data by ID."""
    logger.info("API: Getting detailed freelancer profile by ID", extra={"freelancer_id": freelancer_id})
    
    # 1. Query freelancer profile by ID with related data (Keep this part)
    freelancer_profile = (
        db.query(FreelancerProfile)
        .options(
            joinedload(FreelancerProfile.user), 
            joinedload(FreelancerProfile.categories), 
            joinedload(FreelancerProfile.ads).joinedload(Ad.categories) # Eager load ads and their categories
        )
        .filter(FreelancerProfile.id == freelancer_id)
        .first()
    )

    if not freelancer_profile:
        logger.warning("API: Freelancer profile not found by ID", extra={"freelancer_id": freelancer_id})
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Freelancer profile not found")

    # 2. Get Overall Freelancer Ratings/Reviews
    freelancer_ratings_data = review_crud.get_freelancer_ratings(db=db, freelancer_id=freelancer_profile.id)
    overall_total_ratings = freelancer_ratings_data["total_ratings"]
    overall_average_rating = freelancer_ratings_data["average_rating"]
    logger.info("API: Fetched overall ratings for freelancer by ID", extra={
        "profile_id": freelancer_profile.id,
        "total_ratings": overall_total_ratings,
        "average_rating": overall_average_rating
    })

    # 3. Enrich Ads with their specific ratings
    enriched_ads = []
    if freelancer_profile.ads:
        for ad in freelancer_profile.ads:
            logger.debug("API: Processing ad for enrichment by ID", extra={"ad_id": ad.id})
            ad_ratings_data = review_crud.get_reviews_for_ad_with_stats(db=db, ad_id=ad.id)
            # Ensure ad.images is a list
            images = json.loads(ad.images) if isinstance(ad.images, str) else (ad.images or [])
            # Get ad-specific categories (already loaded)
            ad_category_names = [cat.name for cat in ad.categories]
            
            enriched_ads.append(EnrichedAdResponse(
                id=str(ad.id),
                title=ad.title,
                description=ad.description,
                price=ad.price,
                status=ad.status.value, # Use enum value
                created_at=ad.created_at,
                images=images, 
                categories=ad_category_names, # Use ad's categories
                total_ratings=ad_ratings_data["total_ratings"],
                average_rating=ad_ratings_data["average_rating"]
            ))
            logger.debug("API: Enriched ad data by ID", extra={"ad_id": ad.id, "total_ratings": ad_ratings_data["total_ratings"]})

    # 4. Construct Final Response Dictionary
    # Ensure user data matches UserBase schema expectation
    # Use the user object directly as UserBase is compatible
    user_data_for_response = freelancer_profile.user 
    
    response_data = {
        "id": str(freelancer_profile.id),
        "user": user_data_for_response, # Use loaded user object
        "bio": freelancer_profile.bio,
        "location": freelancer_profile.location,
        "portfolio_url": str(freelancer_profile.portfolio_url) if freelancer_profile.portfolio_url else None,
        "average_rating": overall_average_rating, # Use calculated overall average
        "total_ratings": overall_total_ratings, # Use calculated overall total
        "categories": [cat.name for cat in freelancer_profile.categories], # Extract names from profile categories
        "kyc_verified": freelancer_profile.kyc_verified == "verified", # Convert to bool
        "ads": enriched_ads # Use the list of enriched ad objects
    }
    
    logger.info("API: Returning detailed freelancer profile by ID", extra={"profile_id": response_data["id"]})
    # Pydantic will validate the dictionary against FreelancerDetailResponse
    return response_data

@router.get("/{freelancer_id}/ratings", response_model=FreelancerRatingsResponse)
def get_freelancer_ratings_endpoint(
    freelancer_id: int,
    db: Session = Depends(deps.get_db)
    # No authentication needed for viewing public ratings
) -> FreelancerRatingsResponse:
    """
    Get aggregated ratings and reviews for a specific freelancer.
    Public endpoint.
    """
    logger.info("API: Getting ratings for freelancer", extra={"freelancer_id": freelancer_id})
    
    # Optional: Check if freelancer profile exists (returns 404 if not)
    freelancer_profile = freelancer_profile_crud.get(db=db, id=freelancer_id)
    if not freelancer_profile:
        logger.warning("API: Freelancer profile not found for ratings", extra={"freelancer_id": freelancer_id})
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Freelancer profile not found.")
    
    # Call the CRUD method to get the ratings data (returns a dict)
    ratings_data = review_crud.get_freelancer_ratings(db=db, freelancer_id=freelancer_id)
    
    # Pydantic will validate and convert the dictionary to FreelancerRatingsResponse
    logger.info("API: Returning ratings data for freelancer", extra={
        "freelancer_id": freelancer_id,
        "total_ratings": ratings_data["total_ratings"],
        "average_rating": ratings_data["average_rating"]
    })
    return ratings_data

@router.get("/by-username/{username}", response_model=FreelancerDetailResponse)
def get_freelancer_by_username(
    username: str,
    db: Session = Depends(deps.get_db)
) -> FreelancerDetailResponse:
    """Get detailed freelancer profile by username, including aggregated ratings and enriched ad data."""
    logger.info("API: Getting detailed freelancer profile by username", extra={"username": username})
    
    # 1. Get Freelancer Profile (with user, categories, ads eagerly loaded)
    freelancer_profile = freelancer_profile_crud.get_by_username(db=db, username=username)
    if not freelancer_profile:
        logger.warning("API: Freelancer profile not found by username", extra={"username": username})
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Freelancer profile not found for this username.")
    
    # 2. Get Overall Freelancer Ratings/Reviews
    # Note: This fetches reviews again, could be optimized if performance is critical
    # by fetching all reviews once and then processing them.
    freelancer_ratings_data = review_crud.get_freelancer_ratings(db=db, freelancer_id=freelancer_profile.id)
    overall_total_ratings = freelancer_ratings_data["total_ratings"]
    overall_average_rating = freelancer_ratings_data["average_rating"]
    # We don't need the 'reviews' list from here for the main response structure

    logger.info("API: Fetched overall ratings for freelancer", extra={
        "username": username, 
        "profile_id": freelancer_profile.id,
        "total_ratings": overall_total_ratings,
        "average_rating": overall_average_rating
    })

    # 3. Enrich Ads with their specific ratings
    enriched_ads = []
    if freelancer_profile.ads:
        for ad in freelancer_profile.ads:
            logger.debug("API: Processing ad for enrichment", extra={"ad_id": ad.id})
            ad_ratings_data = review_crud.get_reviews_for_ad_with_stats(db=db, ad_id=ad.id)
            # Ensure ad.images is a list (already handled in get_by_username potentially)
            images = ad.images if isinstance(ad.images, list) else []
            enriched_ads.append(EnrichedAdResponse(
                id=str(ad.id),
                title=ad.title,
                description=ad.description,
                price=ad.price,
                status=ad.status.value, # Use enum value
                created_at=ad.created_at,
                images=images, 
                categories=[cat.name for cat in ad.categories], # Get categories for the specific ad
                total_ratings=ad_ratings_data["total_ratings"],
                average_rating=ad_ratings_data["average_rating"]
            ))
            logger.debug("API: Enriched ad data", extra={"ad_id": ad.id, "total_ratings": ad_ratings_data["total_ratings"]})

    # 4. Construct Final Response
    response_data = {
        "id": str(freelancer_profile.id),
        "user": freelancer_profile.user, # Assumes user is loaded and matches UserBase
        "bio": freelancer_profile.bio,
        "location": freelancer_profile.location,
        "portfolio_url": str(freelancer_profile.portfolio_url) if freelancer_profile.portfolio_url else None,
        "average_rating": overall_average_rating, # Use calculated overall average
        "total_ratings": overall_total_ratings, # Use calculated overall total
        "categories": [cat.name for cat in freelancer_profile.categories], # Extract names from profile categories
        "kyc_verified": freelancer_profile.kyc_verified == "verified", # Convert to bool
        "ads": enriched_ads # Use the list of enriched ad objects
    }
    
    logger.info("API: Returning detailed freelancer profile by username", extra={"username": username, "profile_id": response_data["id"]})
    # Pydantic will validate the dictionary against FreelancerDetailResponse
    return response_data