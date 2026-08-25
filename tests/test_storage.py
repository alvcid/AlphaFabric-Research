from pathlib import Path

from alpha_fabric.core.artifacts import ArtifactStore
from alpha_fabric.core.ledger import Ledger
from alpha_fabric.ids import stable_id, utc_now
from alpha_fabric.models.artifacts import LedgerEvent


def test_content_addressed_store_deduplicates_bytes(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path)
    first = store.put_json({"value": 1}, role="test", producer="pytest")
    second = store.put_json({"value": 1}, role="test", producer="pytest")
    assert first.sha256 == second.sha256
    assert store.read_json(first.sha256) == {"value": 1}
    assert len(list((tmp_path / "objects").rglob("*.json"))) == 2  # object + manifest


def test_ledger_idempotency_key_prevents_duplicate_event(tmp_path: Path) -> None:
    ledger = Ledger(tmp_path / "ledger.jsonl")
    event = LedgerEvent(
        event_id=stable_id("evt", "same-operation"),
        event_type="test",
        created_at=utc_now(),
        actor="pytest",
        idempotency_key="same-operation",
    )
    assert ledger.append(event) is True
    assert ledger.append(event) is False
    assert len(list(ledger.events())) == 1
