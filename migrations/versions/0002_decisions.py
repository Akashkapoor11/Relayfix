"""Separate the historical evidence from the frequently updated session."""

import json

import sqlalchemy as sa
from alembic import op

revision = "0002_decisions"
down_revision = "0001_workspace"


def upgrade():
    evidence = op.create_table(
        "relay_decision",
        sa.Column(
            "workspace",
            sa.Text,
            sa.ForeignKey("relay_workspace.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("sequence", sa.Integer, primary_key=True),
        sa.Column("ticket", sa.Integer, nullable=False),
        sa.Column("run_id", sa.Text, nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.UniqueConstraint("workspace", "run_id"),
    )
    db = op.get_bind()
    records = sa.table("relay_workspace", sa.column("id"), sa.column("state"))
    for key, raw in db.execute(sa.select(records.c.id, records.c.state)):
        state = json.loads(raw)
        history = state.pop("decisions", [])
        if history:
            # Historical sequence numbers end at zero. New records use the revision.
            db.execute(
                evidence.insert(),
                [
                    dict(
                        workspace=key,
                        sequence=-i,
                        ticket=r["ticket"],
                        run_id=r["runId"],
                        payload=r,
                    )
                    for i, r in enumerate(history[:100])
                ],
            )
            db.execute(
                records.update()
                .where(records.c.id == key)
                .values(state=json.dumps(state))
            )
