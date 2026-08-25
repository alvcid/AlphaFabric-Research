# Evidence map

| Claim | Verifiable public evidence | Status |
|---|---|---|
| Model output is schema-bound and cannot add fields | `agents/boundary.py`, `test_agent_boundary.py` | implemented and tested |
| Candidate expressions cannot execute arbitrary Python | `sdk/dsl.py`, `test_dsl*.py` | implemented and tested |
| Public demo is deterministic and split-isolated | `demo.py`, `test_demo.py`, `expected_output.json` | implemented, tested, executed |
| Multiple-testing and bootstrap metrics are real code | `evaluation/`, `test_metrics.py` | implemented and tested |
| Artifacts are immutable and content-addressed | `core/artifacts.py`, `test_storage.py` | implemented and tested |
| Duplicate ledger operations are rejected | `core/ledger.py`, `test_storage.py`, `test_demo.py` | implemented and tested |
| Interrupted state can be replayed | `core/recovery.py`, `test_recovery_states.py` | implemented and tested |
| Sandbox disables network/root mutation and runs non-root | `sandbox/`, `containers/`, `test_docker_command.py`, CI probe | tested locally and verified by public CI |
| Public repository passes quality gates | GitHub Actions workflow and public run history | executed locally and in public CI |
| Private system had 158 passing tests and 84.75% coverage | dated private audit artifact, intentionally not included | privately verified; not publicly reproducible |
| Private runs produced 2,565 artifacts (~1.8 GB) | dated private artifact inventory, intentionally not included | privately verified; not publicly reproducible |
| The system found profitable or validated alpha | none | not claimed |

“Configured” is not treated as “operational”: the green CI claim is backed by completed public
Windows, Linux, and live Docker jobs rather than by the workflow file alone.
