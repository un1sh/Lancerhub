from typing import Any
from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import DeclarativeBase

from app.db.base import Base

# Import all models here to ensure they are registered with SQLAlchemy
from app.models.user import User
from app.models.freelancer_profile import FreelancerProfile
from app.models.kyc import KYC
from app.models.ad import Ad
from app.models.booking import Booking, BookingStatus
from app.models.payment import Payment, PaymentStatus
from app.models.availability import FreelancerSpecificAvailability
from app.models.category import Category
from app.models.review import Review

# This ensures all models are registered with SQLAlchemy
__all__ = [
    "Base",
    "User",
    "FreelancerProfile",
    "KYC",
    "Ad",
    "Booking",
    "BookingStatus",
    "Payment",
    "PaymentStatus",
    "FreelancerSpecificAvailability",
    "Category",
    "Review"
]

@as_declarative()
class Base:
    id: Any
    __name__: str
    
    # Generate __tablename__ automatically
    @declared_attr
    def __tablename__(cls) -> str:
        return cls.__name__.lower() 