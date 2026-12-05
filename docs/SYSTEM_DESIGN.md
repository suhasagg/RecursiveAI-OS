# System design and architecture

## Scope and non-goals

Single-operator offline evidence management for predefined classification experiments. The repository is intentionally not an autonomous optimizer or agent training system. No executable code, arbitrary tools or model credentials are accepted.

## Logical architecture

![Architecture](architecture.svg)

The CLI is the sole write interface. Catalog and evaluator are deterministic modules; they cannot change their own configuration. The registry owns SQL transactions, audit history and selection state. The dashboard reads a snapshot, escapes all operator-controlled strings, and binds only to loopback. HTTP is not a production ingress.

## Data and API contracts

| Interface | Inputs | Output | Error |
|---|---|---|---|
| run | variant enum | experiment UUID, evidence | invalid variant |
| review | experiment ID, decision, operator label, reason | snapshot | duplicate, gate or evidence failure |
| rollback | operator label, reason | snapshot | no active selection |
| verify | database | boolean | nonzero exit on mismatch |
| GET /api/experiments | none | active selection, up to 500 recent experiments | local HTTP errors |
| GET /healthz | none | process liveness | unavailable |

All writes use BEGIN IMMEDIATE. Evidence, decision, active pointer and audit changes commit together or roll back together. Read snapshots use one transaction. UUIDs are unique; decisions are one per experiment. A later approved experiment replaces the active pointer, and rollback clears it rather than restoring a previous selection.

## Failure modes

| Failure | Behavior |
|---|---|
| Unknown variant | rejected before evaluation |
| Concurrent reviews | serialized; duplicate rejected |
| Crash during write | SQLite transaction rollback |
| Source drift | approval rejected pending fresh experiment |
| Candidate quality failure | approval denied, evidence preserved |
| Audit modification | verification returns false |
| Entire DB rewritten | not prevented; external checkpoints required |
| Process crash | restart CLI or dashboard; data stays on disk |
| Disk full or locked | SQLite error, transaction not partially committed |

## Security model

Trust the local OS user, Python runtime, filesystem, and source checkout. The reviewer field is not a signed identity. File access is the authorization boundary; do not grant candidates access to registry data or a terminal. The CLI sets a restrictive umask for newly created files. Existing file permissions are not changed. No untrusted network input, dynamic import, subprocess, eval or executable candidate payload is supported. Keep local backups and do not expose the HTTP port publicly.

## Deployment and recovery

Use Python locally or build the Docker image for CLI use. Mount a writable directory owned by UID 10001 at /data. The dashboard is loopback-only, so run it directly on the workstation. For example:

    docker build -t recursiveai-os .
    docker volume create recursiveai-data
    docker run --rm -v recursiveai-data:/data recursiveai-os run --variant normalized

If volume permissions differ, provision them with the host administrator. Back up SQLite with its backup API; do not copy only the main DB during concurrent WAL writes. Verify restored evidence with the CLI. Review source hashes before reproducing older experiments.

## Scaling and production gaps

A full multi-user deployment would need authenticated operator identities, role separation, signed append-only checkpoints, a separate evaluation service and dataset custody, retention policies, monitoring, load tests, and a threat model. The local reference does not claim these guarantees. Neither distributed compute nor cloud infrastructure is needed for the current workload.
