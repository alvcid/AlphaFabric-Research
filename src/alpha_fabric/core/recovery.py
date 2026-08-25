"""Recovery helpers for projections derived from the ledger."""

from __future__ import annotations

from alpha_fabric.core.ledger import Ledger


def latest_campaign_state(ledger: Ledger, default: str = "DRAFT") -> str:
    state = default
    for event in ledger.events():
        if event.to_state:
            state = event.to_state
    return state


def operation_completed(ledger: Ledger, idempotency_key: str) -> bool:
    return ledger.by_idempotency_key(idempotency_key) is not None
