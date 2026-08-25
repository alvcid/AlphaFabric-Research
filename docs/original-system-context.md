# Original system context and sanitization

This repository is a selected, independently initialized portfolio copy of a larger local research
system. It is not a fork and carries no private Git history.

## Retained real components

- canonical hashing and typed identifiers;
- immutable artifact storage and append-only ledger;
- replay/recovery helpers and strict artifact/state models;
- causal expression DSL and validation primitives;
- rank-IC, block-bootstrap, multiplicity, robustness, and cost diagnostics;
- fail-closed mount validation and hardened Docker execution;
- the pinned non-root runner image and security probe.

These modules keep their real interfaces. Portfolio-specific code was added around them rather than
rewriting the core into pseudocode.

## Replaced or omitted

| Private concern | Public replacement |
|---|---|
| model provider adapter and prompts | fixed schema-valid proposal |
| market datasets | seeded synthetic panel with an embedded known-answer relationship |
| campaign specifications and formulas | three generic, predeclared expressions |
| experiment artifacts and ledgers | locally generated demo artifacts ignored by Git |
| machine paths and environment | relative paths and credential-free configuration |
| private repository history | independent local repository |

## Interpretation of results

The synthetic demo answers: “Do the boundaries, splits, metrics, persistence, and idempotency work
together deterministically?” It does not answer: “Does this signal work in a market?” The private
research record includes extensive negative results; no alpha is represented as validated here.

## Publication status

The owner reviewed the public scope, selected the MIT License, and approved the historical metrics
disclosed in the README. The public CI verifies Windows, Linux, and hardened-container execution.
No tool included in this repository publishes releases or authenticates to an external service.
