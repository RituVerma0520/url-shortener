"""Create the mapping namespace and transactional claim storage."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE shortcode_sequence AS bigint "
        "START WITH 1 INCREMENT BY 1 NO CYCLE"
    )
    op.create_table(
        "url_mappings",
        sa.Column("short_code", sa.String(20, collation="C"), primary_key=True),
        sa.Column("original_url", sa.Text, nullable=False),
        sa.Column("generated_id", sa.BigInteger, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("clock_timestamp()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("short_code ~ '^[A-Za-z0-9_-]{1,20}$'", name="valid_code"),
        sa.CheckConstraint("original_url <> ''", name="destination_present"),
        sa.CheckConstraint("generated_id > 0", name="positive_identifier"),
        sa.CheckConstraint("expires_at > created_at", name="future_expiry"),
    )
    op.create_index(
        "ix_mapping_expiry",
        "url_mappings",
        ["expires_at", "short_code"],
        postgresql_where=sa.text("expires_at IS NOT NULL"),
    )
    op.create_table(
        "idempotency_records",
        sa.Column("key_hash", sa.LargeBinary, primary_key=True),
        sa.Column("request_hash", sa.LargeBinary, nullable=False),
        sa.Column(
            "short_code",
            sa.String(20, collation="C"),
            sa.ForeignKey("url_mappings.short_code", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "octet_length(key_hash)=32 AND octet_length(request_hash)=32",
            name="digest_sizes",
        ),
        sa.CheckConstraint("expires_at > created_at", name="key_lifetime"),
    )
    op.create_index(
        "ix_idempotency_records_expires_at", "idempotency_records", ["expires_at"]
    )
    op.create_index("ix_key_mapping", "idempotency_records", ["short_code"])


def downgrade() -> None:
    op.drop_table("idempotency_records")
    op.drop_table("url_mappings")
    op.execute("DROP SEQUENCE shortcode_sequence")
