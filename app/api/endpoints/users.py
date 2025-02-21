from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Any
from app.api import deps
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.crud.user import user_crud

router = APIRouter()

@router.get("/me", response_model=UserResponse)
def get_current_user(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Get current user details"""
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.patch("/me", response_model=UserResponse)
def update_user(
    *,
    db: Session = Depends(deps.get_db),
    clerk_id: str,
    user_in: UserUpdate
) -> Any:
    """Update user details"""
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user = user_crud.update(db, db_obj=user, obj_in=user_in)
    return user

@router.get("/check/{clerk_id}")
def check_user_exists(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Check if user exists in database"""
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    return {"exists": user is not None}