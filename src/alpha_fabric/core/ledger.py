"""Append-only JSONL scientific ledger."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from alpha_fabric.hashing import canonical_json_bytes
from alpha_fabric.models.artifacts import LedgerEvent


class Ledger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def append(self, event: LedgerEvent) -> bool:
        existing = self.by_idempotency_key(event.idempotency_key)
        if existing is not None:
            return False
        line = canonical_json_bytes(event) + b"\n"
        with self.path.open("ab", buffering=0) as handle:
            handle.write(line)
            os.fsync(handle.fileno())
        return True

    def events(self) -> Iterator[LedgerEvent]:
        with self.path.open("r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    yield LedgerEvent.model_validate_json(line, strict=True)
                except Exception as exc:
                    raise ValueError(f"Invalid ledger event at line {number}") from exc

    def by_idempotency_key(self, key: str) -> LedgerEvent | None:
        return next((event for event in self.events() if event.idempotency_key == key), None)
