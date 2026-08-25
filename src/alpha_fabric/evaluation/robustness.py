"""Predeclared stability, concentration, outlier and universe diagnostics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from alpha_fabric.evaluation.metrics import daily_rank_ic


def robustness_diagnostics(
    baseline_prediction: pd.Series,
    augmented_prediction: pd.Series,
    target: pd.Series,
    sessions: pd.Series,
    liquidity: pd.Series,
    *,
    outlier_abs_threshold: float,
    min_size: int = 100,
) -> dict[str, float]:
    results: dict[str, float] = {}
    base_ic = daily_rank_ic(baseline_prediction, target, sessions, min_size=min_size)
    augmented_ic = daily_rank_ic(augmented_prediction, target, sessions, min_size=min_size)
    primary_delta = float((augmented_ic - base_ic).dropna().mean())
    base_sign = np.sign(primary_delta)
    signs: list[float] = []
    for label, mask in {
        "without_target_outliers": target.abs() <= outlier_abs_threshold,
        "high_liquidity": liquidity >= liquidity.quantile(0.5),
        "low_liquidity": liquidity < liquidity.quantile(0.5),
        "even_dates": pd.to_datetime(sessions).dt.dayofyear.mod(2).eq(0),
        "odd_dates": pd.to_datetime(sessions).dt.dayofyear.mod(2).eq(1),
    }.items():
        baseline_ic = daily_rank_ic(
            baseline_prediction[mask],
            target[mask],
            sessions[mask],
            min_size=max(50, min_size // 2),
        )
        candidate_ic = daily_rank_ic(
            augmented_prediction[mask],
            target[mask],
            sessions[mask],
            min_size=max(50, min_size // 2),
        )
        delta = (candidate_ic - baseline_ic).dropna()
        mean_delta = float(delta.mean()) if not delta.empty else 0.0
        results[f"delta_ic_{label}"] = mean_delta
        signs.append(float(np.sign(mean_delta)))
    results["sign_stability"] = (
        float(np.mean([sign == base_sign for sign in signs])) if signs else 0.0
    )
    return results
