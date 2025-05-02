from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import List, Optional
import traceback
import json

from app.api import deps
from app.schemas.ad import AdResponse
from app.models.ad import Ad
from app.models.category import Category
from app.models.freelancer_profile import FreelancerProfile
from app.models.user import User
from app.utils.logger import logger

router = APIRouter()

@router.get("/ads", response_model=List[AdResponse])
def search_ads(
    query: Optional[str] = Query(None, description="Search query for title, description or category"),
    category: Optional[str] = Query(None, description="Filter by specific category"),
    min_price: Optional[float] = Query(None, description="Minimum price filter", ge=0),
    max_price: Optional[float] = Query(None, description="Maximum price filter", ge=0),
    db: Session = Depends(deps.get_db)
) -> List[AdResponse]:
    """
    Search ads based on title, description, and categories.
    Optionally filter by specific category and price range.
    """
    logger.info("Searching ads", extra={
        "query": query, 
        "category": category,
        "min_price": min_price,
        "max_price": max_price
    })
    
    try:
        # Start with base query, joining freelancer and loading categories
        ads_query = (
            db.query(Ad)
            .options(
                joinedload(Ad.freelancer), # Load freelancer details if needed by response
                joinedload(Ad.categories)   # Always load categories for filtering/response
            )
        )

        # Apply text search filter if query is provided
        if query:
            search_filter = or_(
                Ad.title.ilike(f"%{query}%"),
                Ad.description.ilike(f"%{query}%"),
                # Join categories only when needed for text search on category name
                Ad.categories.any(Category.name.ilike(f"%{query}%")) 
            )
            ads_query = ads_query.filter(search_filter)

        # Apply specific category filter if provided
        if category:
             # Join categories only when needed for category filter
            ads_query = ads_query.join(Ad.categories).filter(Category.name == category)
            
        # Apply price filters
        if min_price is not None:
            logger.info(f"Applying min_price filter: {min_price}")
            ads_query = ads_query.filter(Ad.price >= min_price)
        
        if max_price is not None:
            logger.info(f"Applying max_price filter: {max_price}")
            ads_query = ads_query.filter(Ad.price <= max_price)

        # Execute query
        ads = ads_query.all()

        # Format response
        results = []
        for ad in ads:
            # Get category names
            category_names = [cat.name for cat in ad.categories]
            
            # Parse images
            images = json.loads(ad.images) if isinstance(ad.images, str) else (ad.images or [])
            
            results.append(AdResponse(
                id=str(ad.id),
                title=ad.title,
                description=ad.description,
                price=ad.price,
                freelancer_id=str(ad.freelancer_id),
                status=ad.status,
                travel_distance=ad.travel_distance,
                created_at=ad.created_at,
                updated_at=ad.updated_at,
                images=images,
                categories=category_names
            ))

        logger.info(f"Found {len(results)} ads matching search criteria")
        return results

    except Exception as e:
        logger.error(f"Error searching ads: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error searching ads")