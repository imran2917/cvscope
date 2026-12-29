"""add interview communication evaluation

Revision ID: aa7ad2b98dec
Revises: 42906a276e5f
Create Date: 2026-12-29 16:52:25.639181

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'aa7ad2b98dec'
down_revision: Union[str, Sequence[str], None] = '42906a276e5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'interview_communication_evaluation',

        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),

        sa.Column('interview_id', sa.Integer(), nullable=False),
        sa.Column('message_id', sa.Integer(), nullable=False),

        sa.Column('clarity', sa.Float(), nullable=False),
        sa.Column('fluency', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('relevance', sa.Float(), nullable=False),
        sa.Column('structure', sa.Float(), nullable=False),

        sa.Column('feedback', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),

        sa.ForeignKeyConstraint(
            ['interview_id'],
            ['interview.id'],
            ondelete='CASCADE'
        ),

        sa.ForeignKeyConstraint(
            ['message_id'],
            ['interview_message.id'],
            ondelete='CASCADE'
        ),

        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('message_id')
    )


def downgrade() -> None:
    op.drop_table('interview_communication_evaluation')