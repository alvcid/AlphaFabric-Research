"""Constrained, auditable expression DSL for daily OHLCV features."""

from __future__ import annotations

import ast
from dataclasses import dataclass

import numpy as np
import pandas as pd

from alpha_fabric.hashing import sha256_json

ALLOWED_NAMES = {
    "open",
    "high",
    "low",
    "close",
    "volume",
    "dollar_volume",
    "median_dollar_volume_60",
    "session_progress",
    "minute_sin",
    "minute_cos",
    "session_vwap",
}
ALLOWED_FUNCTIONS = {
    "rank",
    "delay",
    "ret",
    "mean",
    "std",
    "min",
    "max",
    "sum",
    "abs",
    "log1p",
    "sign",
    "delta",
    "product",
    "ts_rank",
    "correlation",
    "covariance",
    "argmax",
    "argmin",
    "decay_linear",
    "signed_power",
}
WINDOW_FUNCTIONS = {
    "delay",
    "ret",
    "mean",
    "std",
    "min",
    "max",
    "sum",
    "delta",
    "product",
    "ts_rank",
    "argmax",
    "argmin",
    "decay_linear",
}
THREE_ARGUMENT_WINDOW_FUNCTIONS = {"correlation", "covariance"}


class DslError(ValueError):
    pass


@dataclass(frozen=True)
class CompiledExpression:
    expression: str
    canonical: str
    digest: str


