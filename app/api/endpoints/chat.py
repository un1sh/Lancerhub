from typing import List
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api import deps
from app.crud import chat as crud_chat
from app.crud.user import user_crud
from app.schemas.chat import ChatCreate, ChatResponse, ChatListResponse
from app.models.user import User
from app.models.freelancer_profile import FreelancerProfile

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/", response_model=ChatListResponse)
def get_user_chats(
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user_from_header),
    skip: int = 0,
    limit: int = 100
):
    """
    Get all chats for the current user.
    """
    logger.debug(f"Getting chats for user ID: {current_user.id}")
    try:
        chats = crud_chat.chat.get_user_chats(
            db=db, user_id=current_user.id, skip=skip, limit=limit
        )
        total = len(chats)
        logger.debug(f"Found {total} chats for user ID: {current_user.id}")
        return ChatListResponse(chats=chats, total=total)
    except Exception as e:
        logger.error(f"Error getting chats for user ID {current_user.id}: {str(e)}")
        raise

@router.post("/", response_model=ChatResponse)
def create_chat(
    chat_in: ChatCreate,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user_from_header)
):
    """
    Create new chat with another user.
    
    You can specify either:
    - participant2_id: Direct user ID to chat with
    - freelancer_id: ID of the freelancer profile (the backend will find the associated user)
    """
    try:
        # Determine the participant2_id based on input
        participant2_id = None
        
        if chat_in.participant2_id:
            participant2_id = chat_in.participant2_id
            logger.debug(f"Using provided participant2_id: {participant2_id}")
        
        elif chat_in.freelancer_id:
            # Get the user ID associated with this freelancer profile
            logger.debug(f"Looking up user for freelancer_id: {chat_in.freelancer_id}")
            
            # Query the FreelancerProfile to get the user_id
            freelancer_profile = db.query(FreelancerProfile).filter(
                FreelancerProfile.id == chat_in.freelancer_id
            ).first()
            
            if not freelancer_profile:
                logger.error(f"Freelancer profile with ID {chat_in.freelancer_id} not found")
                raise HTTPException(status_code=404, detail=f"Freelancer with ID {chat_in.freelancer_id} not found")
            
            participant2_id = freelancer_profile.user_id
            logger.debug(f"Resolved freelancer_id {chat_in.freelancer_id} to user_id {participant2_id}")
        
        else:
            logger.error("Neither participant2_id nor freelancer_id provided")
            raise HTTPException(status_code=400, detail="You must provide either participant2_id or freelancer_id")
        
        # Check if participant2 exists
        participant2 = db.query(User).filter(User.id == participant2_id).first()
        if not participant2:
            logger.error(f"User with ID {participant2_id} not found")
            raise HTTPException(status_code=404, detail=f"User with ID {participant2_id} not found")
        
        # Don't allow creating a chat with yourself
        if current_user.id == participant2_id:
            logger.error(f"User ID {current_user.id} tried to create a chat with themselves")
            raise HTTPException(status_code=400, detail="Cannot create a chat with yourself")
            
        # Check if chat already exists
        existing_chat = crud_chat.chat.get_by_participants(
            db=db,
            participant1_id=current_user.id,
            participant2_id=participant2_id
        )
        if existing_chat:
            logger.debug(f"Chat already exists with ID: {existing_chat.id}")
            return existing_chat

        # Create a new ChatCreate object with the resolved participant2_id
        updated_chat_in = ChatCreate(participant2_id=participant2_id)
        
        chat = crud_chat.chat.create_with_participants(
            db=db, obj_in=updated_chat_in, participant1_id=current_user.id
        )
        logger.debug(f"Created new chat with ID: {chat.id}")
        return chat
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating chat: {str(e)}")
        raise

@router.get("/{chat_id}", response_model=ChatResponse)
def get_chat(
    chat_id: int,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user_from_header)
):
    """
    Get chat by ID.
    """
    logger.debug(f"Getting chat with ID: {chat_id} for user ID: {current_user.id}")
    try:
        chat = crud_chat.chat.get(db=db, id=chat_id)
        if not chat:
            logger.warning(f"Chat with ID {chat_id} not found")
            raise HTTPException(status_code=404, detail="Chat not found")
        if chat.participant1_id != current_user.id and chat.participant2_id != current_user.id:
            logger.warning(f"User ID {current_user.id} not authorized to access chat ID {chat_id}")
            raise HTTPException(status_code=403, detail="Not enough permissions")
        logger.debug(f"Successfully retrieved chat with ID: {chat_id}")
        return chat
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat with ID {chat_id}: {str(e)}")
        raise 