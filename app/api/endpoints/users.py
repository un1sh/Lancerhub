from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Any
from app.api import deps
from app.schemas.user import UserCreate, UserResponse, UserUpdate, Token
from app.crud.user import user_crud
from app.utils.logger import logger
from app.models.freelancer_profile import FreelancerProfile
from app.core.security import create_access_token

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

@router.get("/by-freelancer/{freelancer_id}", response_model=UserResponse)
def get_user_by_freelancer_id(
    freelancer_id: int,
    db: Session = Depends(deps.get_db)
) -> Any:
    """
    Get user details by freelancer ID.
    """
    try:
        user = user_crud.get_user_by_freelancer_id(db, freelancer_id=freelancer_id)
        # Get freelancer profile to include location
        freelancer = db.query(FreelancerProfile).filter(
            FreelancerProfile.id == freelancer_id
        ).first()
        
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
            "location": freelancer.location if freelancer else None
        }
    except ValueError as e:
        if str(e) == "Freelancer profile not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Freelancer profile not found"
            )
        elif str(e) == "User not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    except Exception as e:
        logger.error(f"Error getting user by freelancer ID: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting user details"
        )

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

@router.post("/", response_model=UserResponse)
def create_user(
    *,
    db: Session = Depends(deps.get_db),
    user_in: UserCreate
):
    """
    Create a new user.
    """
    user = user_crud.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    user = user_crud.create(db=db, obj_in=user_in)
    return user

@router.get("/token/{user_id}", response_model=Token)
def get_token_for_testing(user_id: int, db: Session = Depends(deps.get_db)):
    """
    Get a token for testing purposes.
    This endpoint is for testing only and should be disabled in production.
    """
    user = user_crud.get_by_id(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    access_token = create_access_token(subject=user.id)
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    db: Session = Depends(deps.get_db)
) -> Any:
    """
    Get user details by ID.
    """
    logger.info(f"Getting user details for user_id={user_id}")
    
    try:
        user = user_crud.get_by_id(db, id=user_id)
        
        if not user:
            logger.error(f"User with ID {user_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check if user has a freelancer profile for location data
        location = None
        if user.freelancerprofile:
            location = user.freelancerprofile.location
        
        return {
            "id": user.id,
            "clerk_id": user.clerk_id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "profile_image_url": user.profile_image_url,
            "username": user.username,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
            "location": location
        }
    
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        
        logger.error(f"Error getting user details: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving user details"
        )