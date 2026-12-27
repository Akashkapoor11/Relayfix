"""Adopt existing RelayFix installs without rewriting their workspace records."""

import sqlalchemy as sa
from alembic import op

revision = "0001_workspace"
down_revision = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("relay_workspace"):
        op.create_table(
            "relay_workspace",
            sa.Column("id", sa.Text, primary_key=True),
            sa.Column("rev", sa.Integer, nullable=False),
            sa.Column("state", sa.Text, nullable=False),
            sa.Column("touched", sa.BigInteger, nullable=False),
        )
    op.create_index("ix_relay_expiry", "relay_workspace", ["touched"])
