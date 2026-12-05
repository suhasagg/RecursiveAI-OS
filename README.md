# RecursiveAI OS

**A governed experimental workbench for measuring AI-agent changes, with protected evaluation, versioned research evidence and human-controlled releases.**

![Architecture](docs/architecture.svg)

> Research software, not a demonstration of recursively increasing intelligence. The executable reference experiment is intentionally limited to synthetic support-ticket classification. No model training, arbitrary code execution, autonomous self-modification, automatic deployment, or frontier-model improvement is implemented.

## Why this project exists

Agent improvement and improvement of the improvement process are different hypotheses. A rising task score does not establish recursive self-improvement. This repository makes experimental evidence, cost accounting, reproducibility, and review first-class objects. The design draws on the December 3, 2026 preprint [Waiting for Gödel](https://arxiv.org/abs/2612.06167), [Recursive Harness Self-Improvement](https://arxiv.org/abs/2607.15524), and [Recursive self-improvement of AI research agents](https://arxiv.org/abs/2609.26457). It is an independent reference implementation, not a replication of those papers.

## Quick start

Requires Python 3.11 or newer; no external dependencies or API keys.

```bash
python -m unittest discover -s tests -v
python -m recursiveai --db research.db init
python -m recursiveai --db research.db run --variant normalized
python -m recursiveai --db research.db list
# Copy the experiment ID from the output and review the evidence.
python -m recursiveai --db research.db review EXPERIMENT_ID --decision approve --reviewer local-reviewer --reason "Reviewed synthetic results"
python -m recursiveai --db research.db verify
python -m recursiveai --db research.db dashboard --port 8765
```

Visit http://127.0.0.1:8765 for the read-only dashboard. Use a separate trusted terminal for approval. Do not expose the dashboard or database to untrusted users.

## Implemented capabilities

| Component | Implementation |
|---|---|
| Research catalog | Immutable, predefined task-specific classifier variants |
| Baseline | Fixed keyword classifier with deterministic tie-breaking |
| Experiment execution | Explicit operator invocation; paired baseline/candidate evaluation |
| Evaluation | Exact match, per-class accuracy, disagreement, dataset checksum, operation count |
| Statistical reporting | Paired bootstrap confidence interval, fixed random seed |
| Policy | Fixed quality and regression thresholds; no candidate edits to evaluation |
| Registry | SQLite transactional storage, append-only hash-linked audit records |
| Human review | Explicit approve/reject, evidence gate, reviewer and justification |
| Rollback | Explicitly revoke the active selection, preserving history |
| Research memory | Relational evidence graph: experiment → configuration, dataset, metrics, decision |
| Visualization | Local dashboard, JSON endpoint, architecture and lifecycle SVG graphics |
| Reproducibility | Offline deterministic task suite, unit tests, documented assumptions |

Not implemented: LLM provider adapters, GraphRAG/vector database, distributed execution, learned proposer, automatic architecture search, model-harness co-training, or production multi-tenant infrastructure. No external benchmark claims are made.

## System design

![Experiment flow](docs/lifecycle.svg)

The system consists of five trust zones: operator, static experiment catalog, evaluation engine, transactional evidence store, and read-only dashboard. The operator supplies a catalog identifier, not executable code. The evaluator loads a fixed synthetic dataset and evaluates both the baseline and selected variant. The registry writes the resulting evidence and the audit event in one transaction. The review path rechecks the immutable result against the same policy. Approved selections are recorded for analysis; they are not deployed to any external agent.

### Component contracts

- **Catalog / task adapter:** accepts only enumerated configuration names; returns one of billing, access, delivery, or other. Classifier source and fixtures live in version-controlled Python files.
- **Evaluator:** pairs baseline and candidate on identical examples; reports accuracy, counts, per-class accuracy, changed outcomes, deterministic bootstrap interval and a proxy for compute effort (token checks, not dollars).
- **Policy:** requires a minimum sample count, positive aggregate gain, no per-class regression and bounded operation-count increase. A pass is necessary, not sufficient, for approval.
- **Registry:** writes a unique experiment ID and immutable evidence snapshot; records timestamps and canonical JSON hashes. SQLite transactions serialize writers.
- **Review:** approved/rejected state is derived from decision records; a single active selection is recorded. Rollback clears that pointer without deleting experimental evidence.
- **Dashboard:** read-only local HTTP endpoint; escapes rendered fields; never accepts a mutation request.

![Data and trust boundaries](docs/trust.svg)

### Storage model

Experiments contain a UUID, timestamp, variant, dataset digest, source digest, metrics JSON and policy result. Decisions reference experiment IDs. The singleton active pointer records which experiment was explicitly accepted. Audit events contain a monotonically increasing sequence, prior digest, canonical payload and event digest. The audit chain provides local tamper evidence, not protection against an administrator rewriting the entire database; external signed checkpoints are a future hardening step.

### Experiment protocol

1. Inspect the catalog and task scope.
2. Execute one explicitly selected variant against the fixed baseline.
3. Review paired evidence and uncertainty, not only mean accuracy.
4. Record an operator decision. Approval requires the fixed policy to pass.
5. Inspect the selected record or revoke it through the CLI.
6. Keep all results, including failures; do not interpret repeated use of this public fixture as a held-out generalization test.

The synthetic suite is public and deliberately small. It is an integration fixture, not a statistically representative test distribution. The bootstrap interval illustrates a reporting technique; it does not cure data leakage or selection bias. A genuine RSI study would require independently controlled experiments, protected tasks, matched resources and review; this project does not attempt to create such a system.

## Repository layout

```text
recursiveai/
  __main__.py       CLI
  catalog.py        fixed task and variants
  evaluation.py     paired metrics and review policy
  registry.py       transactional evidence and audit chain
  dashboard.py      read-only local HTTP interface
tests/
  test_core.py      unit and integration checks
docs/
  architecture.svg  component boundaries
  lifecycle.svg     experiment state flow
  trust.svg         storage and trust boundaries
  SYSTEM_DESIGN.md  failure modes, interfaces, deployment
  RESEARCH.md       measurement protocol and limitations
Dockerfile          non-root local runtime
.github/workflows/ci.yml  automated tests
```

## Operations and security

Use a local filesystem with restrictive permissions; the CLI is an operator interface, not an identity provider. Do not confuse the reviewer label with authenticated identity. SQLite is appropriate for a single-workstation research environment. Multi-tenant use requires external identity, authorization, independent evaluation custody, signed logs, network isolation and a separate security review. Back up the database via SQLite's backup API or while writers are stopped, and run the audit verification on restored copies.

No secrets, private datasets, external tool access, subprocess execution or network model calls are required. Candidates cannot modify the evaluator, policy, registry or application code. No automatic loop or model deployment is provided.

See [system design](docs/SYSTEM_DESIGN.md) and [research methodology](docs/RESEARCH.md) for further details.

## Validation

Run the tests using the command above. CI is configured to run on Python 3.11 and 3.12. Results in this repository are generated by actual commands; no fabricated benchmark scores or vendor endorsements are included. This is a production-oriented research reference, not a certified production service.
