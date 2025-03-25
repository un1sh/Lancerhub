from typing import Generator
from app.db.session import SessionLocal
from fastapi import Depends, HTTPException, status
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

def get_current_user(db: Session = Depends(get_db)) -> User:
    logger.info("Getting current user")
    # Directly return a user without authentication
    user = db.query(User).first()  # Example: return the first user
    if not user:
        logger.error("No user found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user found",
        )
    return user
