"""Campaign and experiment state definitions."""

from __future__ import annotations

from enum import StrEnum


class CampaignState(StrEnum):
    DRAFT = "DRAFT"
    POLICY_FROZEN = "POLICY_FROZEN"
    RUNNING = "RUNNING"
    PAUSE_REQUESTED = "PAUSE_REQUESTED"
    PAUSED = "PAUSED"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ExperimentState(StrEnum):
    SOURCE_DISCOVERY = "SOURCE_DISCOVERY"
    IDEA_CANDIDATE = "IDEA_CANDIDATE"
    RESEARCH_SPEC_DRAFT = "RESEARCH_SPEC_DRAFT"
    RESEARCH_SPEC_FROZEN = "RESEARCH_SPEC_FROZEN"
    IMPLEMENTED = "IMPLEMENTED"
    VALIDATED = "VALIDATED"
    ADVERSARIAL_REVIEWED = "ADVERSARIAL_REVIEWED"
    ROBUSTNESS_TESTED = "ROBUSTNESS_TESTED"
    DECIDED = "DECIDED"
    MEMORY_UPDATED = "MEMORY_UPDATED"
    DONE = "DONE"
    BLOCKED = "BLOCKED"


CAMPAIGN_TRANSITIONS: dict[CampaignState, set[CampaignState]] = {
    CampaignState.DRAFT: {CampaignState.POLICY_FROZEN},
    CampaignState.POLICY_FROZEN: {CampaignState.RUNNING, CampaignState.BLOCKED},
    CampaignState.RUNNING: {
        CampaignState.PAUSE_REQUESTED,
        CampaignState.BLOCKED,
        CampaignState.COMPLETED,
        CampaignState.FAILED,
    },
    CampaignState.PAUSE_REQUESTED: {CampaignState.PAUSED},
    CampaignState.PAUSED: {CampaignState.RUNNING, CampaignState.BLOCKED},
    CampaignState.BLOCKED: {CampaignState.RUNNING, CampaignState.PAUSED, CampaignState.FAILED},
    CampaignState.COMPLETED: set(),
    CampaignState.FAILED: set(),
}


_ORDER = [
    ExperimentState.SOURCE_DISCOVERY,
    ExperimentState.IDEA_CANDIDATE,
    ExperimentState.RESEARCH_SPEC_DRAFT,
    ExperimentState.RESEARCH_SPEC_FROZEN,
    ExperimentState.IMPLEMENTED,
    ExperimentState.VALIDATED,
    ExperimentState.ADVERSARIAL_REVIEWED,
    ExperimentState.ROBUSTNESS_TESTED,
    ExperimentState.DECIDED,
    ExperimentState.MEMORY_UPDATED,
    ExperimentState.DONE,
]
EXPERIMENT_TRANSITIONS: dict[ExperimentState, set[ExperimentState]] = {
    current: ({_ORDER[index + 1], ExperimentState.BLOCKED} if index < len(_ORDER) - 1 else set())
    for index, current in enumerate(_ORDER)
}
EXPERIMENT_TRANSITIONS[ExperimentState.BLOCKED] = set(_ORDER)


def assert_transition(
    current: CampaignState | ExperimentState, target: CampaignState | ExperimentState
) -> None:
    valid = False
    if isinstance(current, CampaignState) and isinstance(target, CampaignState):
        valid = target in CAMPAIGN_TRANSITIONS[current]
    elif isinstance(current, ExperimentState) and isinstance(target, ExperimentState):
        valid = target in EXPERIMENT_TRANSITIONS[current]
    if not valid:
        raise ValueError(f"Invalid state transition: {current} -> {target}")
