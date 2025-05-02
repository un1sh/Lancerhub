from pydantic import BaseModel, HttpUrl, EmailStr, validator
from datetime import date, datetime
from typing import Optional, List

# For validating URLs
class CloudinaryURL(BaseModel):
    url: HttpUrl
    
    @validator('url')
    def must_be_cloudinary(cls, v, values, **kwargs):
        if not str(v).startswith(('https://res.cloudinary.com/', 'http://res.cloudinary.com/')):
            raise ValueError('URL must be from Cloudinary domain')
        return v

# Base schema with common fields
class KYCBase(BaseModel):
    # Personal info
    full_name: str
    dob: date
    gender: str
    
    # Address info
    street: str
    city: str
    state: str
    zip: str
    country: str
    
    # Identity info
    id_type: str
    id_number: str
    
    # Additional info
    occupation: str
    source_of_funds: str

# User submission schema
class KYCCreate(KYCBase):
    # Identity document URLs (Cloudinary)
    id_front_url: HttpUrl
    id_back_url: HttpUrl
    selfie_url: Optional[HttpUrl] = None
    
    class Config:
        from_attributes = True
        
    def dict(self, *args, **kwargs):
        # Get the original dictionary
        data = super().dict(*args, **kwargs)
        
        # Convert HttpUrl objects to strings
        if 'id_front_url' in data:
            data['id_front_url'] = str(data['id_front_url'])
        
        if 'id_back_url' in data:
            data['id_back_url'] = str(data['id_back_url'])
        
        if 'selfie_url' in data and data['selfie_url']:
            data['selfie_url'] = str(data['selfie_url'])
            
        return data

# Status update schema
class KYCStatusUpdate(BaseModel):
    status: str
    rejection_reason: Optional[str] = None
    reviewed_by: Optional[str] = None

# Status check response
class KYCStatusResponse(BaseModel):
    verification_status: str
    rejection_reason: Optional[str] = None
    submitted_at: datetime

# Full KYC detail response
class KYCResponse(KYCBase):
    id: int
    user_id: int
    verification_status: str
    id_front_url: str
    id_back_url: str
    selfie_url: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None

    class Config:
        from_attributes = True

# Basic KYC info for list response
class KYCBasicInfo(BaseModel):
    id: int
    user_id: int
    full_name: str
    verification_status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# List response for admin
class KYCListResponse(BaseModel):
    total: int
    items: List[KYCBasicInfo] 