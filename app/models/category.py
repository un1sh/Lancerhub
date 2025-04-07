from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.models.associations import ad_category_association  # Import from the new module
from app.models.freelancer_category import freelancer_category_association

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)  # The category name is the skill

    # Relationship to Ads
    ads = relationship("Ad", secondary=ad_category_association, back_populates="categories")
    
    # Relationship to FreelancerProfile
    freelancer_profiles = relationship("FreelancerProfile", secondary=freelancer_category_association, back_populates="categories") 