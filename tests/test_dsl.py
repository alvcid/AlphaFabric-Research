import pandas as pd
import pytest

from alpha_fabric.sdk.dsl import DslError, compile_expression, evaluate_expression


def test_dsl_rejects_attributes_and_future_looking_names() -> None:
    with pytest.raises(DslError):
        compile_expression("close.shift(-1)")
    with pytest.raises(DslError):
        compile_expression("future_return")


def test_causal_delay_uses_only_prior_rows_per_symbol() -> None:
    frame = pd.DataFrame(
        {
            "symbol": ["A", "A", "A", "B", "B", "B"],
            "session": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"] * 2),
            "close": [10.0, 20.0, 40.0, 5.0, 10.0, 20.0],
        }
    )
    result = evaluate_expression("delay(close, 1)", frame)
    assert pd.isna(result.iloc[0]) and pd.isna(result.iloc[3])
    assert result.tolist()[1:3] == [10.0, 20.0]
    assert result.tolist()[4:6] == [5.0, 10.0]
