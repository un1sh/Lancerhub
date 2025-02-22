from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class AdBase(BaseModel):
    title: str
    description: str
    price: float
    location: str
    service_area: str
    category_id: int

class AdCreate(AdBase):
    pass

class AdResponse(AdBase):
    id: int
    created_at: datetime
    user_id: int
    
    class Config:
        from_attributes = True 