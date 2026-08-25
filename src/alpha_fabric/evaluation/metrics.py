"""Known-answer quantitative metrics and block bootstrap."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def daily_rank_ic(
    prediction: pd.Series, target: pd.Series, sessions: pd.Series, min_size: int = 100
) -> pd.Series:
    frame = pd.DataFrame({"prediction": prediction, "target": target, "session": sessions}).dropna()

    def calculate(group: pd.DataFrame) -> float:
        if (
            len(group) < min_size
            or group["prediction"].nunique() < 3
            or group["target"].nunique() < 3
        ):
            return np.nan
        value = spearmanr(group["prediction"], group["target"]).statistic
        return float(value) if np.isfinite(value) else np.nan

    observations: dict[pd.Timestamp, float] = {}
    for session, group in frame.groupby("session", sort=True, observed=True):
        value = calculate(pd.DataFrame(group))
        if np.isfinite(value):
            observations[pd.Timestamp(str(session))] = value
    return pd.Series(observations, dtype=float).sort_index()


def moving_block_bootstrap(
    values: pd.Series,
    *,
    block_length: int = 20,
    samples: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    array = values.dropna().to_numpy(dtype=float)
    if len(array) < block_length * 2:
        return float("nan"), 1.0
    rng = np.random.default_rng(seed)
    means = np.empty(samples)
    null_means = np.empty(samples)
    observed_mean = float(array.mean())
    centered = array - observed_mean
    starts_max = max(1, len(array) - block_length + 1)
    blocks_needed = int(np.ceil(len(array) / block_length))
    for index in range(samples):
        starts = rng.integers(0, starts_max, size=blocks_needed)
        sample = np.concatenate([array[start : start + block_length] for start in starts])[
            : len(array)
        ]
        means[index] = sample.mean()
        null_sample = np.concatenate([centered[start : start + block_length] for start in starts])[
            : len(array)
        ]
        null_means[index] = null_sample.mean()
    lower = float(np.quantile(means, 0.05))
    p_value = float((np.count_nonzero(null_means >= observed_mean) + 1) / (samples + 1))
    return lower, p_value


def quarter_stability(values: pd.Series) -> float:
    if values.empty:
        return 0.0
    index = pd.DatetimeIndex(values.index)
    quarters = values.groupby(index.to_period("Q")).mean()
    return float((quarters >= 0).mean())


def max_positive_year_contribution(values: pd.Series) -> float:
    positive = values.clip(lower=0)
    total = float(positive.sum())
    if total <= 0:
        return 1.0
    yearly = positive.groupby(pd.DatetimeIndex(positive.index).year).sum()
    return float(yearly.max() / total)


def long_short_cost_diagnostics(
    signal: pd.Series,
    target: pd.Series,
    sessions: pd.Series,
    symbols: pd.Series,
    *,
    cost_bps: tuple[int, ...] = (5, 10, 25),
) -> dict[str, float]:
    """Approximate daily decile spread and observed one-way turnover for feature triage."""
    frame = pd.DataFrame(
        {"signal": signal, "target": target, "session": sessions, "symbol": symbols}
    ).dropna()
    ranks = frame.groupby("session", observed=True)["signal"].rank(pct=True)
    top = ranks >= 0.9
    bottom = ranks <= 0.1
    top_count = top.groupby(frame["session"], observed=True).transform("sum").clip(lower=1)
    bottom_count = bottom.groupby(frame["session"], observed=True).transform("sum").clip(lower=1)
    frame["weight"] = np.where(top, 0.5 / top_count, np.where(bottom, -0.5 / bottom_count, 0.0))
    frame = frame.sort_values(["symbol", "session"], kind="mergesort")
    previous = frame.groupby("symbol", observed=True)["weight"].shift(1).fillna(0.0)
    frame["traded"] = (frame["weight"] - previous).abs()
    frame["pnl"] = frame["weight"] * frame["target"]
    daily_gross = frame.groupby("session", observed=True)["pnl"].sum()
    daily_turnover = frame.groupby("session", observed=True)["traded"].sum() / 2.0
    results = {
        "candidate_gross_spread": float(daily_gross.mean()),
        "candidate_observed_turnover": float(daily_turnover.mean()),
    }
    for bps in cost_bps:
        net = daily_gross - daily_turnover * (2.0 * bps / 10_000.0)
        results[f"candidate_net_spread_{bps}bps"] = float(net.mean())
    return results
