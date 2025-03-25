from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Any
from app.api import deps
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.crud.user import user_crud
from app.utils.logger import logger
router = APIRouter()

@router.get("/me", response_model=UserResponse)
def get_current_user(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Get current user details"""
    logger.info("Getting current user details", extra={"clerk_id": clerk_id})
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        logger.error("User not found", extra={"clerk_id": clerk_id})
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": str(user.id),
        "clerk_id": user.clerk_id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "profile_image_url": user.profile_image_url,
        "username": user.username,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }

# @router.patch("/users/me", response_model=UserResponse)
# async def update_user_me(
#     *,
#     db: Session = Depends(deps.get_db),
#     clerk_id: str,
#     user_in: UserUpdate,
# ):
#     print(f"Searching for user with clerk_id: {clerk_id}")  # Log the clerk_id
#     user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
#     if not user:
#         print(f"User not found with clerk_id: {clerk_id}")  # Log if user is not found
#         raise HTTPException(status_code=404, detail="User not found")
#     updated_user = user_crud.update(db, db_obj=user, obj_in=user_in)
#     return {
#         "id": str(updated_user.id),
#         "clerk_id": updated_user.clerk_id,
#         "email": updated_user.email,
#         "first_name": updated_user.first_name,
#         "last_name": updated_user.last_name,
#         "profile_image_url": updated_user.profile_image_url,
#         "username": updated_user.username,
#     }

@router.get("/check/{clerk_id}")
def check_user_exists(
    clerk_id: str,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Check if user exists in database"""
    logger.info("Checking if user exists in database", extra={"clerk_id": clerk_id})
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        logger.error("User not found", extra={"clerk_id": clerk_id})
        raise HTTPException(status_code=404, detail="User not found")
    return {"exists": user is not None}