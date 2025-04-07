from typing import Generator
from app.db.session import SessionLocal
from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.models.user import User
from app.crud.user import user_crud
from app.utils.logger import logger

def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

def get_current_user(
    db: Session = Depends(get_db),
    user_id: str = Header(..., description="Clerk user ID")
) -> User:
    logger.info(f"Getting current user with Clerk ID: {user_id}")
    user = db.query(User).filter(User.clerk_id == user_id).first()
    if not user:
        logger.error(f"No user found with Clerk ID: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user
