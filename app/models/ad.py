from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
from app.models.image import Image
from app.models.booking import Booking  # Add this import
from app.models.review import Review  # Add this import
from app.models.category import Category  # Add this import



class Ad(Base):
    __tablename__ = "ads"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)
    price = Column(Float, nullable=False)
    location = Column(String)
    service_area = Column(String)
    category_id = Column(Integer, ForeignKey("categories.id"))
    freelancer_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    images = relationship("Image", back_populates="ad")
    bookings = relationship("Booking", back_populates="ad")
    reviews = relationship("Review", back_populates="ad")
    # Relationship to User (use string-based relationship)
    freelancer = relationship("User", back_populates="ads")
    # Relationship to Category
    category = relationship("Category", back_populates="ads")