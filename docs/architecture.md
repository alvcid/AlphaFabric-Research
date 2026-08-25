# Architecture and trust boundaries

AlphaFabric is structured around one rule: a probabilistic component may propose, but it may not
decide what counts as evidence.

## Control flow

1. A provider emits JSON. The public edition uses a fixed mock; private adapters are absent.
2. `ProposalBatch` rejects unknown fields, missing rationale, excessive candidate counts, and any
   expression that fails DSL compilation.
3. The DSL parses an expression into an AST and rejects attributes, indexing, comprehensions,
   imports, unknown names, and windows outside `[1, 504]`.
4. The evaluator computes each candidate with the same predeclared metrics. Selection uses only the
   validation partition.
5. The selected expression is evaluated on the separated synthetic holdout and subjected to
   robustness and cost diagnostics.
6. Canonical JSON is stored by content hash. A durable ledger records the operation under a stable
   idempotency key.

## Data flow and authority

```mermaid
flowchart TD
    U[Untrusted proposal JSON] -->|strict parse| P[Typed ProposalBatch]
    P -->|AST allowlist| E[CompiledExpression]
    D[Discovery data] --> Q[Candidate exploration]
    V[Validation data] --> M[Fixed metrics + selection]
    E --> Q
    E --> M
    M -->|one frozen candidate| H[Separated holdout evaluation]
    H --> A[Canonical JSON artifact]
    H --> G[Append-only ledger]
    A --> C[SHA-256 content identity]
    G --> R[Replay / recovery]
```

The public demo holds all partitions in memory for readability. The production design additionally
uses a physical pre-holdout file policy and a Docker mount allowlist. This repository retains those
real policy and sandbox components in `src/alpha_fabric/sandbox/`.

## Reliability mechanisms

| Mechanism | Failure addressed | Evidence |
|---|---|---|
| Closed Pydantic models | malformed or expanded model output | `agents/boundary.py` |
| AST allowlist | arbitrary code and future-looking expressions | `sdk/dsl.py` |
| Canonical JSON + SHA-256 | ambiguous or mutable result identity | `hashing.py`, `core/artifacts.py` |
| temporary file + atomic replace | partial artifact writes | `core/artifacts.py` |
| append-only JSONL + `fsync` | lost event history | `core/ledger.py` |
| stable idempotency key | duplicate replay effects | `ids.py`, `core/ledger.py` |
| state replay helpers | interrupted orchestration | `core/recovery.py` |
| resolved-path allowlist | mount escape | `sandbox/policy.py` |
| no network/root writes/capabilities | untrusted evaluator code | `sandbox/docker.py`, `containers/` |

## What is intentionally absent

Provider credentials, private prompts, source adapters, datasets, campaign configurations,
experiment formulas, private artifacts, and repository history are outside the public trust
boundary. The omission is a security and IP decision, not a claim that the public demo reproduces
the entire private application.
