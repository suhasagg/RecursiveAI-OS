# Research methodology

## Hypothesis and measurement boundary

The workbench asks whether a fixed, operator-selected configuration changes performance on a small synthetic task. It does not evaluate an AI system's ability to improve itself. The distinction matters: see [Waiting for Gödel](https://arxiv.org/abs/2612.06167) (December 2026) and [Recursive Harness Self-Improvement](https://arxiv.org/abs/2607.15524) (July 2026).

## Fixture and baselines

The 20 examples cover billing, access, delivery and other, with five examples in each class. The baseline uses case-sensitive whitespace tokenization and a fixed dictionary. Normalized uses lowercase word tokenization; expanded adds predefined synonyms. The catalog is static and manually authored. No optimizer or learned component generates candidate configurations.

## Metrics

Exact match = correct / total. Gain = mean of per-example candidate-minus-baseline correctness. The paired bootstrap resamples these differences with replacement using 2,000 draws and seed 17, returning percentile endpoints. Small public fixtures and repeated selection invalidate strong inferential claims; the interval is an illustration only. Per-class accuracy reveals regressions hidden by aggregate metrics. Token membership checks are an operation proxy, not measured latency, cost or energy.

## Integrity

Dataset and source fingerprints identify the evaluated inputs. The review gate recomputes candidate evidence before approving. The audit log binds each event to its predecessor and verify reconstructs the materialized state. Hash chains do not establish authenticity without an independently secured checkpoint.

## Reporting template

Record source revision, dataset fingerprint, configuration, sample count, baseline and candidate metrics, paired uncertainty, operator decision and limitations. Publish negative results alongside positives. Do not fabricate results, generalize from this integration fixture, or present approval as deployment.

## References

- [Waiting for Gödel: Do Self-Improving Agents Improve at Improving?](https://arxiv.org/abs/2612.06167)
- [Recursive Harness Self-Improvement](https://arxiv.org/abs/2607.15524)
- [Recursive self-improvement of AI research agents](https://arxiv.org/abs/2609.26457)

Independent implementation; no affiliation or paper replication claim.
