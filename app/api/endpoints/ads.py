from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form, Header
from sqlalchemy.orm import Session
from typing import List, Optional
from app.api import deps
from app.crud.ad import ad_crud
from app.schemas.ad import AdResponse, AdCreateRequest, AdCreate, AdUpdate
from app.models.user import User
from app.models.category import Category
from app.models.freelancer_profile import FreelancerProfile
from app.models.ad import Ad
from app.utils.logger import logger
import os
import json
from app.schemas.ad import AdStatus

router = APIRouter()

@router.post("/create", response_model=AdResponse)
async def create_ad(
    ad_data: AdCreateRequest,  # Expect JSON body
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """Create a new ad with image URLs"""
    ad_dict = ad_data.dict()
    
    # Convert travel_distance to int
    ad_dict["travel_distance"] = int(ad_dict["travel_distance"])

    logger.info("Starting ad creation API", extra={
        "ad_data": ad_dict,
        "user_id": current_user.id,
        "categories": ad_dict["categories"]
    })

    # Ensure freelancer exists
    freelancer = db.query(FreelancerProfile).filter(FreelancerProfile.id == ad_dict["freelancer_id"]).first()
    if not freelancer:
        logger.error("Freelancer not found", extra={"freelancer_id": ad_dict["freelancer_id"]})
        raise HTTPException(status_code=400, detail="Freelancer does not exist")

    # Store the image URLs and categories in the database
    logger.info("Calling CRUD create method", extra={
        "categories": ad_dict["categories"],
        "image_urls": ad_dict["image_urls"]
    })
    
    ad = ad_crud.create(
        db, 
        obj_in=ad_dict, 
        freelancer_id=ad_dict["freelancer_id"], 
        image_paths=ad_dict["image_urls"], 
        categories=ad_dict["categories"]
    )
    
    logger.info("Ad created successfully in API", extra={
        "ad_id": ad.id,
        "categories": [cat.name for cat in ad.categories]
    })

    # Ensure images is a list
    images = json.loads(ad.images) if isinstance(ad.images, str) else ad.images

    return AdResponse(
        id=str(ad.id),
        title=ad.title,
        description=ad.description,
        price=ad.price,
        freelancer_id=str(ad.freelancer_id),
        created_at=ad.created_at,
        updated_at=ad.updated_at,
        status=ad.status,
        travel_distance=ad.travel_distance,
        images=images,
        categories=[cat.name for cat in ad.categories]
    )

@router.get("/my-ads", response_model=List[AdResponse])
def get_my_ads(
    *,
    db: Session = Depends(deps.get_db),
    user_id: str = Header(..., alias="user-id", description="User ID from Clerk")
) -> List[AdResponse]:
    """Get all ads for the current freelancer"""
    try:
        return ad_crud.get_ads_by_freelancer_clerk_id(db, clerk_id=user_id)
    except ValueError as e:
        if str(e) == "User not found":
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )
        elif str(e) == "Freelancer profile not found":
            raise HTTPException(
                status_code=404,
                detail="Freelancer profile not found"
            )
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@router.get("/{ad_id}", response_model=AdResponse)
def get_ad(ad_id: int, db: Session = Depends(deps.get_db)):
    """Get ad details"""
    ad = ad_crud.get_by_id(db, ad_id=ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")

    # Ensure images is a list
    images = json.loads(ad.images) if isinstance(ad.images, str) else ad.images

    return AdResponse(
        id=str(ad.id),
        title=ad.title,
        description=ad.description,
        price=ad.price,
        freelancer_id=str(ad.freelancer_id),
        created_at=ad.created_at,
        updated_at=ad.updated_at,
        status=ad.status,
        travel_distance=ad.travel_distance,
        images=images,
        categories=[cat.name for cat in ad.categories]
    )

@router.delete("/{ad_id}", status_code=204)
def delete_ad(
    ad_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """Delete an ad. Only the owner can delete their own ad."""
    # Get the freelancer profile for the current user
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == current_user.id).first()
    if not freelancer_profile:
        raise HTTPException(status_code=403, detail="Not authorized to delete this ad")

    try:
        # Delete the ad using the CRUD method
        deleted = ad_crud.delete(db, ad_id=ad_id, freelancer_id=freelancer_profile.id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Ad not found")
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))

    return None

@router.patch("/{ad_id}", response_model=AdResponse)
def update_ad(
    ad_id: int,
    ad_update: AdUpdate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """Update an ad. Only the owner can update their own ad."""
    logger.info("Starting ad update API", extra={
        "ad_id": ad_id,
        "update_data": ad_update.dict(exclude_unset=True)
    })
    
    # Get the freelancer profile for the current user
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == current_user.id).first()
    if not freelancer_profile:
        logger.error("Freelancer profile not found", extra={"user_id": current_user.id})
        raise HTTPException(status_code=403, detail="Not authorized to update this ad")

    try:
        # Update the ad using the CRUD method
        logger.info("Calling CRUD update method", extra={
            "ad_id": ad_id,
            "update_data": ad_update.dict(exclude_unset=True)
        })
        
        updated_ad = ad_crud.update(db, ad_id=ad_id, freelancer_id=freelancer_profile.id, obj_in=ad_update)
        if not updated_ad:
            logger.error("Ad not found", extra={"ad_id": ad_id})
            raise HTTPException(status_code=404, detail="Ad not found")
            
        # Ensure images is a list
        images = json.loads(updated_ad.images) if isinstance(updated_ad.images, str) else updated_ad.images
        
        logger.info("Ad updated successfully in API", extra={
            "ad_id": ad_id,
            "categories": [cat.name for cat in updated_ad.categories]
        })
        
        return AdResponse(
            id=str(updated_ad.id),
            title=updated_ad.title,
            description=updated_ad.description,
            price=updated_ad.price,
            freelancer_id=str(updated_ad.freelancer_id),
            created_at=updated_ad.created_at,
            updated_at=updated_ad.updated_at,
            status=updated_ad.status,
            travel_distance=updated_ad.travel_distance,
            images=images,
            categories=[cat.name for cat in updated_ad.categories]
        )
    except ValueError as e:
        logger.error("Error updating ad", extra={"ad_id": ad_id, "error": str(e)})
        raise HTTPException(status_code=403, detail=str(e))

@router.get("/", response_model=List[AdResponse])
def get_ads(
    category: Optional[str] = None,
    db: Session = Depends(deps.get_db)
):
    """Get all ads, optionally filtered by category. No authentication required."""
    logger.info("Fetching ads", extra={"category": category})
    
    query = db.query(Ad)
    
    if category:
        # If category is provided, filter ads by category name
        query = query.join(Ad.categories).filter(Category.name == category)
        logger.info("Filtering ads by category", extra={"category": category})
    
    ads = query.all()
    
    # Convert database models to AdResponse format
    response_ads = []
    for ad in ads:
        # Convert images from JSON string to list if needed
        images = json.loads(ad.images) if isinstance(ad.images, str) else ad.images
        
        response_ads.append(AdResponse(
            id=str(ad.id),
            title=ad.title,
            description=ad.description,
            price=ad.price,
            freelancer_id=str(ad.freelancer_id),
            created_at=ad.created_at,
            updated_at=ad.updated_at,
            status=ad.status,
            travel_distance=ad.travel_distance,
            images=images,
            categories=[cat.name for cat in ad.categories]
        ))
    
    logger.info("Found ads", extra={"count": len(response_ads)})
    return response_ads 