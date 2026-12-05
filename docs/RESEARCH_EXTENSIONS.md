# Research extensions — v0.2

This release adds operator-controlled research utilities; it does not implement
autonomous recursive intelligence or model weight training.

![Research extensions](visuals/11-research-extensions.svg)

## Architecture

The original CLI and registry remain unchanged. The new research_cli module
dispatches to three independent paths:

- sweep: run at most three explicit fixed classifier variants through the existing
  registry. Each record has paired metrics and a hash-linked audit event.
  The optional review_candidate is a descriptive ordering of already measured
  eligible experiments. No selection is approved or reused automatically.
- graph: rebuild an in-memory property graph from the latest 500 registry
  experiments after a local integrity check. Lexical seeds expand through
  typed relationships for at most two hops and 32 nodes. It returns node IDs,
  directed edges, seeds and a digest. The optional text-only provider generates
  an evidence summary with citations that must match retrieved node IDs.
- matrix: compare one or two explicitly configured models against one or two
  immutable classification instruction variants. Each cell receives the same
  20 public synthetic tickets, in one request; only labels are scored.
  No candidate selection, optimization, weight updates, feedback loop or
  promotion is performed.

## Graph data model

Experiment -> variant, dataset, source, per-class metric, policy check result.
Per-class metric -> shared class. Policy check result -> shared check.
Reverse adjacency supports local traversal. The graph stores no reviewer names
or free-form reviewer reasons. It is rebuilt on each query, not stored as a
separate database, and uses lexical retrieval rather than vector embeddings.
The digest identifies the returned context; it does not sign it. Registry
verification and snapshot are separate transactions, so trust the local OS user
and avoid concurrent maintenance while retrieving.

## Live API and security

Network access is opt-in per command via --allow-network. Set OPENAI_API_KEY in
your local environment; never commit it. Choose a model accessible to your
account. The adapter sends text to the official OpenAI Responses endpoint,
requests store=false, disables redirects and environment-configured proxies,
caps input size, output tokens and response bytes, and uses a bounded socket
timeout. It does not send tools, request shell access, retry automatically, or
interpret generated text as executable code. Provider usage may incur charges;
limits are request limits, not a guaranteed dollar cap. A local timeout does
not necessarily cancel remote processing. Provider data handling remains subject
to your account terms and policies.

Graph mode transmits the user question and selected experiment metadata only
when the live option is enabled. Do not enter confidential questions. Matrix
mode sends the public fixture and one fixed instruction per cell. A failed
request aborts the command; earlier requests may already have been billed.
Reports are emitted as JSON to stdout. Matrix and summaries are not stored in
the audited experiment registry or treated as approved results; redirect stdout
to a local file for retention if desired.

Citation checking validates only the existence of IDs, not that every model
claim is logically entailed by them. Review generated summaries manually.
Model outputs are nondeterministic and malformed label arrays are unscored.

## Commands

    python -m recursiveai.research_cli --db research.db sweep
    python -m recursiveai.research_cli --db research.db graph "normalized billing"
    python -m recursiveai.research_cli --db research.db graph "normalized billing" --model YOUR_MODEL --allow-network
    python -m recursiveai.research_cli matrix --models YOUR_MODEL_A YOUR_MODEL_B --allow-network

The last command has a maximum of four API requests and 400 output tokens per
request. A graph answer uses at most one API request and 800 output tokens.
Both require a configured API key. Model names are supplied by the operator.

## Validation

The test suite includes deterministic offline sweep, integrity, graph traversal,
redaction, citation rejection, matrix scoring and a mocked provider transport.
Actual API execution requires credentials and is not part of CI. No live API
benchmark or generalization claim is included.

## Scientific boundary

A finite catalog sweep does not improve the improvement algorithm itself.
A fixed factorial comparison is not model–harness co-evolution. The graph is a
small local graph-RAG reference, not an enterprise knowledge graph engine.
All claims are limited to the executable code and documented tests.
