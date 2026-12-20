"""episode series optional

Revision ID: i4d5e6f7a8b9
Revises: h3c4d5e6f7a8
Create Date: 2026-12-20 12:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "i4d5e6f7a8b9"
down_revision: str | None = "h3c4d5e6f7a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NAMING_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
}
_FK_NAME = "fk_episode_series_id_series"


def upgrade() -> None:
    with op.batch_alter_table(
        "episode", recreate="always", naming_convention=_NAMING_CONVENTION
    ) as batch:
        batch.drop_constraint(_FK_NAME, type_="foreignkey")
        batch.alter_column(
            "series_id", existing_type=sa.String(length=36), nullable=True
        )
        batch.create_foreign_key(
            _FK_NAME,
            "series",
            ["series_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table(
        "episode", recreate="always", naming_convention=_NAMING_CONVENTION
    ) as batch:
        batch.drop_constraint(_FK_NAME, type_="foreignkey")
        batch.alter_column(
            "series_id", existing_type=sa.String(length=36), nullable=False
        )
        batch.create_foreign_key(
            _FK_NAME,
            "series",
            ["series_id"],
            ["id"],
            ondelete="CASCADE",
        )
