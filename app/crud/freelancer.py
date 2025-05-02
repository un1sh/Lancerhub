from sqlalchemy.orm import Session, joinedload # Import joinedload
from typing import Optional, List, Union, Dict, Any
import json # Import json
from sqlalchemy import func, desc # Import func for sum and desc for ordering

from app.crud.base import CRUDBase
from app.crud.user import user_crud # Import user_crud
from app.models.freelancer_profile import FreelancerProfile
from app.models.category import Category
from app.models.ad import Ad # Import Ad
from app.models.kyc import KYC # Import KYC
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate, AdBase # Added AdBase if used in create/update implicitly
from app.models.freelancer_category import freelancer_category_association # Added
from app.utils.logger import logger
from app.models.booking import Booking, BookingStatus # Import Booking models
from app.models.payment import Payment, PaymentStatus

class CRUDFreelancerProfile(CRUDBase[FreelancerProfile, FreelancerProfileCreate, FreelancerProfileUpdate]):
    
    def get_by_user_id(self, db: Session, *, user_id: int) -> Optional[FreelancerProfile]:
        logger.info("Getting freelancer profile by user_id", extra={"user_id": user_id})
        profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user_id).first()
        
        # Ensure kyc_verified has a valid value
        if profile and profile.kyc_verified is None:
            profile.kyc_verified = "not verified"
            db.commit()
            db.refresh(profile)
            logger.info("Updated null kyc_verified value", extra={"user_id": user_id})
        
        return profile
        
    def get_by_username(self, db: Session, *, username: str) -> Optional[FreelancerProfile]:
        """Get freelancer profile by username, eagerly loading related data."""
        logger.info("Getting freelancer profile by username", extra={"username": username})
        
        # 1. Find user by username
        user = user_crud.get_by_username(db, username=username)
        if not user:
            logger.info("User not found for username", extra={"username": username})
            return None
            
        logger.info("Found user for freelancer profile search", extra={"username": username, "user_id": user.id})

        # 2. Find freelancer profile by user_id and eager load
        freelancer_profile = (
            db.query(FreelancerProfile)
            .filter(FreelancerProfile.user_id == user.id)
            .options(
                joinedload(FreelancerProfile.user), 
                joinedload(FreelancerProfile.categories),
                joinedload(FreelancerProfile.ads) # Eager load ads
            )
            .first()
        )
        
        # Ensure kyc_verified has a valid value
        if freelancer_profile and freelancer_profile.kyc_verified is None:
            freelancer_profile.kyc_verified = "not verified"
            db.commit()
            db.refresh(freelancer_profile)
            logger.info("Updated null kyc_verified value", extra={"username": username})
        
        # Log finding the profile (or not)
        if freelancer_profile:
             logger.info("Found freelancer profile by username", extra={"username": username, "profile_id": freelancer_profile.id})
        else:
            logger.info("No freelancer profile found for user", extra={"username": username, "user_id": user.id})
            
        return freelancer_profile
        
    def get(self, db: Session, id: int) -> Optional[FreelancerProfile]: # Changed id type hint to int if it's always int
        logger.info("Getting freelancer profile by id", extra={"id": id})
        # Use options for consistency if details are needed, otherwise simple query is fine
        profile = db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()
        
        # Ensure kyc_verified has a valid value
        if profile and profile.kyc_verified is None:
            profile.kyc_verified = "not verified"
            db.commit()
            db.refresh(profile)
            logger.info("Updated null kyc_verified value", extra={"profile_id": profile.id})
        
        return profile

    def _get_kyc_status(self, db: Session, user_id: int) -> str:
        """
        Fetch the KYC status directly from the kyc_verifications table.
        Returns "not verified" if no KYC record exists.
        """
        logger.info("Getting KYC status from kyc_verifications table", extra={"user_id": user_id})
        
        # Get the most recent KYC record for this user
        kyc = db.query(KYC).filter(KYC.user_id == user_id).order_by(desc(KYC.created_at)).first()
        
        if not kyc:
            logger.info("No KYC record found for user", extra={"user_id": user_id})
            return "not verified"
        
        logger.info(f"Found KYC record with status: {kyc.verification_status}", extra={"user_id": user_id, "kyc_id": kyc.id})
        return kyc.verification_status

    def create_with_user(self, db: Session, *, obj_in: FreelancerProfileCreate, user_id: int) -> FreelancerProfile:
        """Create a new freelancer profile, handling categories and KYC verification status."""
        logger.info("Creating new freelancer profile", extra={"user_id": user_id})
        
        # Check KYC status
        kyc_status = self._get_kyc_status(db, user_id)
        
        # Create dict of Freelancer Profile data excluding category_names
        data = {k: v for k, v in obj_in.dict().items() if k != 'category_names'}
        data['user_id'] = user_id
        data['kyc_verified'] = kyc_status
        
        # Create new Freelancer Profile
        db_obj = FreelancerProfile(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        
        # Handle categories if provided
        if obj_in.category_names:
            self.associate_categories(db, freelancer_profile=db_obj, category_names=obj_in.category_names)
            # We need to commit again after associations if associate_categories doesn't commit
            db.commit()
            db.refresh(db_obj) # Refresh again to load categories relationship if needed
        
        logger.info("Freelancer profile created successfully", extra={"profile_id": db_obj.id})
        return db_obj

    def update(self, db: Session, *, db_obj: FreelancerProfile, obj_in: Union[FreelancerProfileUpdate, Dict[str, Any]]) -> FreelancerProfile:
        """Update a freelancer profile with proper KYC status handling."""
        logger.info("Updating freelancer profile", extra={"profile_id": db_obj.id})
        
        # Check if we need to update KYC status from the table
        if isinstance(obj_in, dict) and 'kyc_verified' not in obj_in:
            obj_in['kyc_verified'] = self._get_kyc_status(db, db_obj.user_id)
        elif isinstance(obj_in, FreelancerProfileUpdate) and obj_in.kyc_verified is None:
            obj_in.kyc_verified = self._get_kyc_status(db, db_obj.user_id)
        
        # Call base class update method
        return super().update(db, db_obj=db_obj, obj_in=obj_in)

    def associate_categories(self, db: Session, *, freelancer_profile: FreelancerProfile, category_names: List[str]):
        logger.info("Associating categories", extra={
            "profile_id": freelancer_profile.id,
            "categories": category_names
        })
        updated_categories = []
        for category_name in category_names:
            lowercase_name = category_name.lower().strip()
            if not lowercase_name: continue # Skip empty names
            category = db.query(Category).filter(Category.name == lowercase_name).first()
            if not category:
                category = Category(name=lowercase_name)
                db.add(category)
                # Commit each new category or commit all at the end
                db.commit() 
                db.refresh(category)
                logger.info("Created new category", extra={"category_name": lowercase_name, "category_id": category.id})
            updated_categories.append(category)
        
        freelancer_profile.categories = updated_categories
        # Commit handled outside or here if needed
        logger.info("Finished associating categories", extra={"profile_id": freelancer_profile.id, "category_count": len(updated_categories)})
        # No return needed, modifies the object directly

    def remove(self, db: Session, *, id: int) -> FreelancerProfile:
        # Use the base class remove method which handles logging and deletion
        logger.info("Attempting to remove freelancer profile", extra={"id": id})
        removed_obj = super().remove(db, id=id)
        logger.info("Freelancer profile removed successfully", extra={"id": id})
        return removed_obj

    def get_dashboard_stats(self, db: Session, *, freelancer_id: int) -> dict:
        """Calculate and return dashboard statistics for a freelancer."""
        logger.info("Calculating dashboard stats", extra={"freelancer_id": freelancer_id})

        # 1. Total Services (Ads)
        total_services = db.query(Ad).filter(Ad.freelancer_id == freelancer_id).count()
        logger.info("Counted total services", extra={"freelancer_id": freelancer_id, "count": total_services})

        # 2. Active Bookings (including Pending)
        active_bookings = (
            db.query(Booking)
            .join(Ad, Booking.ad_id == Ad.id)
            .filter(
                Ad.freelancer_id == freelancer_id,
                # Count both active and pending bookings
                Booking.status.in_([BookingStatus.active, BookingStatus.pending]) 
            )
            .count()
        )
        logger.info("Counted active and pending bookings", extra={"freelancer_id": freelancer_id, "count": active_bookings})

        # 3. Total Earnings
        # Sum payment amounts linked to completed bookings for this freelancer's ads
        total_earnings_query = (
            db.query(func.sum(Payment.amount).label("total"))
            .join(Booking, Payment.id == Booking.payment_id)
            .join(Ad, Booking.ad_id == Ad.id)
            .filter(
                Ad.freelancer_id == freelancer_id,
                Booking.status == BookingStatus.completed, # Only count earnings from completed bookings
                Payment.status == PaymentStatus.completed # Ensure payment was successful
            )
            .scalar() # Get the single sum value
        )
        total_earnings = total_earnings_query if total_earnings_query is not None else 0.0
        logger.info("Calculated total earnings", extra={"freelancer_id": freelancer_id, "total": total_earnings})

        return {
            "totalServices": total_services,
            "activeBookings": active_bookings,
            "totalEarnings": round(total_earnings, 2) # Round to 2 decimal places
        }

    def sync_kyc_status(self, db: Session, *, user_id: int) -> Optional[FreelancerProfile]:
        """
        Sync KYC verification status from kyc_verifications table to freelancer profile.
        Call this when KYC status changes.
        """
        logger.info("Syncing KYC status for freelancer profile", extra={"user_id": user_id})
        
        # Get freelancer profile
        profile = self.get_by_user_id(db, user_id=user_id)
        if not profile:
            logger.warning("No freelancer profile found for user", extra={"user_id": user_id})
            return None
        
        # Get current KYC status directly from the verification table
        kyc = db.query(KYC).filter(KYC.user_id == user_id).order_by(desc(KYC.created_at)).first()
        
        if kyc:
            logger.info(f"Found KYC record with status: {kyc.verification_status}", 
                      extra={"user_id": user_id, "kyc_id": kyc.id})
            kyc_status = kyc.verification_status
        else:
            logger.info("No KYC record found for user, setting status to 'not verified'", 
                      extra={"user_id": user_id})
            kyc_status = "not verified"
        
        # Update the status
        profile.kyc_verified = kyc_status
        db.commit()
        db.refresh(profile)
        
        logger.info("KYC status synced for freelancer profile", extra={
            "user_id": user_id, 
            "profile_id": profile.id, 
            "kyc_status": kyc_status
        })
        
        return profile

freelancer_profile_crud = CRUDFreelancerProfile(FreelancerProfile) 