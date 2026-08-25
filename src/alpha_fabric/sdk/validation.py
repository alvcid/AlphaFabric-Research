"""Feature output and causal invariance validation."""

from __future__ import annotations

import numpy as np
import pandas as pd


def validate_feature_output(output: pd.DataFrame, inputs: pd.DataFrame) -> None:
    required = ["session", "symbol", "value"]
    if list(output.columns) != required:
        raise ValueError(f"Feature output columns must be exactly {required}")
    if output.duplicated(["session", "symbol"]).any():
        raise ValueError("Feature output contains duplicate identities")
    if np.isinf(output["value"].dropna().to_numpy()).any():
        raise ValueError("Feature output contains infinity")
    valid_ids = pd.MultiIndex.from_frame(inputs[["session", "symbol"]])
    output_ids = pd.MultiIndex.from_frame(output[["session", "symbol"]])
    if not output_ids.isin(valid_ids).all():
        raise ValueError("Feature output contains identities absent from input")


def assert_causal_prefix(
    compute: object,
    frame: pd.DataFrame,
    cutoff: pd.Timestamp,
    *,
    atol: float = 1e-12,
) -> None:
    full = compute(frame.copy())  # type: ignore[operator]
    prefix_input = frame[pd.to_datetime(frame["session"]) <= cutoff].copy()
    prefix = compute(prefix_input)  # type: ignore[operator]
    full_prefix = full[pd.to_datetime(full["session"]) <= cutoff]
    merged = prefix.merge(full_prefix, on=["session", "symbol"], suffixes=("_prefix", "_full"))
    if len(merged) != len(prefix) or not np.allclose(
        merged["value_prefix"], merged["value_full"], equal_nan=True, atol=atol
    ):
        raise ValueError("Feature violates causal prefix invariance")
