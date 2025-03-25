from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, ForeignKey
from app.db.base import Base

class FreelancerCategory(Base):
    __tablename__ = "freelancerprofile_category"

    freelancerprofile_id = Column(Integer, ForeignKey("freelancerprofiles.id"), primary_key=True)
    category_id = Column(Integer, ForeignKey("categories.id"), primary_key=True)

    freelancerprofile = relationship("FreelancerProfile", back_populates="freelancer_categories")
    category = relationship("Category", back_populates="freelancer_categories") 