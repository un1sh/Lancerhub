from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.payment import PaymentStatus

class PaymentBase(BaseModel):
    payment_id: str
    amount: float
    currency: str = "USD"
    payment_method: str
    payment_details: Optional[str] = None

class PaymentCreate(BaseModel):
    payment_id: str
    amount: float
    status: PaymentStatus
    payment_method: str
    currency: str = "USD"
    payment_details: Optional[str] = None
    description: Optional[str] = None

class PaymentUpdate(BaseModel):
    status: Optional[PaymentStatus] = None
    payment_details: Optional[str] = None

class PaymentResponse(PaymentBase):
    id: int
    status: PaymentStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PaymentIntentCreate(BaseModel):
    ad_id: int
    amount: float
    currency: str = "usd"
    description: Optional[str] = None

    class Config:
        from_attributes = True 