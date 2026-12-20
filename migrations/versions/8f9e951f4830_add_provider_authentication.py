"""add provider authentication"""

from alembic import op
import sqlalchemy as sa

revision = "8f9e951f4830"
down_revision = "96a84483b1a6"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "providers",
        sa.Column("email", sa.String(255), nullable=True, unique=True)
    )
    op.add_column(
        "providers",
        sa.Column("password_hash", sa.String(255), nullable=True)
    )


def downgrade():
    op.drop_column("providers", "password_hash")
    op.drop_column("providers", "email")