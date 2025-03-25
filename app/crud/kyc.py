from sqlalchemy.orm import Session
from app.models.kyc import KYC
from app.schemas.kyc import KYCCreate
from app.utils.logger import logger

class CRUDKYC:
    def create(self, db: Session, obj_in: KYCCreate, user_id: int) -> KYC:
        logger.info("Creating KYC", extra={"obj_in": obj_in.dict(), "user_id": user_id})
        db_obj = KYC(
            user_id=user_id,
            full_name=obj_in.full_name,
            dob=obj_in.dob,
            gender=obj_in.gender,
            street=obj_in.street,
            city=obj_in.city,
            state=obj_in.state,
            zip=obj_in.zip,
            country=obj_in.country,
            id_type=obj_in.id_type,
            id_number=obj_in.id_number,
            id_front=obj_in.id_front,
            id_back=obj_in.id_back,
            occupation=obj_in.occupation,
            source_of_funds=obj_in.source_of_funds,
            verification_status="pending",
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("KYC created successfully", extra={"db_obj": db_obj})
        return db_obj

kyc_crud = CRUDKYC() 