from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.api import deps
from app.schemas.kyc import KYCCreate, KYCResponse
from app.crud.kyc import kyc_crud
from app.crud.user import user_crud
import os
from datetime import date
from typing import Annotated, Any
import traceback  # Import traceback for detailed error logging
from app.utils.logger import logger

router = APIRouter()

# Define the directory to store uploaded files
UPLOAD_DIR = "uploads/kyc"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/{clerk_id}/kyc", response_model=KYCResponse)
async def submit_kyc(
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