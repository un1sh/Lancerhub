from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import stripe
from app.utils.logger import logger
import json
import os
from datetime import datetime

from app.api import deps
from app.schemas.payment import PaymentCreate, PaymentResponse, PaymentIntentCreate
from app.crud import payment as payment_crud
from app.models.user import User
from app.models.payment import PaymentStatus
from app.core.config import settings
from app.models.ad import Ad
from fastapi import status
from app.models.booking import Booking

router = APIRouter()

# Initialize Stripe with your secret key from settings
stripe.api_key = settings.STRIPE_SECRET_KEY

@router.post("/create-payment-intent")
async def create_payment_intent(
    payment_data: PaymentIntentCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Create a payment intent for a booking.
    """
    try:
        # Get the ad to verify price and get freelancer ID
        ad = db.query(Ad).filter(Ad.id == payment_data.ad_id).first()
        if not ad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ad not found"
            )

        # Verify the amount matches the ad price
        if payment_data.amount != ad.price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount does not match ad price"
            )

        # Create payment intent using CRUD function
        payment_intent = await payment_crud.create_payment_intent(
            db=db,
            amount=payment_data.amount,
            currency=payment_data.currency,
            customer_id=current_user.clerk_id,
            ad_id=payment_data.ad_id,
            freelancer_id=ad.freelancer_id,
            description=payment_data.description
        )

        return {
            "clientSecret": payment_intent["client_secret"],
            "paymentIntentId": payment_intent["id"]
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/confirm", response_model=PaymentResponse)
async def confirm_payment(
    *,
    db: Session = Depends(deps.get_db),
    payment_intent_id: str,
    current_user: User = Depends(deps.get_current_user)
) -> PaymentResponse:
    """
    Confirm a payment and store the transaction details.
    """
    try:
        # Retrieve the payment intent
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        if intent.status != "succeeded":
            raise HTTPException(
                status_code=400,
                detail="Payment has not been completed"
            )

        # Create payment record in database
        payment_in = PaymentCreate(
            payment_id=intent.id,
            amount=float(intent.amount) / 100,  # Convert from cents
            currency=intent.currency,
            payment_method="stripe",
            status=PaymentStatus.completed,
            payment_details=json.dumps({
                "stripe_payment_intent_id": intent.id,
                "payment_method": intent.payment_method_types[0],
                "payment_status": intent.status
            })
        )

        payment = payment_crud.create_payment(db, payment_in=payment_in)
        payment.status = PaymentStatus.completed
        db.commit()
        
        return payment

    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Payment failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Payment confirmation error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while confirming the payment"
        )

@router.post("/booking/{booking_id}/payment", response_model=PaymentResponse)
async def create_booking_payment(
    booking_id: int,
    payment_data: PaymentCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Create a payment for a booking.
    """
    try:
        # Get the booking
        booking = db.query(Booking).filter(Booking.id == booking_id).first()
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )

        # Verify the amount matches the booking amount
        if payment_data.amount != booking.amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount does not match booking amount"
            )

        # Create payment record
        payment_in = PaymentCreate(
            payment_id=f"bk_{booking_id}_{datetime.now().timestamp()}",
            amount=payment_data.amount,
            currency=payment_data.currency,
            payment_method=payment_data.payment_method,
            payment_details=json.dumps({
                "booking_id": booking_id,
                "description": payment_data.description
            })
        )

        payment = payment_crud.create_payment(db, payment_in=payment_in)
        payment.status = payment_data.status
        db.commit()

        return payment

    except Exception as e:
        logger.error(f"Error creating payment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/freelancer/successful-payments", response_model=List[PaymentResponse])
async def get_freelancer_successful_payments(
    *,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> List[PaymentResponse]:
    """
    Get all successful payments for the current freelancer's bookings.
    """
    try:
        payments = payment_crud.get_freelancer_successful_payments(
            db=db,
            clerk_id=current_user.clerk_id
        )
        return payments
    except ValueError as e:
        if str(e) == "User not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        elif str(e) == "Freelancer profile not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Freelancer profile not found"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        ) 