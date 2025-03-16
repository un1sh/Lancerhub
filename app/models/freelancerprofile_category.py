from sqlalchemy import Table, Column, Integer, ForeignKey
from app.db.base import Base

freelancerprofile_category = Table(
    "freelancerprofile_category",
    Base.metadata,
    Column("freelancerprofile_id", Integer, ForeignKey("freelancerprofiles.id"), primary_key=True),
    Column("category_id", Integer, ForeignKey("categories.id"), primary_key=True),
) 