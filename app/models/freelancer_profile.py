from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, text
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.models.freelancer_category import freelancer_category_association

class FreelancerProfile(Base):
    __tablename__ = "freelancerprofiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bio = Column(String, nullable=True)
    location = Column(String, nullable=True)  # Store as "lat,lng" string
    portfolio_url = Column(String, nullable=True)
    experience = Column(String, nullable=True)
    kyc_verified = Column(String, default="not verified")
    rating = Column(Float, default=0.0)
    total_reviews = Column(Integer, default=0)

    # Relationship to User
    user = relationship("User", back_populates="freelancerprofile")

    # Relationship to Category
    categories = relationship("Category", secondary=freelancer_category_association, back_populates="freelancer_profiles")

    # Relationship to Ad
    ads = relationship("Ad", back_populates="freelancer", cascade="all, delete-orphan")