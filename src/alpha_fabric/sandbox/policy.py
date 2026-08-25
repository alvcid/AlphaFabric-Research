"""Fail-closed Docker policy."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SandboxPolicy:
    image: str = "alpha-fabric-runner:0.1.0"
    cpus: float = 4.0
    memory: str = "8g"
    pids_limit: int = 256
    timeout_seconds: int = 3600


def validate_mount(source: Path, allowed_root: Path, *, require_preholdout: bool = False) -> Path:
    resolved = source.resolve()
    try:
        resolved.relative_to(allowed_root.resolve())
    except ValueError as exc:
        raise ValueError(f"Mount escapes allowlisted root: {resolved}") from exc
    if require_preholdout and "preholdout" not in resolved.name.lower():
        raise ValueError("Dataset mount must be the physical pre-holdout file")
    return resolved
