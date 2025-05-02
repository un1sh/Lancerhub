from typing import Optional
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from pydantic import HttpUrl
from app.utils.logger import logger
from app.models.freelancer_profile import FreelancerProfile

class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def get_by_id(self, db: Session, *, id: int) -> Optional[User]:
        logger.info("Getting user by id", extra={"id": id})
        return db.query(User).filter(User.id == id).first()

    def get_by_clerk_id(self, db: Session, *, clerk_id: str) -> Optional[User]:
        logger.info("Getting user by clerk id", extra={"clerk_id": clerk_id})
        return db.query(User).filter(User.clerk_id == clerk_id).first()

    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        logger.info("Getting user by email", extra={"email": email})
        return db.query(User).filter(User.email == email).first()

    def get_by_username(self, db: Session, *, username: str) -> Optional[User]:
        """Get a user by username."""
        logger.info("Getting user by username", extra={"username": username})
        return db.query(User).filter(User.username == username).first()

    def update(self, db: Session, *, db_obj: User, obj_in: UserUpdate) -> User:
        logger.info("Updating user", extra={"db_obj": db_obj, "obj_in": obj_in})
        update_data = obj_in.dict(exclude_unset=True)
        if "profile_image_url" in update_data and isinstance(update_data["profile_image_url"], HttpUrl):
            update_data["profile_image_url"] = str(update_data["profile_image_url"])
        for field in update_data:
            setattr(db_obj, field, update_data[field])
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("User updated successfully", extra={"db_obj": db_obj})
        return db_obj

    def get_user_by_freelancer_id(self, db: Session, freelancer_id: int) -> User:
        """
        Get user details by freelancer ID.
        
        Args:
            db: Database session
            freelancer_id: ID of the freelancer profile
            
        Returns:
            User object associated with the freelancer
            
        Raises:
            ValueError: If freelancer profile or user not found
        """
        # Get the freelancer profile
        freelancer = db.query(FreelancerProfile).filter(
            FreelancerProfile.id == freelancer_id
        ).first()
        
        if not freelancer:
            raise ValueError("Freelancer profile not found")
        
        # Get the user associated with the freelancer profile
        user = db.query(User).filter(
            User.id == freelancer.user_id
        ).first()
        
        if not user:
            raise ValueError("User not found")
        
        return user

user_crud = CRUDUser(User)