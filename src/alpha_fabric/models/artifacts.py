"""Artifact and ledger models."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class ArtifactManifest(StrictModel):
    schema_version: Literal[1] = 1
    artifact_id: str
    role: str
    media_type: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    bytes: int = Field(ge=0)
    created_at: datetime
    producer: str
    upstream_hashes: tuple[str, ...] = ()
    row_count: int | None = Field(default=None, ge=0)
    columns: tuple[str, ...] = ()
    min_session: str | None = None
    max_session: str | None = None

    @field_validator("upstream_hashes")
    @classmethod
    def hashes_valid(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if any(len(value) != 64 or set(value) - set("0123456789abcdef") for value in values):
            raise ValueError("upstream hashes must be lowercase SHA-256")
        return values


class LedgerEvent(StrictModel):
    schema_version: Literal[1] = 1
    event_id: str
    event_type: str
    created_at: datetime
    actor: str
    campaign_id: str | None = None
    experiment_id: str | None = None
    from_state: str | None = None
    to_state: str | None = None
    idempotency_key: str
    input_hashes: tuple[str, ...] = ()
    output_hashes: tuple[str, ...] = ()
    payload: dict[str, Any] = Field(default_factory=dict)
