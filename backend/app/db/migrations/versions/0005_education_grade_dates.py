"""grade and dates on resume education

Revision ID: 0005
Revises: 0004
Create Date: 2027-01-01
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for name in ("grade", "dates"):
        op.add_column(
            "resume_education",
            sa.Column(name, sa.String(60), nullable=False, server_default=""),
        )


def downgrade() -> None:
    op.drop_column("resume_education", "dates")
    op.drop_column("resume_education", "grade")
