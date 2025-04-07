from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
from enum import Enum as PyEnum
import json


class AdStatus(PyEnum):
    active = "active"
    on_hold = "on hold"
    inactive = "inactive"

class Ad(Base):
    __tablename__ = "ads"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)
    price = Column(Float, nullable=False)
    freelancer_id = Column(Integer, ForeignKey("freelancerprofiles.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    status = Column(Enum(AdStatus), default=AdStatus.active, nullable=False)
    travel_distance = Column(Integer)
    images = Column(Text)  # Store image paths as a JSON string
    
    # Relationships
    bookings = relationship("Booking", back_populates="ad")
    reviews = relationship("Review", back_populates="ad", cascade="all, delete-orphan")
    # Relationship to User (use string-based relationship)
    freelancer = relationship("FreelancerProfile", back_populates="ads")
    # Relationship to Category
    categories = relationship("Category", secondary="ad_category_association", back_populates="ads", cascade="all, delete")