from sqlalchemy import Column, Integer, ForeignKey, String, Text
from sqlalchemy.orm import relationship
from app.db.base import Base

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    ad_id = Column(Integer, ForeignKey("ads.id"))
    comment = Column(Text, nullable=True)
    rating = Column(Integer, nullable=False)

    # Relationship to Ad
    ad = relationship("Ad", back_populates="reviews") 