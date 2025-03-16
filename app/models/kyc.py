from sqlalchemy import Column, Integer, String, Date, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db.base import Base

class KYC(Base):
    __tablename__ = "kyc"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    full_name = Column(String, nullable=False)
    dob = Column(Date, nullable=False)
    gender = Column(String, nullable=False)
    street = Column(String, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    zip = Column(String, nullable=False)
    country = Column(String, nullable=False)
    id_type = Column(String, nullable=False)
    id_number = Column(String, nullable=False)
    id_front = Column(String, nullable=False)  # Store file path or URL
    id_back = Column(String, nullable=False)  # Store file path or URL
    occupation = Column(String, nullable=False)
    source_of_funds = Column(String, nullable=False)
    verification_status = Column(Enum("pending", "approved", "rejected", name="verification_status"), default="pending", nullable=False)

    # Relationship to User
    user = relationship("User", back_populates="kyc") 