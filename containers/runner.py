"""Container entrypoint for an isolated DSL feature computation."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from alpha_fabric.hashing import sha256_file
from alpha_fabric.sdk.dsl import evaluate_expression


def main() -> None:
    specification = json.loads(Path("/inputs/spec.json").read_text(encoding="utf-8"))
    frame = pd.read_parquet("/inputs/data.parquet")
    frame["session"] = pd.to_datetime(frame["session"])
    frame = frame.sort_values(["symbol", "session"], kind="mergesort").reset_index(drop=True)
    value = evaluate_expression(specification["expression"], frame)
    output = frame[["session", "symbol"]].assign(value=value)
    output_path = Path("/outputs/feature.parquet")
    output.to_parquet(output_path, index=False)
    print(
        json.dumps(
            {"ok": True, "sha256": sha256_file(output_path), "rows": len(output)}, sort_keys=True
        )
    )


if __name__ == "__main__":
    main()
