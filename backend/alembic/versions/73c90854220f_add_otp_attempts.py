"""add otp attempts

Revision ID: 73c90854220f
Revises: 10a8b29f2717
Create Date: 2026-12-13 13:00:47.174815

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


                                        
revision: str = '73c90854220f'
down_revision: Union[str, Sequence[str], None] = '10a8b29f2717'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
                                                                 
    op.add_column('password_reset', sa.Column('attempts', sa.Integer(), nullable=False))
                                  


def downgrade() -> None:
    """Downgrade schema."""
                                                                 
    op.drop_column('password_reset', 'attempts')
                                  
