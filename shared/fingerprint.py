"""Canonical fingerprints of already validated fields. URL spelling is significant."""

import hashlib
import json
from datetime import UTC, datetime


def normalize(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.utcoffset() is None:
        raise ValueError("Explicit timezone required")
    return value.astimezone(UTC)


def key_hash(key: str) -> bytes:
    if not key:
        raise ValueError("Empty key")
    return hashlib.sha256(key.encode("utf-8")).digest()


def request_hash(
    longurl: str, custom_alias: str | None = None, expiry: datetime | None = None
) -> bytes:
    instant = normalize(expiry)
    encoded = json.dumps(
        {
            "longurl": longurl,
            "custom_alias": custom_alias,
            "expiry": instant.isoformat(timespec="microseconds") if instant else None,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(encoded.encode("utf-8")).digest()
