from sqlalchemy.orm import Session, joinedload
from app.models.kyc import KYC
from app.models.user import User
from app.schemas.kyc import KYCCreate, KYCStatusUpdate
from app.utils.logger import logger
from typing import List, Optional, Dict, Any
import datetime
from sqlalchemy import desc

class CRUDKYC:
    def create(self, db: Session, obj_in: KYCCreate, user_id: int) -> KYC:
        """Create a new KYC submission"""
        logger.info("Creating KYC", extra={"user_id": user_id})
        
        # Create a dictionary with all the fields from obj_in
        kyc_data = obj_in.dict()
        
        # Convert HttpUrl objects to strings
        if 'id_front_url' in kyc_data and hasattr(kyc_data['id_front_url'], '__str__'):
            kyc_data['id_front_url'] = str(kyc_data['id_front_url'])
        
        if 'id_back_url' in kyc_data and hasattr(kyc_data['id_back_url'], '__str__'):
            kyc_data['id_back_url'] = str(kyc_data['id_back_url'])
        
        if 'selfie_url' in kyc_data and kyc_data['selfie_url'] and hasattr(kyc_data['selfie_url'], '__str__'):
            kyc_data['selfie_url'] = str(kyc_data['selfie_url'])
        
        # Create the KYC object
        db_obj = KYC(
            user_id=user_id,
            **kyc_data,
            verification_status="pending",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        
        logger.info("KYC created successfully", extra={"kyc_id": db_obj.id})
        return db_obj
    
    def get_by_user_id(self, db: Session, user_id: int) -> Optional[KYC]:
        """Get the latest KYC submission for a user"""
        logger.info(f"Getting latest KYC record for user_id={user_id}")
        return db.query(KYC).filter(KYC.user_id == user_id).order_by(desc(KYC.created_at)).first()
    
    def get_by_id(self, db: Session, kyc_id: int) -> Optional[KYC]:
        """Get KYC record by id with user info"""
        logger.info(f"Getting KYC record by id={kyc_id}")
        return db.query(KYC).options(joinedload(KYC.user)).filter(KYC.id == kyc_id).first()
    
    def get_all(self, db: Session, skip: int = 0, limit: int = 100, status: Optional[str] = None) -> List[KYC]:
        """Get all KYC records with pagination and optional status filter"""
        logger.info(f"Getting KYC records with skip={skip}, limit={limit}, status={status}")
        
        query = db.query(KYC).options(joinedload(KYC.user))
        
        if status:
            query = query.filter(KYC.verification_status == status)
            
        return query.order_by(desc(KYC.created_at)).offset(skip).limit(limit).all()
    
    def count(self, db: Session, status: Optional[str] = None) -> int:
        """Count KYC records with optional status filter"""
        query = db.query(KYC)
        
        if status:
            query = query.filter(KYC.verification_status == status)
            
        return query.count()
    
    def update_status(self, db: Session, kyc_id: int, update_data: KYCStatusUpdate, admin_id: Optional[str] = None) -> Optional[KYC]:
        """Update KYC verification status"""
        logger.info(f"Updating KYC status for kyc_id={kyc_id}", extra={"status": update_data.status})
        
        kyc = self.get_by_id(db, kyc_id=kyc_id)
        if not kyc:
            logger.error(f"KYC record not found for id={kyc_id}")
            return None
        
        # Update fields
        kyc.verification_status = update_data.status
        kyc.updated_at = datetime.datetime.utcnow()
        kyc.reviewed_at = datetime.datetime.utcnow()
        
        if update_data.rejection_reason:
            kyc.rejection_reason = update_data.rejection_reason
            
        if admin_id:
            kyc.reviewed_by = admin_id
        
        # Update freelancer profile if KYC status changed and user has a freelancer profile
        if kyc.user and hasattr(kyc.user, 'freelancerprofile') and kyc.user.freelancerprofile:
            logger.info(f"Updating freelancer profile KYC verification status for user_id={kyc.user_id}")
            # Set kyc_verified to the same value as verification_status
            kyc.user.freelancerprofile.kyc_verified = update_data.status
        
        db.commit()
        db.refresh(kyc)
        
        logger.info(f"KYC status updated to {kyc.verification_status}", extra={"kyc_id": kyc_id})
        return kyc

kyc_crud = CRUDKYC() 