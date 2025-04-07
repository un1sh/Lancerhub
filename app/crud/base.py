from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.utils.logger import logger
from app.db.base_class import Base
from pydantic import HttpUrl

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)

class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        """
        CRUD object with default methods to Create, Read, Update, Delete (CRUD).
        **Parameters**
        * `model`: A SQLAlchemy model class
        * `schema`: A Pydantic model (schema) class
        """
        self.model = model

    def get(self, db: Session, id: Any) -> Optional[ModelType]:
        logger.info("Getting model by id", extra={"id": id})
        return db.query(self.model).filter(self.model.id == id).first()

    def get_multi(
        self, db: Session, *, skip: int = 0, limit: int = 100
    ) -> List[ModelType]:
        logger.info("Getting multiple models", extra={"skip": skip, "limit": limit})
        return db.query(self.model).offset(skip).limit(limit).all()

    def create(self, db: Session, *, obj_in: CreateSchemaType) -> ModelType:
        logger.info("Creating model", extra={"obj_in": obj_in.dict()})
        obj_in_data = jsonable_encoder(obj_in)
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Model created successfully", extra={"db_obj": db_obj})
        return db_obj

    def update(
        self,
        db: Session,
        *,
        db_obj: ModelType,
        obj_in: Union[UpdateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        logger.info("Updating model", extra={"db_obj_id": db_obj.id, "obj_in": str(obj_in)})
        obj_data = jsonable_encoder(db_obj)
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)
        
        for field in obj_data:
            if field in update_data:
                value = update_data[field]
                if isinstance(value, HttpUrl):
                    value = str(value)
                setattr(db_obj, field, value)
                
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Model updated successfully", extra={"db_obj_id": db_obj.id})
        return db_obj

    def remove(self, db: Session, *, id: int) -> ModelType:
        logger.info("Removing model by id", extra={"id": id})
        obj = db.query(self.model).get(id)
        db.delete(obj)
        db.commit()
        logger.info("Model removed successfully", extra={"id": id})
        return obj 