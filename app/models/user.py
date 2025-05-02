from sqlalchemy import Column, Integer, String, DateTime, Boolean, text
from sqlalchemy.orm import relationship, backref
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    clerk_id = Column(String, unique=True, index=True, nullable=True)
    email = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String)
    last_name = Column(String)
    profile_image_url = Column(String)
    username = Column(String, unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=text('CURRENT_TIMESTAMP'))
    updated_at = Column(DateTime(timezone=True), server_default=text('CURRENT_TIMESTAMP'), onupdate=text('CURRENT_TIMESTAMP'))

    # Relationship to FreelancerProfile
    freelancerprofile = relationship("FreelancerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")

    # Relationship to KYC
    kyc = relationship("KYC", back_populates="user", uselist=False)

    # Relationship to Bookings
    bookings = relationship("Booking", back_populates="user", cascade="all, delete-orphan")

    # Relationships to availability tables
    specific_availability = relationship("FreelancerSpecificAvailability", back_populates="freelancer", lazy="select")

    # Relationship to Reviews
    reviews = relationship("Review", back_populates="user")

    # Chat relationship will be set up from the Message side