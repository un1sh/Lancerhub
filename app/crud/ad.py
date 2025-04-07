from typing import Optional, List
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.ad import Ad, AdStatus
from app.models.category import Category
from app.schemas.ad import AdCreate, AdUpdate
import json
from app.utils.logger import logger
from app.models.user import User
from app.models.freelancer_profile import FreelancerProfile
from app.schemas.ad import AdResponse

class CRUDAd(CRUDBase[Ad, AdCreate, AdUpdate]):
    def _handle_categories(self, db: Session, category_names: List[str]) -> List[Category]:
        """
        Helper method to handle categories:
        1. Check if categories exist
        2. Create new categories if they don't exist
        3. Return list of category objects
        """
        logger.info("Starting category handling", extra={"category_names": category_names})
        
        # Get existing categories
        existing_categories = db.query(Category).filter(Category.name.in_(category_names)).all()
        existing_names = {cat.name for cat in existing_categories}
        logger.info("Found existing categories", extra={"existing_categories": [cat.name for cat in existing_categories]})
        
        # Create new categories that don't exist
        new_categories = []
        for name in category_names:
            if name not in existing_names:
                new_category = Category(name=name)
                db.add(new_category)
                new_categories.append(new_category)
                logger.info("Created new category", extra={"category_name": name})
        
        if new_categories:
            db.commit()
            # Refresh to get IDs
            for cat in new_categories:
                db.refresh(cat)
            logger.info("Committed new categories", extra={"new_categories": [cat.name for cat in new_categories]})
        
        # Combine existing and new categories
        all_categories = existing_categories + new_categories
        logger.info("Final category list", extra={"all_categories": [cat.name for cat in all_categories]})
        return all_categories

    def get_by_freelancer(self, db: Session, *, freelancer_id: str) -> list[Ad]:
        logger.info("Getting ads by freelancer", extra={"freelancer_id": freelancer_id})
        return db.query(Ad).filter(Ad.freelancer_id == freelancer_id).all()

    def get_by_id(self, db: Session, *, ad_id: str) -> Optional[Ad]:
        logger.info("Getting ad by id", extra={"ad_id": ad_id})
        return db.query(Ad).filter(Ad.id == ad_id).first()

    def create(self, db: Session, obj_in: dict, freelancer_id: str, image_paths: List[str], categories: List[str]) -> Ad:
        logger.info("Starting ad creation", extra={
            "freelancer_id": freelancer_id,
            "categories": categories,
            "image_paths": image_paths
        })
        
        # Handle categories first
        category_objects = self._handle_categories(db, categories)
        logger.info("Categories handled", extra={"category_objects": [cat.name for cat in category_objects]})
        
        # Create the ad
        db_obj = Ad(
            title=obj_in["title"],
            description=obj_in["description"],
            price=obj_in["price"],
            travel_distance=obj_in["travel_distance"],
            status=obj_in["status"],
            freelancer_id=freelancer_id,
            images=json.dumps(image_paths)  # Convert list to JSON string
        )
        logger.info("Created ad object", extra={"ad_id": db_obj.id})
        
        # Associate categories
        db_obj.categories.extend(category_objects)
        logger.info("Extended categories", extra={
            "ad_id": db_obj.id,
            "categories": [cat.name for cat in db_obj.categories]
        })
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Ad created successfully", extra={
            "ad_id": db_obj.id,
            "categories": [cat.name for cat in db_obj.categories]
        })
        return db_obj

    def update(self, db: Session, *, ad_id: int, freelancer_id: int, obj_in: dict) -> Optional[Ad]:
        """
        Update an ad. Only the owner can update their own ad.
        Returns the updated ad or None if not found.
        """
        logger.info("Starting ad update", extra={
            "ad_id": ad_id,
            "freelancer_id": freelancer_id,
            "update_data": obj_in.dict(exclude_unset=True)
        })
        
        # Get the ad
        ad = self.get_by_id(db, ad_id=ad_id)
        if not ad:
            logger.warning("Ad not found", extra={"ad_id": ad_id})
            return None
            
        # Check if the freelancer is the owner
        if ad.freelancer_id != freelancer_id:
            logger.warning("Not authorized to update ad", extra={"ad_id": ad_id, "freelancer_id": freelancer_id})
            raise ValueError("Not authorized to update this ad")

        # Update fields if provided
        update_data = obj_in.dict(exclude_unset=True)
        for field, value in update_data.items():
            if field == "categories":
                # Handle category updates
                logger.info("Updating categories", extra={"new_categories": value})
                category_objects = self._handle_categories(db, value)
                ad.categories = category_objects
                logger.info("Categories updated", extra={
                    "ad_id": ad_id,
                    "categories": [cat.name for cat in ad.categories]
                })
            elif field == "images":
                # Handle image updates
                ad.images = json.dumps(value) if isinstance(value, list) else value
            else:
                setattr(ad, field, value)
            
        db.commit()
        db.refresh(ad)
        logger.info("Ad updated successfully", extra={
            "ad_id": ad_id,
            "categories": [cat.name for cat in ad.categories]
        })
        return ad

    def delete(self, db: Session, *, ad_id: int, freelancer_id: int) -> bool:
        """
        Delete an ad. Only the owner can delete their own ad.
        Returns True if deleted, False if not found.
        """
        logger.info("Deleting ad", extra={"ad_id": ad_id, "freelancer_id": freelancer_id})
        
        # Get the ad
        ad = self.get_by_id(db, ad_id=ad_id)
        if not ad:
            logger.warning("Ad not found", extra={"ad_id": ad_id})
            return False
            
        # Check if the freelancer is the owner
        if ad.freelancer_id != freelancer_id:
            logger.warning("Not authorized to delete ad", extra={"ad_id": ad_id, "freelancer_id": freelancer_id})
            raise ValueError("Not authorized to delete this ad")
            
        # Delete the ad
        db.delete(ad)
        db.commit()
        logger.info("Ad deleted successfully", extra={"ad_id": ad_id})
        return True

    def get_ads_by_freelancer_clerk_id(self, db: Session, clerk_id: str) -> List[AdResponse]:
        """
        Get all ads for a freelancer using their clerk_id.
        """
        # Get the user by clerk_id
        user = db.query(User).filter(User.clerk_id == clerk_id).first()
        if not user:
            raise ValueError("User not found")
        
        # Get the freelancer profile
        freelancer_profile = db.query(FreelancerProfile).filter(FreelancerProfile.user_id == user.id).first()
        if not freelancer_profile:
            raise ValueError("Freelancer profile not found")
        
        # Get all ads for the freelancer
        ads = db.query(Ad).filter(Ad.freelancer_id == freelancer_profile.id).all()
        
        # Convert to response format
        response_ads = []
        for ad in ads:
            # Ensure images is a list
            images = json.loads(ad.images) if isinstance(ad.images, str) else ad.images
            
            response_ad = AdResponse(
                id=str(ad.id),
                title=ad.title,
                description=ad.description,
                price=ad.price,
                freelancer_id=str(ad.freelancer_id),
                created_at=ad.created_at,
                updated_at=ad.updated_at,
                status=ad.status,
                travel_distance=ad.travel_distance,
                images=images,
                categories=[cat.name for cat in ad.categories]
            )
            response_ads.append(response_ad)
        
        return response_ads

ad_crud = CRUDAd(Ad) 