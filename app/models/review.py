from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime
from sqlalchemy.sql import func

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    rating = Column(Float, nullable=False) # Changed to Float for potential half-star ratings
    comment = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)
    
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, unique=True) # Ensure one review per booking
    ad_id = Column(Integer, ForeignKey("ads.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False) # User who wrote the review
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    booking = relationship("Booking", back_populates="review")
    ad = relationship("Ad", back_populates="reviews")
    user = relationship("User", back_populates="reviews") 