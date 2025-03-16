from typing import Optional
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.ad import Ad
from app.schemas.ad import AdCreate, AdUpdate

class CRUDAd(CRUDBase[Ad, AdCreate, AdUpdate]):
    def get_by_freelancer(self, db: Session, *, freelancer_id: str) -> list[Ad]:
        return db.query(Ad).filter(Ad.freelancer_id == freelancer_id).all()

    def get_by_id(self, db: Session, *, ad_id: str) -> Optional[Ad]:
        return db.query(Ad).filter(Ad.id == ad_id).first()

ad_crud = CRUDAd(Ad) 