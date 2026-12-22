"""PostgreSQL storage contracts. Keys and payloads arrive as opaque digests."""

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


identifiers = sa.Sequence(
    "shortcode_sequence",
    start=1,
    cycle=False,
    data_type=sa.BigInteger(),
    metadata=Base.metadata,
)


class Mapping(Base):
    __tablename__ = "url_mappings"
    short_code: Mapped[str] = mapped_column(
        sa.String(20, collation="C"), primary_key=True
    )
    original_url: Mapped[str] = mapped_column(sa.Text)
    generated_id: Mapped[int | None] = mapped_column(sa.BigInteger, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()")
    )
    expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    __table_args__ = (
        sa.CheckConstraint("short_code ~ '^[A-Za-z0-9_-]{1,20}$'", name="valid_code"),
        sa.CheckConstraint("original_url <> ''", name="destination_present"),
        sa.CheckConstraint("generated_id > 0", name="positive_identifier"),
        sa.CheckConstraint("expires_at > created_at", name="future_expiry"),
        sa.Index(
            "ix_mapping_expiry",
            "expires_at",
            "short_code",
            postgresql_where=sa.text("expires_at IS NOT NULL"),
        ),
    )


class Idempotency(Base):
    __tablename__ = "idempotency_records"
    key_hash: Mapped[bytes] = mapped_column(sa.LargeBinary, primary_key=True)
    request_hash: Mapped[bytes] = mapped_column(sa.LargeBinary)
    short_code: Mapped[str] = mapped_column(
        sa.String(20, collation="C"),
        sa.ForeignKey("url_mappings.short_code", ondelete="CASCADE"),
    )
    created_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), index=True)
    __table_args__ = (
        sa.CheckConstraint(
            "octet_length(key_hash)=32 AND octet_length(request_hash)=32",
            name="digest_sizes",
        ),
        sa.CheckConstraint("expires_at > created_at", name="key_lifetime"),
        sa.Index("ix_key_mapping", "short_code"),
    )
