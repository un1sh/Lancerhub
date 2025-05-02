from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from app.api import deps
from app.schemas.kyc import KYCCreate, KYCResponse, KYCStatusResponse
from app.crud.kyc import kyc_crud
from app.crud.user import user_crud
from app.models.user import User
import os
from datetime import date, datetime
from typing import Annotated, Any
import traceback  # Import traceback for detailed error logging
from app.utils.logger import logger
from app.core.config import settings
from pydantic import HttpUrl

router = APIRouter()

# Define the directory to store uploaded files
UPLOAD_DIR = "uploads/kyc"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/submit", response_model=KYCResponse, status_code=status.HTTP_201_CREATED)
def submit_kyc(
    *,
    kyc_in: KYCCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Submit KYC verification documents and information.
    """
    try:
        logger.info("Processing KYC submission", extra={"user_id": current_user.id})
        
        # Check if user has already submitted KYC
        existing_kyc = kyc_crud.get_by_user_id(db, user_id=current_user.id)
        if existing_kyc and existing_kyc.verification_status == "pending":
            logger.warning("User already has a pending KYC verification", extra={"user_id": current_user.id})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You already have a pending KYC verification"
            )
            
        # Verify that URLs are from trusted domains (Cloudinary)
        validate_cloudinary_urls(kyc_in)
            
        # Create KYC record
        kyc = kyc_crud.create(db, obj_in=kyc_in, user_id=current_user.id)
        logger.info("KYC submission successful", extra={"kyc_id": kyc.id, "user_id": current_user.id})
        
        return kyc
        
    except ValueError as e:
        logger.error(f"Validation error in KYC submission: {str(e)}", extra={"user_id": current_user.id})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error submitting KYC: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An error occurred while processing your KYC submission")


@router.get("/status", response_model=KYCStatusResponse)
def get_kyc_status(
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get the status of the current user's KYC verification.
    """
    logger.info("Getting KYC status", extra={"user_id": current_user.id})
    
    # Get the latest KYC submission for the user
    kyc = kyc_crud.get_by_user_id(db, user_id=current_user.id)
    
    if not kyc:
        logger.info("No KYC submission found", extra={"user_id": current_user.id})
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No KYC verification has been submitted"
        )
    
    # Return the status response
    return KYCStatusResponse(
        verification_status=kyc.verification_status,
        rejection_reason=kyc.rejection_reason if kyc.verification_status == "rejected" else None,
        submitted_at=kyc.created_at
    )


# Helper Functions
def validate_cloudinary_urls(kyc_data: KYCCreate) -> None:
    """
    Validate that all image URLs are from Cloudinary.
    """
    cloudinary_domain = "res.cloudinary.com"
    
    # Validate front ID URL
    front_url = str(kyc_data.id_front_url)
    if cloudinary_domain not in front_url:
        raise ValueError("ID front image must be hosted on Cloudinary")
        
    # Validate back ID URL
    back_url = str(kyc_data.id_back_url)
    if cloudinary_domain not in back_url:
        raise ValueError("ID back image must be hosted on Cloudinary")
        
    # Validate selfie URL if provided
    if kyc_data.selfie_url:
        selfie_url = str(kyc_data.selfie_url)
        if cloudinary_domain not in selfie_url:
            raise ValueError("Selfie image must be hosted on Cloudinary")

@router.post("/{clerk_id}/kyc", response_model=KYCResponse)
async def submit_kyc_old(
    clerk_id: str,
    full_name: Annotated[str, Form()],
    dob: Annotated[date, Form()],
    gender: Annotated[str, Form()],
    street: Annotated[str, Form()],
    city: Annotated[str, Form()],
    state: Annotated[str, Form()],
    zip: Annotated[str, Form()],
    country: Annotated[str, Form()],
    id_type: Annotated[str, Form()],
    id_number: Annotated[str, Form()],
    occupation: Annotated[str, Form()],
    source_of_funds: Annotated[str, Form()],
    id_front: UploadFile = File(...),
    id_back: UploadFile = File(...),
    db: Session = Depends(deps.get_db)
) -> Any:
    """Submit KYC details for the user"""
    try:
        logger.info(f"Processing KYC for clerk_id: {clerk_id}")
        
        # Fetch the user
        user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
        if not user:
            logger.error("User not found", extra={"clerk_id": clerk_id})
            raise HTTPException(status_code=404, detail="User not found")
        if user.kyc:
            logger.error("KYC already submitted", extra={"clerk_id": clerk_id})
            raise HTTPException(status_code=400, detail="KYC already submitted")

        # Save uploaded files
        id_front_path = os.path.join(UPLOAD_DIR, f"{clerk_id}_id_front.{id_front.filename.split('.')[-1]}")
        id_back_path = os.path.join(UPLOAD_DIR, f"{clerk_id}_id_back.{id_back.filename.split('.')[-1]}")

        with open(id_front_path, "wb") as buffer:
            buffer.write(await id_front.read())
        with open(id_back_path, "wb") as buffer:
            buffer.write(await id_back.read())

        logger.info(f"Files saved: {id_front_path}, {id_back_path}")

        # Create the KYC record
        kyc_in = KYCCreate(
            full_name=full_name,
            dob=dob,
            gender=gender,
            street=street,
            city=city,
            state=state,
            zip=zip,
            country=country,
            id_type=id_type,
            id_number=id_number,
            id_front=id_front_path,
            id_back=id_back_path,
            occupation=occupation,
            source_of_funds=source_of_funds,
            verification_status="pending"
        )
        kyc = kyc_crud.create(db, obj_in=kyc_in, user_id=user.id)
        logger.info("KYC record created successfully", extra={"clerk_id": clerk_id})
        return kyc
    except Exception as e:
        # Log the error for debugging
        logger.error(f"Error submitting KYC: {str(e)}")
        traceback.print_exc()  # Print the full traceback for detailed debugging
        raise HTTPException(status_code=500, detail="Internal server error") 