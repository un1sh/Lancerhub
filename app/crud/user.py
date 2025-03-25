from typing import Optional
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from pydantic import HttpUrl
from app.utils.logger import logger

class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def get_by_clerk_id(self, db: Session, *, clerk_id: str) -> Optional[User]:
        logger.info("Getting user by clerk id", extra={"clerk_id": clerk_id})
        return db.query(User).filter(User.clerk_id == clerk_id).first()

    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        logger.info("Getting user by email", extra={"email": email})
        return db.query(User).filter(User.email == email).first()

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

    def get_by_freelancer_id(self, db: Session, freelancer_id: str) -> User:
        return db.query(User).filter(User.freelancer_id == freelancer_id).first()

user_crud = CRUDUser(User)