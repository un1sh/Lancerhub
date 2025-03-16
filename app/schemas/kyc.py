from pydantic import BaseModel
from datetime import date
from typing import Optional
from fastapi import UploadFile

class KYCCreate(BaseModel):
    full_name: str
    dob: date
    gender: str
    street: str
    city: str
    state: str
    zip: str
    country: str
    id_type: str
    id_number: str
    id_front: UploadFile  # Use UploadFile for file uploads
    id_back: UploadFile  # Use UploadFile for file uploads
    occupation: str
    source_of_funds: str

class KYCResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    dob: date
    gender: str
    street: str
    city: str
    state: str
    zip: str
    country: str
    id_type: str
    id_number: str
    id_front: str  # Store file path or URL
    id_back: str  # Store file path or URL
    occupation: str
    source_of_funds: str
    verification_status: str

    class Config:
        from_attributes = True 