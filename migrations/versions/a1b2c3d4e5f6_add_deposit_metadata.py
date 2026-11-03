"""add deposit level and status metadata

Revision ID: a1b2c3d4e5f6
Revises: 57ae2d5a105a
Create Date: 2026-11-02
"""
from alembic import op
import sqlalchemy as sa


revision = 'a1b2c3d4e5f6'
down_revision = '57ae2d5a105a'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('deposit') as batch_op:
        batch_op.add_column(sa.Column(
            'level', sa.String(length=20), nullable=False, server_default='low'
        ))
        batch_op.add_column(sa.Column(
            'status', sa.String(length=20), nullable=False, server_default='inactive'
        ))
        batch_op.add_column(sa.Column('refund_time', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('deposit') as batch_op:
        batch_op.drop_column('refund_time')
        batch_op.drop_column('status')
        batch_op.drop_column('level')
