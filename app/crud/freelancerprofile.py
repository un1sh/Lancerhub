from sqlalchemy.orm import Session
from app.models.freelancer_profile import FreelancerProfile
from app.models.category import Category
from app.models.kyc import KYC
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate
from app.models.freelancer_category import FreelancerCategory   
from app.utils.logger import logger
class CRUDFreelancerProfile:
    def get(self, db: Session, id: str) -> FreelancerProfile:
        logger.info("Getting freelancer profile by id", extra={"id": id})
        return db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()

    def get_by_user_id(self, db: Session, user_id: int) -> FreelancerProfile:
        logger.info("Getting freelancer profile by user id", extra={"user_id": user_id})
        return db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user_id).first()

    def _get_kyc_status(self, db: Session, user_id: int) -> str:
        """Fetch the KYC status for a given user."""
        logger.info("Getting KYC status for user", extra={"user_id": user_id})
        kyc = db.query(KYC).filter(KYC.user_id == user_id).first()
        if kyc:
            return kyc.verification_status
        return "false"  # No KYC record exists

    def create(self, db: Session, obj_in: FreelancerProfileCreate, user_id: int) -> FreelancerProfile:
        # Convert HttpUrl to string
        logger.info("Creating freelancer profile", extra={"obj_in": obj_in.dict(), "user_id": user_id})
        portfolio_url = str(obj_in.portfolio_url) if obj_in.portfolio_url else None

        # Fetch the KYC status
        kyc_status = self._get_kyc_status(db, user_id)

        db_obj = FreelancerProfile(
            user_id=user_id,
            bio=obj_in.bio,
            location=obj_in.location,  # Store as "lat,lng" string
            portfolio_url=portfolio_url,  # Store as a string
            experience=obj_in.experience,  # Store as an integer
            kyc_verified=kyc_status  # Set based on KYC status
        )
        logger.info("Freelancer profile created successfully", extra={"db_obj": db_obj})
        # Associate categories (skills) with the profile
        if obj_in.category_names:
            logger.info("Associating categories with freelancer profile", extra={"category_names": obj_in.category_names})
            for category_name in obj_in.category_names:
                lowercase_name = category_name.lower()
                category = db.query(Category).filter(Category.name == lowercase_name).first()
                if not category:
                    category = Category(name=lowercase_name)
                    db.add(category)
                    db.commit()
                    db.refresh(category)
                # Create a new FreelancerCategory entry
                freelancer_category = FreelancerCategory(
                    freelancerprofile_id=db_obj.id,
                    category_id=category.id
                )
                db.add(freelancer_category)
                logger.info("Freelancer category created successfully", extra={"freelancer_category": freelancer_category})
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Freelancer profile refreshed successfully", extra={"db_obj": db_obj})
        return db_obj

    def update(self, db: Session, db_obj: FreelancerProfile, obj_in: FreelancerProfileUpdate) -> FreelancerProfile:
        update_data = obj_in.dict(exclude_unset=True)
        logger.info("Updating freelancer profile", extra={"update_data": update_data})
        for field in update_data:
            if field == "portfolio_url" and update_data[field]:
                # Convert HttpUrl to string
                update_data[field] = str(update_data[field])
            elif field == "category_names":
                # Delete existing FreelancerCategory entries
                db.query(FreelancerCategory).filter(FreelancerCategory.freelancerprofile_id == db_obj.id).delete()
                logger.info("Deleted existing FreelancerCategory entries", extra={"freelancerprofile_id": db_obj.id})
                for category_name in obj_in.category_names:
                    lowercase_name = category_name.lower()
                    category = db.query(Category).filter(Category.name == lowercase_name).first()
                    if not category:
                        category = Category(name=lowercase_name)
                        db.add(category)
                        db.commit()
                        db.refresh(category)
                    # Create a new FreelancerCategory entry
                    freelancer_category = FreelancerCategory(
                        freelancerprofile_id=db_obj.id,
                        category_id=category.id
                    )
                    db.add(freelancer_category)
                    logger.info("New FreelancerCategory created successfully", extra={"freelancer_category": freelancer_category})
            else:
                setattr(db_obj, field, update_data[field])
                logger.info("Updated field", extra={"field": field, "value": update_data[field]})
        # Sync the kyc_verified field with the KYC status
        kyc_status = self._get_kyc_status(db, db_obj.user_id)
        db_obj.kyc_verified = kyc_status

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, id: int) -> FreelancerProfile:
        logger.info("Deleting freelancer profile", extra={"id": id})
        obj = db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()
        db.delete(obj)
        db.commit()
        logger.info("Freelancer profile deleted successfully", extra={"id": id})
        return obj

freelancerprofile_crud = CRUDFreelancerProfile() 