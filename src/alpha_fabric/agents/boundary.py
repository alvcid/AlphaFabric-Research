"""Strict boundary between probabilistic proposal generation and deterministic execution.

The public repository intentionally contains no model credentials or private adapter.  A real
provider may produce the JSON payload, but it must pass this schema and the DSL compiler before
any expression can reach evaluation.
"""

from __future__ import annotations

from pydantic import Field, field_validator

from alpha_fabric.models.artifacts import StrictModel
from alpha_fabric.sdk.dsl import compile_expression


class ProposalCandidate(StrictModel):
    label: str = Field(min_length=1, max_length=80)
    expression: str = Field(min_length=1, max_length=500)
    rationale: str = Field(min_length=1, max_length=500)

    @field_validator("expression")
    @classmethod
    def expression_is_safe_dsl(cls, value: str) -> str:
        compile_expression(value)
        return value


class ProposalBatch(StrictModel):
    schema_version: int = Field(default=1, ge=1, le=1)
    proposal_id: str = Field(pattern=r"^public_[a-z0-9_]+$")
    candidates: tuple[ProposalCandidate, ...] = Field(min_length=1, max_length=10)


def parse_proposal(payload: str) -> ProposalBatch:
    """Fail closed on malformed JSON, unknown fields, or unsafe expressions."""
    return ProposalBatch.model_validate_json(payload, strict=True)


def synthetic_proposal() -> ProposalBatch:
    """Return a fixed proposal in place of the private model-backed adapter."""
    return ProposalBatch(
        proposal_id="public_synthetic_v1",
        candidates=(
            ProposalCandidate(
                label="short_horizon_reversal",
                expression="-ret(close, 3)",
                rationale="Synthetic known-answer candidate with a short causal lookback.",
            ),
            ProposalCandidate(
                label="medium_horizon_momentum",
                expression="ret(close, 10)",
                rationale="Contrasting causal momentum candidate.",
            ),
            ProposalCandidate(
                label="smoothed_return",
                expression="mean(ret(close, 1), 5)",
                rationale="Smoothed one-period return candidate.",
            ),
        ),
    )
