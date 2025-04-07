"""fix freelancer category table

Revision ID: fix_freelancer_category_table
Revises: 6a2f3b876b4a
Create Date: 2024-03-24 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'fix_freelancer_category_table'
down_revision = '6a2f3b876b4a'
branch_labels = None
depends_on = None

def upgrade():
    # Check if table exists before proceeding
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    
    if 'freelancerprofile_category' not in tables:
        print("Table 'freelancerprofile_category' does not exist. Skipping migration.")
        return

    # Get existing constraints
    constraints = inspector.get_foreign_keys('freelancerprofile_category')
    constraint_names = [c['name'] for c in constraints]

    # Drop constraints only if they exist
    if 'freelancerprofile_category_freelancerprofile_id_fkey' in constraint_names:
        op.drop_constraint('freelancerprofile_category_freelancerprofile_id_fkey', 'freelancerprofile_category', type_='foreignkey')
    if 'freelancerprofile_category_category_id_fkey' in constraint_names:
        op.drop_constraint('freelancerprofile_category_category_id_fkey', 'freelancerprofile_category', type_='foreignkey')
    
    # Rename the table
    op.rename_table('freelancerprofile_category', 'freelancerprofile_category_association')
    
    # Add back the foreign key constraints with correct column names
    op.create_foreign_key(
        'fk_freelancer_profile_id',
        'freelancerprofile_category_association',
        'freelancerprofiles',
        ['freelancer_profile_id'],
        ['id'],
        ondelete='CASCADE'
    )
    op.create_foreign_key(
        'fk_category_id',
        'freelancerprofile_category_association',
        'categories',
        ['category_id'],
        ['id'],
        ondelete='CASCADE'
    )

def downgrade():
    # Check if table exists before proceeding
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    
    if 'freelancerprofile_category_association' not in tables:
        print("Table 'freelancerprofile_category_association' does not exist. Skipping downgrade.")
        return

    # Get existing constraints
    constraints = inspector.get_foreign_keys('freelancerprofile_category_association')
    constraint_names = [c['name'] for c in constraints]

    # Drop constraints only if they exist
    if 'fk_freelancer_profile_id' in constraint_names:
        op.drop_constraint('fk_freelancer_profile_id', 'freelancerprofile_category_association', type_='foreignkey')
    if 'fk_category_id' in constraint_names:
        op.drop_constraint('fk_category_id', 'freelancerprofile_category_association', type_='foreignkey')
    
    # Rename the table back
    op.rename_table('freelancerprofile_category_association', 'freelancerprofile_category')
    
    # Add back the original foreign key constraints
    op.create_foreign_key(
        'fk_freelancerprofile_id',
        'freelancerprofile_category',
        'freelancerprofiles',
        ['freelancerprofile_id'],
        ['id'],
        ondelete='CASCADE'
    )
    op.create_foreign_key(
        'fk_category_id_orig',
        'freelancerprofile_category',
        'categories',
        ['category_id'],
        ['id'],
        ondelete='CASCADE'
    ) 