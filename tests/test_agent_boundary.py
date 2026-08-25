import json

import pytest
from pydantic import ValidationError

from alpha_fabric.agents.boundary import parse_proposal, synthetic_proposal


def test_synthetic_proposal_is_strict_and_compilable() -> None:
    proposal = synthetic_proposal()
    assert len(proposal.candidates) == 3
    assert proposal.candidates[0].expression == "-ret(close, 3)"


def test_boundary_rejects_unknown_fields() -> None:
    payload = synthetic_proposal().model_dump(mode="json")
    payload["unexpected"] = True
    with pytest.raises(ValidationError):
        parse_proposal(json.dumps(payload))


def test_boundary_rejects_arbitrary_python() -> None:
    payload = synthetic_proposal().model_dump(mode="json")
    payload["candidates"][0]["expression"] = "__import__('os').system('whoami')"
    with pytest.raises(ValidationError):
        parse_proposal(json.dumps(payload))
