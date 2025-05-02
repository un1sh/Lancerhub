from sqlalchemy import Column, Integer, String, Date, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from app.db.base import Base
import datetime
from sqlalchemy.dialects.postgresql import ENUM

# Use the existing verification_status enum type 
verification_status_enum = ENUM('pending', 'approved', 'rejected', name='verification_status', create_type=False)

class KYC(Base):
    __tablename__ = "kyc_verifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Personal info
    full_name = Column(String, nullable=False)
    dob = Column(Date, nullable=False)
    gender = Column(String, nullable=False)
    
    # Address info
    street = Column(String, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    zip = Column(String, nullable=False)
    country = Column(String, nullable=False)
    
    # Identity info
    id_type = Column(String, nullable=False)
    id_number = Column(String, nullable=False)
    id_front_url = Column(String, nullable=False)  # Cloudinary URL
    id_back_url = Column(String, nullable=False)   # Cloudinary URL
    selfie_url = Column(String, nullable=True)     # Cloudinary URL
    
    # Additional info
    occupation = Column(String, nullable=False)
    source_of_funds = Column(String, nullable=False)
    
    # Status - use the imported enum
    verification_status = Column(verification_status_enum, default="pending", nullable=False)
    rejection_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)
    
    # Admin fields (will be used by admin system later)
    reviewed_by = Column(String, nullable=True)  # Store admin ID who reviewed

    # Relationship to User
    user = relationship("User", back_populates="kyc") 