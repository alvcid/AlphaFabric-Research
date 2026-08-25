# AlphaFabric

[![CI](https://github.com/alvcid/AlphaFabric-Research/actions/workflows/ci.yml/badge.svg)](https://github.com/alvcid/AlphaFabric-Research/actions/workflows/ci.yml)

**A sanitized, executable portfolio edition of a real quantitative research factory.** It shows
how probabilistic candidate generation can be kept outside a deterministic, auditable evaluation
boundary. The repository runs fully offline on seeded synthetic data and preserves the real core
mechanisms: a constrained causal DSL, typed schemas, content-addressed artifacts, an idempotent
ledger, statistical evaluation, and a hardened Docker command builder.

> Public portfolio edition under the MIT License. No market data, credentials, private prompts,
> trading strategy, or private repository history is included.

## Why this exists

Adaptive research can generate many plausible signals while producing little trustworthy evidence.
AlphaFabric constrains that process: generative components can propose hypotheses, but fixed code
controls data access, causality, metrics, selection, persistence, and the final evidence trail.

## What this demonstrates

- A strict Pydantic boundary rejects malformed model output and arbitrary code.
- An AST-validated DSL allows only predeclared causal transforms and bounded windows.
- Validation selects among fixed candidates; a separate holdout is evaluated only afterwards.
- Metrics include daily rank IC, moving-block bootstrap, Benjamini–Hochberg correction,
  perturbation diagnostics, and simplified cost diagnostics.
- Immutable SHA-256 objects, atomic replacement, an append-only `fsync` ledger, idempotency keys,
  and replay helpers make evaluation auditable and restartable.
- Docker execution is designed to be non-root, networkless, read-only, capability-free, and
  constrained to allowlisted mounts.

## Architecture

```mermaid
flowchart LR
    A[Probabilistic proposer\nprivate adapter omitted] --> B[Strict JSON schema]
    B --> C[Allowlisted causal DSL]
    C --> D[Deterministic evaluator]
    S[Seeded synthetic panel] --> D
    D --> V[Validation metrics\nbootstrap + multiplicity]
    V -->|freeze selection| H[Separated holdout]
    H --> R[Robustness + cost diagnostics]
    R --> O[Content-addressed objects]
    R --> L[Append-only idempotent ledger]
    C -. optional untrusted execution .-> X[Hardened Docker sandbox]
```

The public demo replaces the private model adapter with a fixed typed proposal and replaces all
private data with a deliberately synthetic known-answer panel. See
[architecture](docs/architecture.md) and [original-system context](docs/original-system-context.md).

## Quick start

Prerequisites: Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/alvcid/AlphaFabric-Research.git
cd AlphaFabric-Research
uv sync --extra dev
uv run alpha-fabric demo
```

The command generates 28,800 synthetic panel rows, evaluates three predeclared candidates,
selects on 40 validation sessions, evaluates 40 separate holdout sessions, and writes an immutable
JSON object plus one ledger event under `artifacts/demo/`. Re-running with the same configuration
produces the same scientific result and does not append the same ledger operation twice.

The checked-in [expected output](examples/expected_output.json) is produced by the default seed. In
that synthetic run, the deliberately embedded reversal relationship is selected and reaches a
holdout mean daily rank IC of `0.08248` over 40 sessions. This is a reproducible pipeline assertion,
not a market benchmark or alpha claim.

Programmatic use:

```python
from pathlib import Path
from alpha_fabric.demo import load_config, run_demo

run = run_demo(load_config(Path("configs/demo.yaml")), Path("artifacts/example"))
print(run.report["selected_candidate"], run.artifact_sha256)
```

## Verification

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov=alpha_fabric
uv run python tools/publication_guard.py
uv build
```

CI runs the quality gates on Windows and Linux plus a Linux container-hardening probe. The current
public workflow has passed all three jobs on GitHub.

Current local public-edition verification: **43 tests passed, 86.49% total coverage, Ruff passed,
mypy strict passed, publication guard passed, wheel/source distribution built, and the live Docker
probe confirmed UID 10001 with network blocked and the root filesystem read-only**.

## Engineering decisions

1. **Bound probabilistic generation with deterministic contracts.** Model output cannot define
   metrics, access data, or execute Python; it must satisfy a closed schema and safe DSL.
2. **Make causality and data authority physical.** The DSL has no negative delay, and the sandbox
   only accepts a pre-holdout file whose resolved path stays under an allowlisted root.
3. **Preserve negative results.** Selection, metrics, invalidations, and artifacts are append-only
   evidence rather than a polished success narrative.
4. **Prefer content identity over filenames.** Canonical JSON and SHA-256 make outputs comparable;
   atomic writes and idempotency keys support crash-safe replay.
5. **Treat the public demo as a known-answer test.** Its embedded relationship proves plumbing and
   statistical gates, not profitability or external validity.

## Verified private-system context

Before sanitization, a dated local audit verified 158 passing tests, 84.75% statement coverage over
7,644 statements, strict type checking across 100 source modules, and 2,565 research artifacts
totalling about 1.8 GB. One physical evaluator workload processed 3,682,832 rows. Research runs
evaluated 317 multi-asset formulas and 90 intraday formulas; none was promoted as supported alpha.

Those figures describe the private system at the audit date. They are not reproduced by this small
public edition and do not imply users, uptime, revenue, cloud scale, or trading profitability. The
public repository's own test count and coverage are generated by its CI and should not be conflated
with the private audit.

## Repository map

```text
src/alpha_fabric/agents/      strict proposal boundary and public mock
src/alpha_fabric/sdk/         causal expression DSL and validation
src/alpha_fabric/evaluation/  statistics, multiplicity, and robustness
src/alpha_fabric/core/        immutable artifacts, ledger, and recovery
src/alpha_fabric/sandbox/     fail-closed mount policy and Docker command
containers/                   non-root sandbox image and security probe
configs/ + examples/          reproducible synthetic demonstration
tests/                        unit, contract, security, and integration tests
tools/                        fail-closed publication guard
docs/                         architecture, evidence, and limitations
```

## Limitations

- This is an offline research system, not a cloud service or multi-user product.
- No SLOs, uptime, production traffic, autoscaling, distributed recovery, or business impact are
  claimed.
- The synthetic target contains an intentionally embedded relationship.
- Cost diagnostics are not an exchange execution simulator.
- The private model provider, prompts, sources, datasets, experiments, and strategy IP are omitted.
- No validated alpha or executable P&L is claimed.

For traceability and scope, see the [evidence map](docs/evidence.md) and the explicit account of
[what changed from the original system](docs/original-system-context.md).