def compile_expression(expression: str) -> CompiledExpression:
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise DslError(str(exc)) from exc
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in ALLOWED_NAMES | ALLOWED_FUNCTIONS:
            raise DslError(f"Unknown DSL name: {node.id}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_FUNCTIONS:
                raise DslError("Only allowlisted DSL calls are permitted")
            _validate_call(node)
        elif not isinstance(
            node,
            (
                ast.Expression,
                ast.BinOp,
                ast.UnaryOp,
                ast.Add,
                ast.Sub,
                ast.Mult,
                ast.Div,
                ast.Pow,
                ast.USub,
                ast.UAdd,
                ast.Name,
                ast.Load,
                ast.Call,
                ast.Constant,
            ),
        ):
            raise DslError(f"Forbidden DSL syntax: {type(node).__name__}")
    canonical = ast.dump(tree, annotate_fields=True, include_attributes=False)
    return CompiledExpression(
        expression=expression, canonical=canonical, digest=sha256_json(canonical)
    )


def _validate_call(node: ast.Call) -> None:
    assert isinstance(node.func, ast.Name)
    name = node.func.id
    unary = {"rank", "abs", "log1p", "sign"}
    if name in unary and len(node.args) != 1:
        raise DslError(f"{name} requires exactly one argument")
    if name == "signed_power":
        if len(node.args) != 2 or not isinstance(node.args[1], ast.Constant):
            raise DslError("signed_power requires a series and numeric exponent")
        exponent = node.args[1].value
        if isinstance(exponent, bool) or not isinstance(exponent, (int, float)):
            raise DslError("signed_power exponent must be numeric")
    if name in WINDOW_FUNCTIONS:
        if len(node.args) != 2 or not isinstance(node.args[1], ast.Constant):
            raise DslError(f"{name} requires a series and integer window")
        _literal_window(node.args[1].value, name)
    if name in THREE_ARGUMENT_WINDOW_FUNCTIONS:
        if len(node.args) != 3 or not isinstance(node.args[2], ast.Constant):
            raise DslError(f"{name} requires two series and an integer window")
        _literal_window(node.args[2].value, name)


def _literal_window(value: object, function: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DslError(f"{function} window must be numeric")
    window = int(value)
    if value != window or window < 1 or window > 504:
        raise DslError(f"{function} window must be an integer within [1, 504]")
    return window


def perturb_windows(expression: str, factor: float) -> str:
    """Return the same DSL formula with every explicit lookback scaled deterministically."""
    if not 0.5 <= factor <= 1.5:
        raise DslError("Window perturbation factor must stay within [0.5, 1.5]")
    tree = ast.parse(compile_expression(expression).expression, mode="eval")

    class WindowPerturber(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            updated = self.generic_visit(node)
            if (
                isinstance(updated, ast.Call)
                and isinstance(updated.func, ast.Name)
                and (
                    updated.func.id in WINDOW_FUNCTIONS
                    or updated.func.id in THREE_ARGUMENT_WINDOW_FUNCTIONS
                )
            ):
                position = 1 if updated.func.id in WINDOW_FUNCTIONS else 2
                if len(updated.args) <= position or not isinstance(
                    updated.args[position], ast.Constant
                ):
                    return updated
                constant = updated.args[position]
                assert isinstance(constant, ast.Constant)
                raw = constant.value
                if not isinstance(raw, (int, float)):
                    return updated
                original = int(raw)
                if original <= 1:
                    return updated
                window = max(1, round(original * factor))
                if window == original:
                    window = original - 1 if factor < 1 else original + 1
                updated.args[position] = ast.Constant(value=window)
            return updated

    perturbed = WindowPerturber().visit(tree)
    ast.fix_missing_locations(perturbed)
    result = ast.unparse(perturbed)
    compile_expression(result)
    return result


def evaluate_expression(expression: str, frame: pd.DataFrame) -> pd.Series:
    compiled = compile_expression(expression)
    tree = ast.parse(compiled.expression, mode="eval")

    def evaluate(node: ast.AST) -> pd.Series | float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in ALLOWED_NAMES:
                raise DslError(f"Function name used as value: {node.id}")
            return frame[node.id].astype(float)
        if isinstance(node, ast.UnaryOp):
            value = evaluate(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return left**right
            raise DslError("Unsupported binary operator")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            args = [evaluate(arg) for arg in node.args]
            if name == "rank":
                series = _series(args[0], frame.index)
                return series.groupby(frame["session"], observed=True).rank(pct=True) - 0.5
            if name == "abs":
                return _series(args[0], frame.index).abs()
            if name == "log1p":
                values = _series(args[0], frame.index).clip(lower=0)
                return pd.Series(np.log1p(values.to_numpy()), index=values.index)
            if name == "sign":
                values = _series(args[0], frame.index)
                return pd.Series(np.sign(values.to_numpy()), index=values.index)
            if name == "signed_power":
                if len(args) != 2 or not isinstance(args[1], float):
                    raise DslError("signed_power requires a series and numeric exponent")
                values = _series(args[0], frame.index)
                powered: pd.Series = np.sign(values) * values.abs().pow(args[1])
                return powered
            if name in THREE_ARGUMENT_WINDOW_FUNCTIONS:
                if len(args) != 3 or not isinstance(args[2], float):
                    raise DslError(f"{name} requires two series and an integer window")
                left = _series(args[0], frame.index)
                right = _series(args[1], frame.index)
                window = _window(args[2], name)
                return _rolling_pair(left, right, frame["symbol"], window, name)
            if len(args) != 2 or not isinstance(args[1], float):
                raise DslError(f"{name} requires a series and integer window")
            series, window = _series(args[0], frame.index), _window(args[1], name)
            by_symbol = series.groupby(frame["symbol"], sort=False, observed=True)
            if name == "delay":
                return by_symbol.shift(window)
            if name == "ret":
                return series / by_symbol.shift(window) - 1.0
            if name == "delta":
                return series - by_symbol.shift(window)
            rolling = by_symbol.rolling(window, min_periods=window)
            if name == "mean":
                return rolling.mean().reset_index(level=0, drop=True).sort_index()
            if name == "std":
                return rolling.std(ddof=0).reset_index(level=0, drop=True).sort_index()
            if name == "min":
                return rolling.min().reset_index(level=0, drop=True).sort_index()
            if name == "max":
                return rolling.max().reset_index(level=0, drop=True).sort_index()
            if name == "sum":
                return rolling.sum().reset_index(level=0, drop=True).sort_index()
            if name == "product":
                value = rolling.apply(np.prod, raw=True)
                return value.reset_index(level=0, drop=True).sort_index()
            if name == "ts_rank":
                value = rolling.rank(pct=True)
                return value.reset_index(level=0, drop=True).sort_index()
            if name in {"argmax", "argmin"}:
                reducer = np.argmax if name == "argmax" else np.argmin
                value = rolling.apply(lambda values: float(reducer(values) + 1), raw=True)
                return value.reset_index(level=0, drop=True).sort_index()
            if name == "decay_linear":
                weights = np.arange(1, window + 1, dtype=float)
                weights /= weights.sum()
                value = rolling.apply(lambda values: float(values @ weights), raw=True)
                return value.reset_index(level=0, drop=True).sort_index()
        raise DslError(f"Cannot evaluate DSL node: {type(node).__name__}")

    result = _series(evaluate(tree), frame.index).replace([np.inf, -np.inf], np.nan)
    return result


def _series(value: pd.Series | float, index: pd.Index) -> pd.Series:
    return value if isinstance(value, pd.Series) else pd.Series(value, index=index, dtype=float)


def _window(value: float, function: str) -> int:
    return _literal_window(value, function)


def _rolling_pair(
    left: pd.Series,
    right: pd.Series,
    symbols: pd.Series,
    window: int,
    operation: str,
) -> pd.Series:
    """Pairwise rolling statistic with exact original-index preservation."""
    output = pd.Series(np.nan, index=left.index, dtype=float)
    for _, indices in symbols.groupby(symbols, sort=False, observed=True).groups.items():
        left_group = left.loc[indices]
        right_group = right.loc[indices]
        rolling = left_group.rolling(window, min_periods=window)
        value = (
            rolling.corr(right_group) if operation == "correlation" else rolling.cov(right_group)
        )
        output.loc[indices] = value
    return output
