
"""add patient password hash

Revision ID: 96a84483b1a6
Revises: 1860e30dc266
"""

from alembic import op
import sqlalchemy as sa


revision = '96a84483b1a6'
down_revision = '1860e30dc266'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'patients',
        sa.Column('password_hash', sa.String(length=255), nullable=True)
    )


def downgrade():
    op.drop_column('patients', 'password_hash')
