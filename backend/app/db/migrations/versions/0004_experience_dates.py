"""dates on resume experiences

Revision ID: 0004
Revises: 0003
Create Date: 2027-01-01
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "resume_experiences",
        sa.Column("dates", sa.String(60), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("resume_experiences", "dates")