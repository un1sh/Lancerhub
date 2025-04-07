from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import PaymentCreate
import stripe
import logging
from app.models.user import User
from app.models.freelancer_profile import FreelancerProfile
from app.models.booking import Booking
from app.models.ad import Ad

logger = logging.getLogger(__name__)

def create_payment(db: Session, payment_in: PaymentCreate) -> Payment:
    """
    Create a new payment record in the database.
    """
    db_payment = Payment(
        payment_id=payment_in.payment_id,
        amount=payment_in.amount,
        currency=payment_in.currency,
        payment_method=payment_in.payment_method,
        payment_details=payment_in.payment_details
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    return db_payment

def get_payment(db: Session, payment_id: int) -> Optional[Payment]:
    """
    Get a payment by ID.
    """
    return db.query(Payment).filter(Payment.id == payment_id).first()

def get_payment_by_external_id(db: Session, external_payment_id: str) -> Optional[Payment]:
    """
    Get a payment by external payment ID (e.g., Stripe charge ID).
    """
    return db.query(Payment).filter(Payment.payment_id == external_payment_id).first()

def update_payment_status(db: Session, payment_id: int, status: str) -> Optional[Payment]:
    """
    Update the status of a payment.
    """
    payment = get_payment(db, payment_id)
    if payment:
        payment.status = status
        db.commit()
        db.refresh(payment)
    return payment

async def create_payment_intent(
    db: Session,
    amount: float,
    currency: str,
    customer_id: str,
    ad_id: int,
    freelancer_id: int,
    description: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a Stripe payment intent.
    
    Args:
        db: Database session
        amount: Amount in the base currency (e.g., dollars)
        currency: Currency code (e.g., "usd")
        customer_id: Stripe customer ID
        ad_id: ID of the ad being purchased
        freelancer_id: ID of the freelancer
        description: Optional description of the payment
        
    Returns:
        Dictionary containing payment intent details
    """
    try:
        # Create a PaymentIntent with the order amount and currency
        intent = stripe.PaymentIntent.create(
            amount=int(amount * 100),  # Convert to cents
            currency=currency,
            automatic_payment_methods={
                "enabled": True,
            },
            description=description,
            metadata={
                "ad_id": ad_id,
                "freelancer_id": freelancer_id,
                "customer_id": customer_id
            }
        )

        return {
            "client_secret": intent.client_secret,
            "id": intent.id,
            "amount": amount,
            "currency": currency,
            "status": intent.status
        }
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        raise ValueError(f"Failed to create payment intent: {str(e)}")

def get_freelancer_successful_payments(db: Session, clerk_id: str) -> List[Payment]:
    """
    Get all successful payments for a freelancer's bookings.
    """
    # First get the user by clerk_id
    user = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not user:
        raise ValueError("User not found")
    
    # Then get the freelancer profile
    freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user.id).first()
    if not freelancer_profile:
        raise ValueError("Freelancer profile not found")
    
    # Get all successful payments for the freelancer's bookings
    payments = db.query(Payment)\
        .join(Booking, Payment.id == Booking.payment_id)\
        .join(Ad, Booking.ad_id == Ad.id)\
        .filter(
            Ad.freelancer_id == freelancer_profile.id,
            Payment.status == PaymentStatus.completed
        )\
        .order_by(Payment.created_at.desc())\
        .all()
    
    return payments 