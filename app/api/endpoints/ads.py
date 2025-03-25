from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.crud.ad import ad_crud
from app.schemas.ad import AdResponse, AdCreateRequest, AdCreate
from app.models.user import User
from app.models.category import Category
from app.models.freelancer_profile import FreelancerProfile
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

    logger.info("Creating a new ad", extra={"ad_data": ad_dict, "user_id": current_user.id})

    # Ensure freelancer exists
    freelancer = db.query(FreelancerProfile).filter(FreelancerProfile.id == ad_dict["freelancer_id"]).first()
    if not freelancer:
        raise HTTPException(status_code=400, detail="Freelancer does not exist")

    # Fetch categories from DB
    category_objects = db.query(Category).filter(Category.name.in_(ad_dict["categories"])).all()
    category_ids = [category.id for category in category_objects]

    logger.info("Mapped categories", extra={"category_ids": category_ids})

    # Store the image URLs and categories in the database
    ad = ad_crud.create(db, obj_in=ad_dict, freelancer_id=ad_dict["freelancer_id"], image_paths=ad_dict["image_urls"], categories=category_objects)
    logger.info("Ad created successfully", extra={"ad_id": ad.id})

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
        images=ad.images,
        categories=[cat.name for cat in category_objects]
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

@router.get("/freelancer/{freelancer_id}", response_model=list[AdResponse])
def get_ads_by_freelancer(
    freelancer_id: str,
    db: Session = Depends(deps.get_db)
):
    """Get all ads for a specific freelancer"""
    return ad_crud.get_by_freelancer(db, freelancer_id=freelancer_id) 