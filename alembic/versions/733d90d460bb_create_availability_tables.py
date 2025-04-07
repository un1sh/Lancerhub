"""create availability tables

Revision ID: 733d90d460bb
Revises: 386117216724
Create Date: 2024-03-25 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision: str = '733d90d460bb'
down_revision: Union[str, None] = '386117216724'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create freelancer_availability table
    op.create_table(
        'freelancer_availability',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('freelancer_id', sa.Integer(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=False),
        sa.Column('time_slot', sa.String(), nullable=False),
        sa.Column('is_available', sa.Boolean(), default=True),
        sa.ForeignKeyConstraint(['freelancer_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('freelancer_id', 'day_of_week', 'time_slot', name='uix_freelancer_day_time')
    )
    op.create_index(op.f('ix_freelancer_availability_id'), 'freelancer_availability', ['id'], unique=False)

    # Create freelancer_specific_availability table
    op.create_table(
        'freelancer_specific_availability',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('freelancer_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('time_slot', sa.String(), nullable=False),
        sa.Column('is_available', sa.Boolean(), default=True),
        sa.ForeignKeyConstraint(['freelancer_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('freelancer_id', 'date', 'time_slot', name='uix_freelancer_date_time')
    )
    op.create_index(op.f('ix_freelancer_specific_availability_id'), 'freelancer_specific_availability', ['id'], unique=False)


def downgrade() -> None:
    # Drop freelancer_specific_availability table
    op.drop_index(op.f('ix_freelancer_specific_availability_id'), table_name='freelancer_specific_availability')
    op.drop_table('freelancer_specific_availability')

    # Drop freelancer_availability table
    op.drop_index(op.f('ix_freelancer_availability_id'), table_name='freelancer_availability')
    op.drop_table('freelancer_availability') 