"""create booking and payment tables

Revision ID: 386117216724
Revises: fix_freelancer_category_table
Create Date: 2024-03-24 19:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '386117216724'
down_revision = 'fix_freelancer_category_table'
branch_labels = None
depends_on = None

def upgrade():
    # Create payments table
    op.create_table(
        'payments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('payment_id', sa.String(), nullable=False),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),  # Will be cast to enum in the database
        sa.Column('payment_method', sa.String(), nullable=False),
        sa.Column('payment_details', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('payment_id')
    )
    op.create_index(op.f('ix_payments_id'), 'payments', ['id'], unique=False)

    # Create bookings table
    op.create_table(
        'bookings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ad_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('payment_id', sa.Integer(), nullable=True),
        sa.Column('booking_date', sa.DateTime(), nullable=False),
        sa.Column('time_slot', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),  # Will be cast to enum in the database
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['ad_id'], ['ads.id'], ),
        sa.ForeignKeyConstraint(['payment_id'], ['payments.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bookings_id'), 'bookings', ['id'], unique=False)

    op.execute("CREATE TYPE paymentstatus AS ENUM ('pending', 'completed', 'failed')")
    op.execute("CREATE TYPE bookingstatus AS ENUM ('pending', 'confirmed', 'cancelled', 'completed')")

    # Cast the string columns to their respective enum types
    op.execute('ALTER TABLE payments ALTER COLUMN status TYPE paymentstatus USING status::paymentstatus')
    op.execute('ALTER TABLE bookings ALTER COLUMN status TYPE bookingstatus USING status::bookingstatus')

def downgrade():
    # Drop tables
    op.drop_index(op.f('ix_bookings_id'), table_name='bookings')
    op.drop_table('bookings')
    op.drop_index(op.f('ix_payments_id'), table_name='payments')
    op.drop_table('payments') 