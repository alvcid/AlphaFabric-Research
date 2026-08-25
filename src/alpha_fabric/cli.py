"""Command-line interface for the public portfolio repository."""

from __future__ import annotations

import argparse
from pathlib import Path

from alpha_fabric.demo import load_config, report_json, run_demo
from alpha_fabric.sdk.dsl import compile_expression


def main() -> None:
    parser = argparse.ArgumentParser(prog="alpha-fabric")
    subparsers = parser.add_subparsers(dest="command", required=True)
    demo = subparsers.add_parser("demo", help="run the offline synthetic evaluation")
    demo.add_argument("--config", type=Path, default=Path("configs/demo.yaml"))
    demo.add_argument("--output", type=Path, default=Path("artifacts/demo"))
    validate = subparsers.add_parser("validate-expression", help="validate a DSL expression")
    validate.add_argument("expression")
    args = parser.parse_args()

    if args.command == "validate-expression":
        compiled = compile_expression(args.expression)
        print(f"valid {compiled.digest}")
        return
    run = run_demo(load_config(args.config), args.output)
    print(report_json(run))


if __name__ == "__main__":
    main()
