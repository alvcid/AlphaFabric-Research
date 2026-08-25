from datetime import UTC, datetime
from pathlib import Path

import pytest

from alpha_fabric.core.ledger import Ledger
from alpha_fabric.core.recovery import latest_campaign_state, operation_completed
from alpha_fabric.models.artifacts import LedgerEvent
from alpha_fabric.models.states import CampaignState, ExperimentState, assert_transition


def test_recovery_replays_latest_state(tmp_path: Path) -> None:
    ledger = Ledger(tmp_path / "ledger.jsonl")
    for index, state in enumerate(("POLICY_FROZEN", "RUNNING")):
        ledger.append(
            LedgerEvent(
                event_id=f"evt_{index}",
                event_type="transition",
                created_at=datetime.now(UTC),
                actor="pytest",
                to_state=state,
                idempotency_key=f"transition-{index}",
            )
        )
    assert latest_campaign_state(ledger) == "RUNNING"
    assert operation_completed(ledger, "transition-1")
    assert not operation_completed(ledger, "missing")


def test_state_machines_allow_only_declared_transitions() -> None:
    assert_transition(CampaignState.DRAFT, CampaignState.POLICY_FROZEN)
    assert_transition(ExperimentState.SOURCE_DISCOVERY, ExperimentState.IDEA_CANDIDATE)
    with pytest.raises(ValueError):
        assert_transition(CampaignState.DRAFT, CampaignState.COMPLETED)
    with pytest.raises(ValueError):
        assert_transition(CampaignState.DRAFT, ExperimentState.DONE)
