"""Command-line entrypoint for the fail-closed publication guard."""

from __future__ import annotations

import sys
from pathlib import Path

from alpha_fabric.publication import scan


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    findings = scan(root)
    if findings:
        for finding in findings:
            print(f"{finding.path}:{finding.line}: {finding.rule}")
        print(f"Publication guard failed with {len(findings)} finding(s).")
        return 1
    print("Publication guard passed: no blocked patterns or unreviewed file types found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
