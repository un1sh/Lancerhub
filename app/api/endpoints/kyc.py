from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.api import deps
from app.schemas.kyc import KYCCreate, KYCResponse
from app.crud.kyc import kyc_crud
from app.crud.user import user_crud
import os
from datetime import date
from typing import Annotated, Any

router = APIRouter()

# Define the directory to store uploaded files
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/{clerk_id}/kyc", response_model=KYCResponse)
async def submit_kyc(
    clerk_id: str,
    kyc_in: KYCCreate,  # Receive the entire KYC payload as a single object
    db: Session = Depends(deps.get_db)
) -> Any:
    """Submit KYC details for the user"""
    user = user_crud.get_by_clerk_id(db, clerk_id=clerk_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.kyc:
        raise HTTPException(status_code=400, detail="KYC already submitted")

    # Save uploaded files
    id_front_path = os.path.join(UPLOAD_DIR, f"{clerk_id}_id_front.{kyc_in.id_front.filename.split('.')[-1]}")
    id_back_path = os.path.join(UPLOAD_DIR, f"{clerk_id}_id_back.{kyc_in.id_back.filename.split('.')[-1]}")

    with open(id_front_path, "wb") as buffer:
        buffer.write(await kyc_in.id_front.read())
    with open(id_back_path, "wb") as buffer:
        buffer.write(await kyc_in.id_back.read())

    # Create the KYC record
    kyc = kyc_crud.create(db, obj_in=kyc_in, user_id=user.id)
    return kyc 