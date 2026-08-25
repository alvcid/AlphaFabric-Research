"""Stable typed identifiers and UTC timestamps."""

from __future__ import annotations

import secrets
import time
from datetime import UTC, datetime
from hashlib import sha256

_ENCODING = "0123456789abcdefghjkmnpqrstvwxyz"


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_iso(value: datetime | None = None) -> str:
    current = value or utc_now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _base32(number: int, width: int) -> str:
    chars: list[str] = []
    for _ in range(width):
        chars.append(_ENCODING[number & 31])
        number >>= 5
    return "".join(reversed(chars))


def new_id(prefix: str) -> str:
    if not prefix.isalpha() or not prefix.islower():
        raise ValueError("ID prefix must contain lowercase ASCII letters")
    timestamp_ms = int(time.time() * 1000)
    randomness = secrets.randbits(80)
    return f"{prefix}_{_base32(timestamp_ms, 10)}{_base32(randomness, 16)}"


def stable_id(prefix: str, *parts: str) -> str:
    """Create a deterministic semantic-operation ID for crash-safe replay."""
    if not prefix.isalpha() or not prefix.islower():
        raise ValueError("ID prefix must contain lowercase ASCII letters")
    payload = "\x1f".join(parts).encode("utf-8")
    return f"{prefix}_{sha256(payload).hexdigest()[:26]}"
