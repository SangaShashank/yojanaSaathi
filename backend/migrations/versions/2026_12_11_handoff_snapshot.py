"""Fingerprint handoff snapshots and align rejection indexes."""

import sqlalchemy as sa
from alembic import op


revision = "handoff_snapshot_02"
down_revision = "case_access_01"
branch_labels = None
depends_on = None

INDEX_COLUMNS = (
    ("rejection_evidence", "content_hash"),
    ("rejection_evidence", "rejection_event_id"),
    ("recovery_actions", "rejection_event_id"),
)


def upgrade():
    op.add_column("handoff_packages", sa.Column("snapshot_digest", sa.String(64), nullable=True))
    for table, column in INDEX_COLUMNS:
        op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade():
    for table, column in reversed(INDEX_COLUMNS):
        op.drop_index(f"ix_{table}_{column}", table_name=table)
    op.drop_column("handoff_packages", "snapshot_digest")
