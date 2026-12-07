"""schemas

Revision ID: 0001
Revises: 
Create Date: 2026-12-07 02:29:20.378367

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA market")
    op.execute("CREATE SCHEMA app")
    op.execute("CREATE SCHEMA chart")



def downgrade() -> None:
    op.execute("DROP SCHEMA chart")
    op.execute("DROP SCHEMA app")
    op.execute("DROP SCHEMA market")
