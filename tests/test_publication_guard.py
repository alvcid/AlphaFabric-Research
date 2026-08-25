from pathlib import Path

from alpha_fabric.publication import scan


def test_guard_detects_private_path_and_email(tmp_path: Path) -> None:
    sample = tmp_path / "unsafe.md"
    email = "owner" + "@" + "example.com"
    private_path = "C:" + "\\Users\\owner\\secret.txt"
    sample.write_text(f"{email}\n{private_path}", encoding="utf-8")
    rules = {finding.rule for finding in scan(tmp_path)}
    assert rules == {"email-address", "windows-private-path"}


def test_guard_accepts_safe_public_text(tmp_path: Path) -> None:
    (tmp_path / "safe.md").write_text("Synthetic data; no credentials required.", encoding="utf-8")
    assert scan(tmp_path) == []
