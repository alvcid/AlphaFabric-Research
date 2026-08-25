import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from alpha_fabric.sandbox.docker import DockerSandbox


def sandbox(monkeypatch: pytest.MonkeyPatch) -> DockerSandbox:
    monkeypatch.setattr("alpha_fabric.sandbox.docker.shutil.which", lambda _: "docker")
    return DockerSandbox()


def test_docker_command_is_networkless_read_only_and_bounded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace, data_root = tmp_path / "workspace", tmp_path / "data"
    code, output = workspace / "code", workspace / "output"
    spec, data = workspace / "spec.json", data_root / "fixture_preholdout.parquet"
    for directory in (code, output, data_root):
        directory.mkdir(parents=True, exist_ok=True)
    data.write_bytes(b"fixture")
    spec.write_text("{}", encoding="utf-8")
    command = sandbox(monkeypatch).command(
        data_file=data,
        data_root=data_root,
        code_dir=code,
        workspace_root=workspace,
        output_dir=output,
        specification=spec,
    )
    joined = " ".join(command)
    assert "--network none" in joined
    assert "--read-only" in command
    assert "--cap-drop ALL" in joined
    assert "readonly" in joined


def test_run_and_doctor_parse_success(monkeypatch: pytest.MonkeyPatch) -> None:
    instance = sandbox(monkeypatch)
    calls = iter(
        [
            SimpleNamespace(returncode=0, stdout='noise\n{"ok": true}\n', stderr=""),
            SimpleNamespace(returncode=0, stdout='"27.0.0"\n', stderr=""),
        ]
    )
    monkeypatch.setattr("alpha_fabric.sandbox.docker.subprocess.run", lambda *a, **k: next(calls))
    assert instance.run(["docker"]) == {"ok": True}
    assert instance.doctor()["docker_server"] == "27.0.0"


def test_run_and_doctor_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    instance = sandbox(monkeypatch)
    monkeypatch.setattr(
        "alpha_fabric.sandbox.docker.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=2, stdout="", stderr="failed"),
    )
    with pytest.raises(RuntimeError, match="exit code"):
        instance.run(["docker"])
    with pytest.raises(RuntimeError, match="unavailable"):
        instance.doctor()


def test_docker_missing_and_non_object_output_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("alpha_fabric.sandbox.docker.shutil.which", lambda _: None)
    with pytest.raises(RuntimeError, match="not installed"):
        DockerSandbox()
    instance = sandbox(monkeypatch)
    monkeypatch.setattr(
        "alpha_fabric.sandbox.docker.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout=json.dumps([1, 2]), stderr=""),
    )
    with pytest.raises(RuntimeError, match="JSON object"):
        instance.run(["docker"])
