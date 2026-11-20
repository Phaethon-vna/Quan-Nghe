"""quick feedback tags, customer callback phone, store zalo

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-20 10:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('reviews', schema=None) as batch_op:
        batch_op.add_column(sa.Column('quick_tags', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('contact_phone', sa.String(length=20), nullable=True))
    with op.batch_alter_table('stores', schema=None) as batch_op:
        batch_op.add_column(sa.Column('zalo_phone', sa.String(length=20), nullable=True))


def downgrade():
    with op.batch_alter_table('stores', schema=None) as batch_op:
        batch_op.drop_column('zalo_phone')
    with op.batch_alter_table('reviews', schema=None) as batch_op:
        batch_op.drop_column('contact_phone')
        batch_op.drop_column('quick_tags')
