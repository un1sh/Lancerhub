from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    clerk_id = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    profile_image_url = Column(String)
    username = Column(String, unique=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship to Ads (use string-based relationship)
    ads = relationship("Ad", back_populates="freelancer", lazy="select") 

    # Relationship to FreelancerProfile
    freelancerprofile = relationship("FreelancerProfile", back_populates="user", uselist=False, lazy="select")

    # Relationship to KYC
    kyc = relationship("KYC", back_populates="user", uselist=False)