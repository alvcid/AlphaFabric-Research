"""Offline, deterministic, synthetic end-to-end AlphaFabric demonstration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from pydantic import Field

from alpha_fabric.agents.boundary import ProposalCandidate, synthetic_proposal
from alpha_fabric.core.artifacts import ArtifactStore
from alpha_fabric.core.ledger import Ledger
from alpha_fabric.evaluation.metrics import (
    daily_rank_ic,
    long_short_cost_diagnostics,
    moving_block_bootstrap,
    quarter_stability,
)
from alpha_fabric.evaluation.multiple_testing import benjamini_hochberg
from alpha_fabric.evaluation.robustness import robustness_diagnostics
from alpha_fabric.ids import stable_id, utc_now
from alpha_fabric.models.artifacts import LedgerEvent, StrictModel
from alpha_fabric.sdk.dsl import evaluate_expression


class DemoConfig(StrictModel):
    seed: int = 20260825
    symbols: int = Field(default=120, ge=60, le=500)
    discovery_sessions: int = Field(default=160, ge=80)
    validation_sessions: int = Field(default=40, ge=20)
    holdout_sessions: int = Field(default=40, ge=20)
    embedded_effect: float = Field(default=0.003, gt=0, le=0.02)
    noise_scale: float = Field(default=0.01, gt=0, le=0.1)
    bootstrap_samples: int = Field(default=300, ge=100, le=10_000)


@dataclass(frozen=True)
class DemoRun:
    report: dict[str, Any]
    artifact_sha256: str
    artifact_root: Path
    ledger_appended: bool


def load_config(path: Path) -> DemoConfig:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Demo configuration must be a YAML mapping")
    return DemoConfig.model_validate(payload, strict=True)


def build_synthetic_panel(config: DemoConfig) -> pd.DataFrame:
    """Create a seeded panel with an explicitly embedded, non-market relationship."""
    rng = np.random.default_rng(config.seed)
    total = config.discovery_sessions + config.validation_sessions + config.holdout_sessions
    sessions = pd.bdate_range("2020-01-02", periods=total)
    symbols = [f"SYN{index:03d}" for index in range(config.symbols)]
    index = pd.MultiIndex.from_product([symbols, sessions], names=["symbol", "session"])
    frame = index.to_frame(index=False)
    returns = rng.normal(0.0002, 0.012, size=(config.symbols, total))
    frame["close"] = (100.0 * np.exp(np.cumsum(returns, axis=1))).reshape(-1)
    frame["volume"] = rng.lognormal(13.0, 0.45, len(frame))
    frame["dollar_volume"] = frame["close"] * frame["volume"]
    frame["median_dollar_volume_60"] = (
        frame.groupby("symbol", observed=True)["dollar_volume"]
        .rolling(60, min_periods=1)
        .median()
        .reset_index(level=0, drop=True)
    )
    embedded_signal = evaluate_expression("-ret(close, 3)", frame)
    cross_sectional = embedded_signal.groupby(frame["session"], observed=True).rank(pct=True) - 0.5
    frame["target"] = config.embedded_effect * cross_sectional.fillna(0.0) + rng.normal(
        0.0, config.noise_scale, len(frame)
    )
    return frame


def split_sessions(frame: pd.DataFrame, config: DemoConfig) -> dict[str, pd.Series]:
    sessions = pd.Index(frame["session"].drop_duplicates().sort_values())
    first = config.discovery_sessions
    second = first + config.validation_sessions
    return {
        "discovery": frame["session"].isin(sessions[:first]),
        "validation": frame["session"].isin(sessions[first:second]),
        "holdout": frame["session"].isin(sessions[second:]),
    }


def _candidate_metrics(
    candidate: ProposalCandidate,
    frame: pd.DataFrame,
    mask: pd.Series,
    config: DemoConfig,
) -> tuple[dict[str, float | int | str], pd.Series]:
    prediction = evaluate_expression(candidate.expression, frame)
    min_size = min(100, config.symbols)
    ic = daily_rank_ic(
        prediction[mask], frame.loc[mask, "target"], frame.loc[mask, "session"], min_size=min_size
    )
    lower, p_value = moving_block_bootstrap(
        ic, block_length=10, samples=config.bootstrap_samples, seed=config.seed
    )
    return (
        {
            "label": candidate.label,
            "expression": candidate.expression,
            "sessions_evaluated": len(ic),
            "mean_daily_rank_ic": float(ic.mean()),
            "bootstrap_5pct_lower": lower,
            "one_sided_p_value": p_value,
            "positive_quarter_fraction": quarter_stability(ic),
        },
        prediction,
    )


def run_demo(config: DemoConfig, artifact_root: Path) -> DemoRun:
    frame = build_synthetic_panel(config)
    masks = split_sessions(frame, config)
    proposal = synthetic_proposal()

    validation: list[dict[str, float | int | str]] = []
    predictions: dict[str, pd.Series] = {}
    for candidate in proposal.candidates:
        metrics, prediction = _candidate_metrics(candidate, frame, masks["validation"], config)
        validation.append(metrics)
        predictions[candidate.label] = prediction
    adjusted = benjamini_hochberg([float(item["one_sided_p_value"]) for item in validation])
    for item, value in zip(validation, adjusted, strict=True):
        item["bh_adjusted_p_value"] = value

    selected = max(validation, key=lambda item: float(item["mean_daily_rank_ic"]))
    selected_candidate = next(
        candidate for candidate in proposal.candidates if candidate.label == selected["label"]
    )
    holdout, selected_prediction = _candidate_metrics(
        selected_candidate, frame, masks["holdout"], config
    )
    baseline = evaluate_expression("ret(close, 1)", frame)
    robustness = robustness_diagnostics(
        baseline[masks["holdout"]],
        selected_prediction[masks["holdout"]],
        frame.loc[masks["holdout"], "target"],
        frame.loc[masks["holdout"], "session"],
        frame.loc[masks["holdout"], "dollar_volume"],
        outlier_abs_threshold=0.04,
        min_size=min(100, config.symbols),
    )
    costs = long_short_cost_diagnostics(
        selected_prediction[masks["holdout"]],
        frame.loc[masks["holdout"], "target"],
        frame.loc[masks["holdout"], "session"],
        frame.loc[masks["holdout"], "symbol"],
    )
    report: dict[str, Any] = {
        "schema_version": 1,
        "data_classification": "synthetic_known_answer",
        "seed": config.seed,
        "rows": len(frame),
        "symbols": config.symbols,
        "split_sessions": {
            "discovery": config.discovery_sessions,
            "validation": config.validation_sessions,
            "holdout": config.holdout_sessions,
        },
        "proposal_boundary": "fixed_public_mock_replacing_private_model_adapter",
        "candidate_count": len(proposal.candidates),
        "selection_rule": "maximum validation mean daily rank IC",
        "validation": validation,
        "selected_candidate": selected_candidate.label,
        "holdout": holdout,
        "holdout_robustness": robustness,
        "holdout_cost_diagnostics": costs,
        "limitations": [
            "Synthetic data is a pipeline known-answer test, not evidence of market alpha.",
            "The public demo does not contain private datasets, prompts, or provider credentials.",
            "Cost diagnostics are simplified research diagnostics, not an execution simulator.",
        ],
    }

    store = ArtifactStore(artifact_root)
    manifest = store.put_json(report, role="public_demo_evaluation", producer="alpha_fabric.demo")
    ledger = Ledger(artifact_root / "ledger.jsonl")
    key = stable_id("idem", "public-demo-v1", manifest.sha256)
    appended = ledger.append(
        LedgerEvent(
            event_id=stable_id("evt", key),
            event_type="public_demo_evaluated",
            created_at=utc_now(),
            actor="public-demo",
            idempotency_key=key,
            output_hashes=(manifest.sha256,),
            payload={"data_classification": "synthetic_known_answer"},
        )
    )
    return DemoRun(report, manifest.sha256, artifact_root.resolve(), appended)


def report_json(run: DemoRun) -> str:
    output = dict(run.report)
    output["artifact_sha256"] = run.artifact_sha256
    output["ledger_appended"] = run.ledger_appended
    return json.dumps(output, indent=2, sort_keys=True)
