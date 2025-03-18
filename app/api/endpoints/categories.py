from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.models.category import Category
from app.schemas.category import CategoryResponse

router = APIRouter()

@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(deps.get_db)) -> List[CategoryResponse]:
    """Fetch all categories"""
    try:
        categories = db.query(Category).all()
        return categories
    except Exception as e:
        print(f"Error fetching categories: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error") 