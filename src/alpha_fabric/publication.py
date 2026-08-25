"""Fail-closed static guard for the files intended for a public repository."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    rule: str


SKIP_DIRECTORIES = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "artifacts",
    "build",
    "dist",
    "__pycache__",
}
SKIP_FILES = {
    Path(".coverage"),
    Path("coverage.xml"),
    Path("tools/publication_guard.py"),
    Path("src/alpha_fabric/publication.py"),
}
TEXT_SUFFIXES = {
    "",
    ".css",
    ".dockerignore",
    ".example",
    ".gitignore",
    ".html",
    ".ini",
    ".json",
    ".lock",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".typed",
    ".xml",
    ".yaml",
    ".yml",
}
RULES = {
    "windows-private-path": re.compile(
        r"(?i)(?:[a-z]:\\(?:users|atlasquantlab)|[a-z]:\\[A-Za-z0-9_. -]+\\secrets)"
    ),
    "unix-private-path": re.compile(r"/(?:Users|home)/[A-Za-z0-9_.-]+/"),
    "email-address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "credential-assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password)\b\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{8,}"
    ),
    "private-campaign-id": re.compile(r"\b(?:cmp|sac|exp|run)_[0-9a-hjkmnp-tv-z]{20,}\b"),
}


def scan(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    resolved = root.resolve()
    for path in sorted(resolved.rglob("*")):
        if not path.is_file() or any(part in SKIP_DIRECTORIES for part in path.parts):
            continue
        relative = path.relative_to(resolved)
        if relative in SKIP_FILES:
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {"Dockerfile"}:
            findings.append(Finding(relative, 0, "unreviewed-binary-or-file-type"))
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            findings.append(Finding(relative, 0, "unreadable-text"))
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for rule, pattern in RULES.items():
                if pattern.search(line):
                    findings.append(Finding(relative, number, rule))
    return findings
