from app.db.base_class import Base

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