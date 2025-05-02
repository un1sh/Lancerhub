from typing import Generator, Optional
from app.db.session import SessionLocal
from fastapi import Depends, HTTPException, status, Header, Request
from sqlalchemy.orm import Session
from app.models.user import User
from app.crud.user import user_crud
from app.utils.logger import logger
from jose import jwt, JWTError
from app.core.config import settings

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

# Simple user authentication via X-User-ID header
def get_current_user_from_header(
    x_user_id: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    if not x_user_id:
        logger.error("No X-User-ID header provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication header required",
        )
        
    try:
        user_id = int(x_user_id)
    except ValueError:
        logger.error(f"Invalid user ID in header: {x_user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.error(f"No user found with ID: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return user

def get_current_user_from_token(
    request: Request,
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        logger.error("No Bearer token provided")
        raise credentials_exception
        
    token = auth_header.split("Bearer ")[1]
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            logger.error("No user_id found in token")
            raise credentials_exception
    except JWTError as e:
        logger.error(f"Error decoding JWT: {str(e)}")
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.error(f"No user found with ID: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user
