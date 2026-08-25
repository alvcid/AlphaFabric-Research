from pathlib import Path

import pytest

from alpha_fabric.sandbox.policy import validate_mount


def test_mount_cannot_escape_allowlisted_root(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    with pytest.raises(ValueError, match="escapes"):
        validate_mount(tmp_path / "outside.txt", allowed)


def test_data_mount_requires_physical_preholdout_name(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    with pytest.raises(ValueError, match="pre-holdout"):
        validate_mount(allowed / "complete.parquet", allowed, require_preholdout=True)
