from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base

class Image(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, nullable=False)
    ad_id = Column(Integer, ForeignKey("ads.id"))

    # Relationship to Ad
    ad = relationship("Ad", back_populates="images") 