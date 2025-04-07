from sqlalchemy.orm import Session, joinedload # Import joinedload
from typing import Optional, List
import json # Import json

from app.crud.base import CRUDBase
from app.crud.user import user_crud # Import user_crud
from app.models.freelancer_profile import FreelancerProfile
from app.models.category import Category
from app.models.ad import Ad # Import Ad
from app.models.kyc import KYC # Added
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate, AdBase # Added AdBase if used in create/update implicitly
from app.models.freelancer_category import freelancer_category_association # Added
from app.utils.logger import logger

class CRUDFreelancerProfile(CRUDBase[FreelancerProfile, FreelancerProfileCreate, FreelancerProfileUpdate]):
    
    def get_by_user_id(self, db: Session, *, user_id: int) -> Optional[FreelancerProfile]:
        # Placeholder for actual implementation if needed
        logger.info("Getting freelancer profile by user_id", extra={"user_id": user_id})
        return db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user_id).first()
        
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
        
        if freelancer_profile:
             logger.info("Found freelancer profile by username", extra={"username": username, "profile_id": freelancer_profile.id})
             # Ensure ads.images are loaded as lists if stored as JSON
             if freelancer_profile.ads:
                 for ad in freelancer_profile.ads:
                     if isinstance(ad.images, str):
                         try:
                             ad.images = json.loads(ad.images)
                         except json.JSONDecodeError:
                             ad.images = []
                             logger.warning("Failed to decode ad images JSON", extra={"ad_id": ad.id})
        else:
            logger.info("No freelancer profile found for user", extra={"username": username, "user_id": user.id})

        return freelancer_profile
        
    def get(self, db: Session, id: int) -> Optional[FreelancerProfile]: # Changed id type hint to int if it's always int
        logger.info("Getting freelancer profile by id", extra={"id": id})
        # Use options for consistency if details are needed, otherwise simple query is fine
        return db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()

    def _get_kyc_status(self, db: Session, user_id: int) -> str:
        """Fetch the KYC status for a given user."""
        logger.info("Getting KYC status for user", extra={"user_id": user_id})
        kyc = db.query(KYC).filter(KYC.user_id == user_id).first()
        # Return actual status or a default like 'not_verified'
        return kyc.verification_status if kyc else "not_verified"

    def create_with_user(self, db: Session, *, obj_in: FreelancerProfileCreate, user_id: int) -> FreelancerProfile:
        logger.info("Creating freelancer profile", extra={"user_id": user_id})
        portfolio_url = str(obj_in.portfolio_url) if obj_in.portfolio_url else None
        kyc_status = self._get_kyc_status(db, user_id)

        db_obj_data = obj_in.model_dump(exclude_unset=True)
        db_obj_data['user_id'] = user_id
        db_obj_data['portfolio_url'] = portfolio_url
        db_obj_data['kyc_verified'] = kyc_status
        
        # Remove category_names as it's not a direct column
        category_names = db_obj_data.pop('categories', [])
        
        db_obj = FreelancerProfile(**db_obj_data)
        db.add(db_obj)
        db.commit() # Commit here to get db_obj.id for association
        db.refresh(db_obj)
        
        logger.info("Freelancer profile base created", extra={"profile_id": db_obj.id})

        # Associate categories (skills) with the profile
        if category_names:
            self.associate_categories(db, freelancer_profile=db_obj, category_names=category_names)
            # We need to commit again after associations if associate_categories doesn't commit
            db.commit()
            db.refresh(db_obj) # Refresh again to load categories relationship if needed

        logger.info("Freelancer profile created successfully", extra={"profile_id": db_obj.id})
        return db_obj

    def update(self, db: Session, *, db_obj: FreelancerProfile, obj_in: FreelancerProfileUpdate) -> FreelancerProfile:
        update_data = obj_in.model_dump(exclude_unset=True)
        logger.info("Updating freelancer profile", extra={"profile_id": db_obj.id, "update_data": update_data})
        
        # Handle category update separately
        category_names = update_data.pop('categories', None)
        
        # Perform standard field updates (inherited from base or done manually)
        # Using manual loop here based on freelancerprofile.py logic
        obj_data = json.loads(db_obj.json()) # Or use Pydantic's model_dump
        for field in obj_data:
            if field in update_data:
                value = update_data[field]
                if field == "portfolio_url" and value:
                    value = str(value)
                setattr(db_obj, field, value)

        # Sync the kyc_verified field with the KYC status
        kyc_status = self._get_kyc_status(db, db_obj.user_id)
        db_obj.kyc_verified = kyc_status
        logger.info("Synced KYC status", extra={"profile_id": db_obj.id, "kyc_status": kyc_status})
        
        db.add(db_obj)
        db.commit() # Commit standard field updates and KYC status
        db.refresh(db_obj)

        # Update categories if provided
        if category_names is not None:
            logger.info("Updating categories", extra={"profile_id": db_obj.id, "categories": category_names})
            # Clear existing categories
            db_obj.categories.clear()
            db.commit() # Commit the clear operation
            # Associate new categories
            self.associate_categories(db, freelancer_profile=db_obj, category_names=category_names)
            db.commit() # Commit category associations
            db.refresh(db_obj) # Refresh to load new categories relationship

        logger.info("Freelancer profile updated successfully", extra={"profile_id": db_obj.id})
        return db_obj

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

freelancer_profile_crud = CRUDFreelancerProfile(FreelancerProfile) 