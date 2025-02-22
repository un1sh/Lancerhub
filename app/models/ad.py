from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum
from sqlalchemy.orm import relationship
from app.db.base_class import Base

class Ad(Base):
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)
    price = Column(Float)
    location = Column(String)
    service_area = Column(String)
    category_id = Column(Integer, ForeignKey("category.id"))
    user_id = Column(Integer, ForeignKey("user.id"))
    created_at = Column(DateTime)
    
    # Relationships
    images = relationship("Image", back_populates="ad")
    bookings = relationship("Booking", back_populates="ad")
    reviews = relationship("Review", back_populates="ad") 