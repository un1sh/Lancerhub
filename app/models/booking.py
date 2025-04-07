from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text, func
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime
import enum

class BookingStatus(str, enum.Enum):
    pending = "pending"
    active = "active"
    completed = "completed"
    canceled = "canceled"

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    ad_id = Column(Integer, ForeignKey("ads.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True)
    booking_date = Column(DateTime, nullable=False)
    time_slot = Column(String, nullable=False)  # e.g., "09:00 AM"
    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.pending)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    ad = relationship("Ad", back_populates="bookings")
    user = relationship("User", back_populates="bookings")
    payment = relationship("Payment", back_populates="booking")
    review = relationship("Review", back_populates="booking", uselist=False, cascade="all, delete-orphan")