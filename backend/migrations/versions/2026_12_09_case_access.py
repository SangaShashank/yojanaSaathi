"""Add case access credentials and keep one pending proposal per case."""

import sqlalchemy as sa
from alembic import op


revision = "case_access_01"
down_revision = "phase7reject01"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("cases", sa.Column("owner_access_digest", sa.String(64)))
    op.add_column("cases", sa.Column("operator_access_digest", sa.String(64)))
    op.execute("""
        WITH pending AS (
            SELECT id, row_number() OVER (PARTITION BY case_id ORDER BY created_at DESC, id DESC) AS position
            FROM human_confirmations WHERE status = 'PENDING'
        )
        UPDATE human_confirmations SET status = 'SUPERSEDED', resolved_at = now()
        FROM pending WHERE human_confirmations.id = pending.id AND pending.position > 1
    """)
    op.create_index(
        "uq_human_confirmations_pending_case", "human_confirmations", ["case_id"],
        unique=True, postgresql_where=sa.text("status = 'PENDING'"),
    )
    op.execute("UPDATE scheme_evaluations SET is_stale = true WHERE scheme_id = 'sukanya_samriddhi_001'")


def downgrade():
    op.drop_index("uq_human_confirmations_pending_case", table_name="human_confirmations")
    op.drop_column("cases", "operator_access_digest")
    op.drop_column("cases", "owner_access_digest")
