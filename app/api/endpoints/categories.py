from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.models.category import Category
from app.models.freelancer_category import freelancer_category_association
from app.schemas.category import CategoryCreate, CategoryResponse
from app.core.security import get_current_user
from app.models.user import User
from app.utils.logger import logger
router = APIRouter()

@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(deps.get_db)) -> List[CategoryResponse]:
    """Fetch all categories"""
    logger.info("Fetching all categories")

    try:
        categories = db.query(Category).all()
        return categories
    except Exception as e:
        print(f"Error fetching categories: {str(e)}")
        logger.error(f"Error fetching categories: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/categories", response_model=CategoryResponse)
def create_category(
    category_in: CategoryCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(get_current_user)
) -> CategoryResponse:
    """Create a new category and map it to the current freelancer"""
    logger.info("Creating a new category", extra={"category_data": category_in.dict()})
    # Check if the category already exists
    existing_category = db.query(Category).filter(Category.name == category_in.name).first()
    if existing_category:
        logger.error("Category already exists", extra={"category_name": category_in.name})
        raise HTTPException(status_code=400, detail="Category already exists")

    # Create new category
    new_category = Category(name=category_in.name)
    db.add(new_category)
    db.commit()
    db.refresh(new_category)
    logger.info("Category created successfully", extra={"category_id": new_category.id})
    # Map the new category to the current freelancer
    freelancer_category = freelancer_category_association.insert().values(
        freelancer_profile_id=current_user.id,
        category_id=new_category.id
    )
    db.add(freelancer_category)
    db.commit()

    return new_category 