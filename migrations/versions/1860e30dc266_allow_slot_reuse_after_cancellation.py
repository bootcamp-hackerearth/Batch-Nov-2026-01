
"""allow slot reuse after cancellation

Revision ID: 1860e30dc266
Revises: 1930a472bfc2
"""

from alembic import op

revision = '1860e30dc266'
down_revision = '1930a472bfc2'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        'appointments_ibfk_2',
        'appointments',
        type_='foreignkey'
    )

    op.drop_index('slot_id', table_name='appointments')

    op.create_index(
        'ix_appointments_slot_id',
        'appointments',
        ['slot_id'],
        unique=False
    )

    op.create_foreign_key(
        'fk_appointments_slot_id_slots',
        'appointments',
        'slots',
        ['slot_id'],
        ['slot_id']
    )


def downgrade():
    op.drop_constraint(
        'fk_appointments_slot_id_slots',
        'appointments',
        type_='foreignkey'
    )

    op.drop_index(
        'ix_appointments_slot_id',
        table_name='appointments'
    )

    op.create_index(
        'slot_id',
        'appointments',
        ['slot_id'],
        unique=True
    )

    op.create_foreign_key(
        'appointments_ibfk_2',
        'appointments',
        'slots',
        ['slot_id'],
        ['slot_id']
    )

