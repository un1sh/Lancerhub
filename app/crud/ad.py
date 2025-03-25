from typing import Optional, List
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.ad import Ad, AdStatus
from app.models.category import Category
from app.schemas.ad import AdCreate, AdUpdate
import json
from app.utils.logger import logger

class CRUDAd(CRUDBase[Ad, AdCreate, AdUpdate]):
    def get_by_freelancer(self, db: Session, *, freelancer_id: str) -> list[Ad]:
        logger.info("Getting ads by freelancer", extra={"freelancer_id": freelancer_id})
        return db.query(Ad).filter(Ad.freelancer_id == freelancer_id).all()

    def get_by_id(self, db: Session, *, ad_id: str) -> Optional[Ad]:
        logger.info("Getting ad by id", extra={"ad_id": ad_id})
        return db.query(Ad).filter(Ad.id == ad_id).first()

    def create(self, db: Session, obj_in: dict, freelancer_id: str, image_paths: List[str], categories: List[Category]) -> Ad:
        logger.info("Creating ad", extra={"freelancer_id": freelancer_id})
        db_obj = Ad(
            title=obj_in["title"],
            description=obj_in["description"],
            price=obj_in["price"],
            travel_distance=obj_in["travel_distance"],
            status=obj_in["status"],
            freelancer_id=freelancer_id,
            images=json.dumps(image_paths)  # Convert list to JSON string
        )
        db_obj.categories.extend(categories)  # Associate categories
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Ad created successfully", extra={"db_obj": db_obj})
        return db_obj

ad_crud = CRUDAd(Ad) 