"""M8 episode video style

Revision ID: f1a2b3c4d5e6
Revises: d8e9f0a1b2c3
Create Date: 2026-12-16 20:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "d8e9f0a1b2c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "episode", sa.Column("style_ids", sa.JSON(), nullable=True)
    )
    op.add_column(
        "episode", sa.Column("group_styles", sa.JSON(), nullable=True)
    )


def downgrade() -> None:
    with op.batch_alter_table("episode") as batch:
        batch.drop_column("group_styles")
        batch.drop_column("style_ids")
