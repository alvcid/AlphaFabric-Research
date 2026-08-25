import numpy as np
import pandas as pd
import pytest

from alpha_fabric.evaluation.metrics import daily_rank_ic
from alpha_fabric.evaluation.multiple_testing import benjamini_hochberg


def test_daily_rank_ic_known_answer() -> None:
    prediction = pd.Series(np.tile(np.arange(100), 2))
    target = prediction.copy()
    sessions = pd.Series(np.repeat(pd.to_datetime(["2024-01-01", "2024-01-02"]), 100))
    result = daily_rank_ic(prediction, target, sessions)
    assert result.tolist() == pytest.approx([1.0, 1.0])


def test_benjamini_hochberg_known_answer_and_order() -> None:
    adjusted = benjamini_hochberg([0.01, 0.04, 0.03])
    assert adjusted == [0.03, 0.04, 0.04]
