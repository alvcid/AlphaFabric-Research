# Public evaluation protocol

The public evaluation is intentionally a known-answer integration test. It uses no external data
and makes no claim about market performance.

## Protocol

- Seed: `20260825`.
- Panel: 120 synthetic symbols and 240 business sessions, or 28,800 rows.
- Split: 160 discovery, 40 validation, and 40 holdout sessions with no overlap.
- Candidates: three fixed causal DSL expressions.
- Selection: maximum validation mean daily rank IC.
- Inference: moving-block bootstrap and Benjamini–Hochberg adjusted p-values.
- Diagnostics: temporal/liquidity/outlier slices and simplified long-short transaction costs.
- Persistence: canonical JSON object addressed by SHA-256 plus an idempotent ledger event.

The generator deliberately places a weak relationship between a three-session reversal feature and
the synthetic target. This lets tests detect broken direction, alignment, splitting, or evaluation.

## Reproducible result

The default run selected `short_horizon_reversal`. On the 40 synthetic holdout sessions:

| Metric | Value |
|---|---:|
| Mean daily rank IC | 0.0824812487 |
| 5th percentile moving-block bootstrap bound | 0.0508194145 |
| One-sided bootstrap p-value | 0.0033222591 |
| Mean observed one-way turnover | 0.5589743590 |
| Simplified net spread at 5 bps/side | 0.0008704333 |
| Simplified net spread at 25 bps/side | -0.0013654641 |

The complete canonical result is checked in at `examples/expected_output.json`. The negative
25-bps diagnostic is retained because the repository is designed to preserve adverse evidence.

## Run it

```bash
uv run alpha-fabric demo --output artifacts/demo
```

The result's content hash is
`fdab49548abe2758ea98879a8169c02a10914604a397240d7b171b2f62b3f299` for the current code,
configuration, and dependencies. A code or result change should alter this identity and trigger
review rather than silently replacing the prior object.

## What this does not establish

It does not establish profitability, external validity, production uptime, live execution quality,
or model-provider quality. The public mock does not evaluate an LLM; it verifies the contract an LLM
must satisfy before deterministic code accepts its proposal.
