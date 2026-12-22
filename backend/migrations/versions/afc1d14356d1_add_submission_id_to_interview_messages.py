
"""add submission id to interview messages

Revision ID: afc1d14356d1
Revises: fdb0420de62f
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = 'afc1d14356d1'
down_revision: Union[str, Sequence[str], None] = 'fdb0420de62f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add submission_id to interview_message."""

    op.add_column(
        'interview_message',
        sa.Column(
            'submission_id',
            sa.String(length=100),
            nullable=True
        )
    )

    op.create_unique_constraint(
        'uq_interview_message_submission_id',
        'interview_message',
        ['submission_id']
    )


def downgrade() -> None:
    """Remove submission_id from interview_message."""

    op.drop_constraint(
        'uq_interview_message_submission_id',
        'interview_message',
        type_='unique'
    )

    op.drop_column(
        'interview_message',
        'submission_id'
    )
