from pathlib import Path

from alpha_fabric.demo import DemoConfig, build_synthetic_panel, run_demo, split_sessions


def small_config() -> DemoConfig:
    return DemoConfig(
        seed=7,
        symbols=60,
        discovery_sessions=80,
        validation_sessions=20,
        holdout_sessions=20,
        bootstrap_samples=100,
    )


def test_splits_are_disjoint_and_exhaustive() -> None:
    config = small_config()
    frame = build_synthetic_panel(config)
    masks = split_sessions(frame, config)
    assert not (masks["discovery"] & masks["validation"]).any()
    assert not (masks["validation"] & masks["holdout"]).any()
    assert sum(mask.astype(int) for mask in masks.values()).eq(1).all()


def test_demo_is_deterministic_and_ledger_is_idempotent(tmp_path: Path) -> None:
    config = small_config()
    first = run_demo(config, tmp_path)
    second = run_demo(config, tmp_path)
    assert first.report == second.report
    assert first.artifact_sha256 == second.artifact_sha256
    assert first.ledger_appended is True
    assert second.ledger_appended is False
    assert first.report["data_classification"] == "synthetic_known_answer"
    assert first.report["selected_candidate"] == "short_horizon_reversal"
