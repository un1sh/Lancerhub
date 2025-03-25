from sqlalchemy import Table, Column, Integer, ForeignKey
from app.db.base import Base

# Association table for many-to-many relationship between Ad and Category
ad_category_association = Table(
    'ad_category_association',
    Base.metadata,
    Column('ad_id', Integer, ForeignKey('ads.id'), primary_key=True),
    Column('category_id', Integer, ForeignKey('categories.id'), primary_key=True)
)
