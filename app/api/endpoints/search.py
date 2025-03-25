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
    query: str = Query(None, description="Search query for title, description or category"),
    category: Optional[str] = Query(None, description="Filter by specific category"),
    db: Session = Depends(deps.get_db)
) -> List[AdResponse]:
    """
    Search ads based on title, description, and categories.
    Optionally filter by specific category.
    """
    logger.info("Searching ads", extra={"query": query, "category": category})
    
    try:
        # Start with base query
        ads_query = (
            db.query(Ad)
            .join(Ad.freelancer)  # Join with FreelancerProfile using the relationship
            .options(
                joinedload(Ad.freelancer),  # Load the freelancer relationship
                joinedload(Ad.categories)    # Load the categories relationship
            )
        )

        # Apply search filters if query is provided
        if query:
            search_filter = or_(
                Ad.title.ilike(f"%{query}%"),
                Ad.description.ilike(f"%{query}%"),
                Category.name.ilike(f"%{query}%")
            )
            ads_query = ads_query.join(Ad.categories).filter(search_filter)

        # Apply category filter if provided
        if category:
            ads_query = ads_query.join(Ad.categories).filter(Category.name == category)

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