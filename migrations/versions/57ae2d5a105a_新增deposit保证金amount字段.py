"""新增Deposit保证金amount字段

Revision ID: 57ae2d5a105a
Revises: 90e7b7dd4146
Create Date: 2026-10-11 14:06:23.767404

"""
# revision identifiers, used by Alembic.
revision = '57ae2d5a105a'
down_revision = '90e7b7dd4146'
branch_labels = None
depends_on = None


def upgrade():
    # This legacy revision must not delete user deposit records.
    pass


def downgrade():
    pass
