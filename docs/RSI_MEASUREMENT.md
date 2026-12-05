# Recursive-improvement measurement study (v0.3)

![Measurement architecture](visuals/12-rsi-measurement.svg)

## Scope

This offline educational study distinguishes first-order task gains from a
change in gains over two matched-budget generations. It replays six
hand-authored synthetic traces per scenario. None is produced by an AI
system or an adaptive optimizer. It is not an autonomous RSI implementation.

## Architecture

The module rsi_study.py contains immutable observation records, four fixed
scenario fixtures, a deterministic reporting function and a CLI. It does
not import the provider, graph, registry or experimental sweep. It cannot
execute candidate code, modify models, create successor systems, schedule
runs, select a research policy or deploy changes. The report is printed to
stdout; no automatic state mutation is performed.

## Measurement and interpretation

Each toy task has two consecutive observations. A gain is the difference
between the after and before scores. For matched illustrative budgets, the
report calculates the mean of the paired second gain minus first gain.
A deterministic bootstrap interval resamples task-level differences.
The public authored fixture is not a statistically valid research sample.

| Scenario | Meaning |
| --- | --- |
| flat | Equal positive gains in both generations |
| rising | Second gains exceed first gains |
| falling | Second gains are lower than first gains |
| unequal-budget | The budgets differ; the gain comparison and interval are withheld |

Even rising synthetic gains are not proof of improved research capability,
causation, or genuine recursive intelligence.

## Integrity and reproducibility

The JSON envelope contains a schema version, source and fixture fingerprints,
scenario, per-task observations, aggregate metrics, explicit limitations and
a SHA-256 digest. Verification independently reconstructs the fixed report
from the current source and compares the complete envelope, not just the
supplied digest. It rejects unexpected values and oversized input. A source
change invalidates older reports unless reproduced with the original source.
There is no digital signature, external timestamp or independently held
benchmark. Reports are separate from the audited experiment registry.

## Run

    python -m recursiveai.rsi_study replay --scenario flat
    python -m recursiveai.rsi_study replay --scenario rising > study.json
    python -m recursiveai.rsi_study verify study.json
    python -m unittest discover -s tests -v

The study requires no key, network, external package or model. The fixtures
are explicitly synthetic; no generated metrics are advertised as real AI
performance. Tests cover constant/rising/falling gains, unequal budgets,
determinism, integrity and invalid inputs.
