from sqlalchemy import Table, Column, Integer, ForeignKey
from app.db.base import Base

# Association table for many-to-many relationship between FreelancerProfile and Category
freelancer_category_association = Table(
    'freelancerprofile_category_association',
    Base.metadata,
    Column('freelancer_profile_id', Integer, ForeignKey('freelancerprofiles.id', ondelete='CASCADE'), primary_key=True),
    Column('category_id', Integer, ForeignKey('categories.id', ondelete='CASCADE'), primary_key=True)
) 