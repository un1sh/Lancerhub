"""remove_freelancer_availability_table

Revision ID: 04c11052b69a
Revises: 733d90d460bb
Create Date: 2024-03-20 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '04c11052b69a'
down_revision: Union[str, None] = '733d90d460bb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the freelancer_availability table
    op.drop_table('freelancer_availability')


def downgrade() -> None:
    # Recreate the freelancer_availability table
    op.create_table(
        'freelancer_availability',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('freelancer_id', sa.Integer(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=False),
        sa.Column('time_slot', sa.String(), nullable=False),
        sa.Column('is_available', sa.Boolean(), default=True),
        sa.ForeignKeyConstraint(['freelancer_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('freelancer_id', 'day_of_week', 'time_slot', name='uix_freelancer_day_time')
    )
    op.create_index(op.f('ix_freelancer_availability_id'), 'freelancer_availability', ['id'], unique=False) 