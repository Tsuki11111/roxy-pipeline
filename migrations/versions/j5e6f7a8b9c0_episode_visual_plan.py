"""episode visual plan

Revision ID: j5e6f7a8b9c0
Revises: i4d5e6f7a8b9
Create Date: 2026-12-20 16:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "j5e6f7a8b9c0"
down_revision: str | None = "i4d5e6f7a8b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("episode", sa.Column("visual_plan", sa.JSON(), nullable=True))
    op.add_column(
        "episode", sa.Column("visual_plan_hash", sa.String(length=64), nullable=True)
    )


def downgrade() -> None:
    with op.batch_alter_table("episode") as batch:
        batch.drop_column("visual_plan_hash")
        batch.drop_column("visual_plan")
