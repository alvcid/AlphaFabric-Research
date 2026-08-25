import numpy as np
import pandas as pd
import pytest

from alpha_fabric.sdk.dsl import DslError, compile_expression, evaluate_expression, perturb_windows
from alpha_fabric.sdk.validation import assert_causal_prefix, validate_feature_output


def frame() -> pd.DataFrame:
    size = 30
    close = pd.Series(np.linspace(10.0, 20.0, size))
    return pd.DataFrame(
        {
            "session": pd.date_range("2020-01-01", periods=size, freq="B"),
            "symbol": "SYN",
            "open": close - 0.1,
            "high": close + 0.2,
            "low": close - 0.2,
            "close": close,
            "volume": np.linspace(1000.0, 2000.0, size),
            "dollar_volume": close * np.linspace(1000.0, 2000.0, size),
            "median_dollar_volume_60": 10000.0,
        }
    )


@pytest.mark.parametrize(
    "expression",
    (
        "delta(close, 3)",
        "product(ret(close, 1) + 1, 3)",
        "ts_rank(close, 5)",
        "correlation(ret(close, 1), ret(volume, 1), 5)",
        "covariance(close, volume, 5)",
        "argmax(high, 5)",
        "argmin(low, 5)",
        "decay_linear(close, 5)",
        "signed_power(ret(close, 1), 2)",
        "rank(close) + abs(delta(close, 1))",
        "log1p(volume) + sign(ret(close, 1))",
        "min(close, 3) + max(close, 3) + sum(close, 3) + std(close, 3)",
    ),
)
def test_extended_operators_execute(expression: str) -> None:
    result = evaluate_expression(expression, frame())
    assert len(result) == 30
    assert result.notna().any()


@pytest.mark.parametrize(
    "expression",
    (
        "ret(close, -1)",
        "mean(close, 3.5)",
        "correlation(close, volume)",
        "signed_power(close, volume)",
        "abs(close, 2)",
        "ret(close, 505)",
        "close // 2",
    ),
)
def test_invalid_formulas_fail(expression: str) -> None:
    with pytest.raises(DslError):
        compile_expression(expression)


def test_window_perturbation_is_bounded_and_deterministic() -> None:
    expression = "correlation(ret(close, 2), ret(volume, 3), 10)"
    assert perturb_windows(expression, 0.8) == "correlation(ret(close, 1), ret(volume, 2), 8)"
    with pytest.raises(DslError):
        perturb_windows(expression, 2.0)


def test_feature_contract_and_causal_prefix() -> None:
    inputs = frame()

    def compute(data: pd.DataFrame) -> pd.DataFrame:
        return data[["session", "symbol"]].assign(value=evaluate_expression("ret(close, 3)", data))

    output = compute(inputs)
    validate_feature_output(output, inputs)
    assert_causal_prefix(compute, inputs, pd.Timestamp("2020-01-24"))


def test_feature_contract_rejects_invalid_outputs() -> None:
    inputs = frame()
    with pytest.raises(ValueError, match="columns"):
        validate_feature_output(inputs[["session", "symbol"]], inputs)
    duplicate = pd.concat(
        [inputs.iloc[:1][["session", "symbol"]].assign(value=1.0)] * 2, ignore_index=True
    )
    with pytest.raises(ValueError, match="duplicate"):
        validate_feature_output(duplicate, inputs)
    with pytest.raises(ValueError, match="infinity"):
        validate_feature_output(inputs[["session", "symbol"]].assign(value=float("inf")), inputs)
    foreign = inputs.iloc[:1][["session", "symbol"]].assign(value=1.0, symbol="OTHER")
    with pytest.raises(ValueError, match="absent"):
        validate_feature_output(foreign, inputs)
