"""Immutable content-addressed artifact store."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from alpha_fabric.hashing import canonical_json_bytes, sha256_bytes
from alpha_fabric.ids import new_id, utc_now
from alpha_fabric.models.artifacts import ArtifactManifest


class ArtifactCollisionError(RuntimeError):
    pass


class ArtifactStore:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _target(self, digest: str, suffix: str) -> Path:
        return self.root / "objects" / digest[:2] / f"{digest}{suffix}"

    def put_bytes(
        self,
        content: bytes,
        *,
        role: str,
        media_type: str,
        producer: str,
        suffix: str = ".bin",
        upstream_hashes: tuple[str, ...] = (),
    ) -> ArtifactManifest:
        digest = sha256_bytes(content)
        target = self._target(digest, suffix)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.read_bytes() != content:
                raise ArtifactCollisionError(f"Hash collision or mutation at {target}")
        else:
            temporary = target.with_suffix(target.suffix + f".{os.getpid()}.tmp")
            temporary.write_bytes(content)
            os.replace(temporary, target)
        manifest = ArtifactManifest(
            artifact_id=new_id("art"),
            role=role,
            media_type=media_type,
            sha256=digest,
            bytes=len(content),
            created_at=utc_now(),
            producer=producer,
            upstream_hashes=upstream_hashes,
        )
        manifest_path = target.with_suffix(target.suffix + ".manifest.json")
        if not manifest_path.exists():
            manifest_path.write_bytes(canonical_json_bytes(manifest))
        return manifest

    def put_json(
        self, value: Any, *, role: str, producer: str, upstream_hashes: tuple[str, ...] = ()
    ) -> ArtifactManifest:
        return self.put_bytes(
            canonical_json_bytes(value),
            role=role,
            media_type="application/json",
            producer=producer,
            suffix=".json",
            upstream_hashes=upstream_hashes,
        )

    def read_json(self, digest: str) -> Any:
        target = self._target(digest, ".json")
        return json.loads(target.read_text(encoding="utf-8"))
