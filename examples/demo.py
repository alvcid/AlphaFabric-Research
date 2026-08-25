"""Small programmatic example; run from the repository root."""

from pathlib import Path

from alpha_fabric.demo import load_config, report_json, run_demo

run = run_demo(load_config(Path("configs/demo.yaml")), Path("artifacts/example"))
print(report_json(run))
