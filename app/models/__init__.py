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
from app.models.admin_user import AdminUser
from app.models.chat import Chat
from app.models.message import Message

# This ensures all models are registered with SQLAlchemy
__all__ = [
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
    "Review",
    "AdminUser",
    "Chat",
    "Message"
]

# No need for additional configuration - we'll use string references in the models