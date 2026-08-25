"""Deterministic Benjamini-Hochberg adjustment."""

from __future__ import annotations

import numpy as np


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    if not p_values:
        return []
    values = np.asarray(p_values, dtype=float)
    if ((values < 0) | (values > 1) | ~np.isfinite(values)).any():
        raise ValueError("p-values must be finite and within [0, 1]")
    order = np.argsort(values)
    ranked = values[order]
    adjusted = ranked * len(values) / np.arange(1, len(values) + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1].clip(0, 1)
    output = np.empty_like(adjusted)
    output[order] = adjusted
    return [float(value) for value in output]
