# Security utilities will go here

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.crud.user import user_crud

# Remove security scheme and authentication logic
def get_current_user(db: Session = Depends(get_db)) -> User:
    # Directly return a user without authentication
    user = db.query(User).first()  # Example: return the first user
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user found",
        )
    return user
