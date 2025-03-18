from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.models.freelancerprofile_category import freelancerprofile_category  # Import the association table

class FreelancerProfile(Base):
    __tablename__ = "freelancerprofiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    bio = Column(String, nullable=True)
    location = Column(String, nullable=True)  # Store as "lat,lng" string
    portfolio_url = Column(String, nullable=True)
    experience = Column(Integer, nullable=True)  # Store as an integer
    kyc_verified = Column(String, default="false", nullable=False)  # Store as a string ("pending", "approved", "rejected", or "false")
    rating = Column(Float, nullable=True)
    total_reviews = Column(Integer, nullable=True)

    # Relationship to User
    user = relationship("User", back_populates="freelancerprofile")

    # Relationship to Category
    categories = relationship("Category", secondary="freelancerprofile_category", back_populates="freelancerprofiles")