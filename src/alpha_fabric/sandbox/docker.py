"""Build and run hardened Docker commands."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import cast

from alpha_fabric.sandbox.policy import SandboxPolicy, validate_mount


class DockerSandbox:
    def __init__(self, policy: SandboxPolicy | None = None) -> None:
        self.policy = policy or SandboxPolicy()
        executable = shutil.which("docker")
        if not executable:
            raise RuntimeError("Docker CLI is not installed")
        self.executable = executable

    def command(
        self,
        *,
        data_file: Path,
        data_root: Path,
        code_dir: Path,
        workspace_root: Path,
        output_dir: Path,
        specification: Path,
    ) -> list[str]:
        data = validate_mount(data_file, data_root, require_preholdout=True)
        code = validate_mount(code_dir, workspace_root)
        output = validate_mount(output_dir, workspace_root)
        spec = validate_mount(specification, workspace_root)
        output.mkdir(parents=True, exist_ok=True)
        return [
            self.executable,
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--pids-limit",
            str(self.policy.pids_limit),
            "--cpus",
            str(self.policy.cpus),
            "--memory",
            self.policy.memory,
            "--mount",
            f"type=bind,src={data},dst=/inputs/data.parquet,readonly",
            "--mount",
            f"type=bind,src={code},dst=/inputs/code,readonly",
            "--mount",
            f"type=bind,src={spec},dst=/inputs/spec.json,readonly",
            "--mount",
            f"type=bind,src={output},dst=/outputs",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=256m",
            self.policy.image,
        ]

    def run(self, command: list[str]) -> dict[str, object]:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=self.policy.timeout_seconds,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"Sandbox failed with exit code {completed.returncode}: {completed.stderr[-1000:]}"
            )
        final = completed.stdout.strip().splitlines()[-1]
        payload = json.loads(final)
        if not isinstance(payload, dict):
            raise RuntimeError("Sandbox did not return a JSON object")
        return cast(dict[str, object], payload)

    def doctor(self) -> dict[str, str]:
        completed = subprocess.run(
            [self.executable, "info", "--format", "{{json .ServerVersion}}"],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if completed.returncode != 0:
            raise RuntimeError("Docker daemon is unavailable")
        return {
            "docker_server": completed.stdout.strip().strip('"'),
            "network": "none",
            "capabilities": "drop-all",
        }
