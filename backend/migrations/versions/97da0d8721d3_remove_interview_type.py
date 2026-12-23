"""remove interview type

Revision ID: 97da0d8721d3
Revises: afc1d14356d1
Create Date: 2026-12-23 18:48:10.770991

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '97da0d8721d3'
down_revision: Union[str, Sequence[str], None] = 'afc1d14356d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column("interview", "interview_type")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "interview",
        sa.Column(
            "interview_type",
            sa.String(length=50),
            nullable=False,
            server_default="mixed"
        )
    )