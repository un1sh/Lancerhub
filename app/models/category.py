from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.models.freelancerprofile_category import freelancerprofile_category  # Import the association table

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)  # The category name is the skill

    # Relationship to Ads
    ads = relationship("Ad", back_populates="category")

    # Relationship to FreelancerProfile
    freelancerprofiles = relationship("FreelancerProfile", secondary=freelancerprofile_category, back_populates="categories") 