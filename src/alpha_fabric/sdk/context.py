"""Capability-limited feature execution context."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict


class FeatureContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    cutoff: date
    allowed_columns: tuple[str, ...]
    seed: int
    experiment_id: str
    feature_version: str
