from sqlalchemy.orm import Session
from app.models.freelancerprofile import FreelancerProfile
from app.models.category import Category
from app.models.kyc import KYC
from app.schemas.freelancer import FreelancerProfileCreate, FreelancerProfileUpdate

class CRUDFreelancerProfile:
    def get(self, db: Session, id: str) -> FreelancerProfile:
        return db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()

    def get_by_user_id(self, db: Session, user_id: int) -> FreelancerProfile:
        return db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user_id).first()

    def _get_kyc_status(self, db: Session, user_id: int) -> str:
        """Fetch the KYC status for a given user."""
        kyc = db.query(KYC).filter(KYC.user_id == user_id).first()
        if kyc:
            return kyc.verification_status
        return "false"  # No KYC record exists

    def create(self, db: Session, obj_in: FreelancerProfileCreate, user_id: int) -> FreelancerProfile:
        # Convert HttpUrl to string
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

        # Associate categories (skills) with the profile
        if obj_in.category_names:
            categories = []
            for category_name in obj_in.category_names:
                lowercase_name = category_name.lower()
                category = db.query(Category).filter(Category.name == lowercase_name).first()
                if not category:
                    category = Category(name=lowercase_name)
                    db.add(category)
                    db.commit()
                    db.refresh(category)
                categories.append(category)
            db_obj.categories = categories

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: FreelancerProfile, obj_in: FreelancerProfileUpdate) -> FreelancerProfile:
        update_data = obj_in.dict(exclude_unset=True)
        for field in update_data:
            if field == "category_names":
                categories = []
                for category_name in obj_in.category_names:
                    lowercase_name = category_name.lower()
                    category = db.query(Category).filter(Category.name == lowercase_name).first()
                    if not category:
                        category = Category(name=lowercase_name)
                    db.add(category)
                    db.commit()
                    db.refresh(category)
                    categories.append(category)
                db_obj.categories = categories
            else:
                setattr(db_obj, field, update_data[field])

        # Sync the kyc_verified field with the KYC status
        kyc_status = self._get_kyc_status(db, db_obj.user_id)
        db_obj.kyc_verified = kyc_status

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, id: int) -> FreelancerProfile:
        obj = db.query(FreelancerProfile).filter(FreelancerProfile.id == id).first()
        db.delete(obj)
        db.commit()
        return obj

freelancerprofile_crud = CRUDFreelancerProfile() 