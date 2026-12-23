
"""rename difficulty to experience level

Revision ID: 42906a276e5f
Revises: 97da0d8721d3
Create Date: 2026-12-23 19:20:11.372840

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '42906a276e5f'
down_revision: Union[str, Sequence[str], None] = '97da0d8721d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.alter_column(
        "interview",
        "difficulty",
        new_column_name="experience_level",
        existing_type=sa.String(length=20),
        existing_nullable=False
    )

    op.execute("""
        UPDATE interview
        SET experience_level = CASE
            WHEN experience_level = 'easy' THEN 'fresher'
            WHEN experience_level = 'medium' THEN 'intermediate'
            WHEN experience_level = 'hard' THEN 'experienced'
            ELSE experience_level
        END
    """)


def downgrade() -> None:
    """Downgrade schema."""

    op.execute("""
        UPDATE interview
        SET experience_level = CASE
            WHEN experience_level = 'fresher' THEN 'easy'
            WHEN experience_level = 'intermediate' THEN 'medium'
            WHEN experience_level = 'experienced' THEN 'hard'
            ELSE experience_level
        END
    """)

    op.alter_column(
        "interview",
        "experience_level",
        new_column_name="difficulty",
        existing_type=sa.String(length=20),
        existing_nullable=False
    )
