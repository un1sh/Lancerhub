from sqlalchemy import Column, Integer, String, ForeignKey, Date, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.base_class import Base

class FreelancerSpecificAvailability(Base):
    """
    Stores specific day availability overrides for a freelancer.
    This allows freelancers to modify their availability for specific dates.
    """
    __tablename__ = "freelancer_specific_availability"

    id = Column(Integer, primary_key=True, index=True)
    freelancer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    time_slot = Column(String, nullable=False)  # Format: "HH:MM"
    is_available = Column(Boolean, default=True)
    
    # Relationship with User model
    freelancer = relationship("User", back_populates="specific_availability")
    
    # Ensure unique combination of freelancer, date, and time slot
    __table_args__ = (
        UniqueConstraint('freelancer_id', 'date', 'time_slot', name='uix_freelancer_date_time'),
    ) 