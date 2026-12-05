"""Paired evaluation and fixed review gate."""
from collections import Counter
from pathlib import Path
import hashlib
import random
from .catalog import FIXTURE, LABELS, VARIANTS, classify, digest

def source_digest():
    h = hashlib.sha256()
    for name in ("catalog.py", "evaluation.py"):
        h.update(name.encode() + b"\0" + Path(__file__).with_name(name).read_bytes())
    return h.hexdigest()

def paired_interval(deltas, seed=17, draws=2000):
    if not deltas or draws < 100:
        raise ValueError("insufficient bootstrap data")
    rng = random.Random(seed)
    n = len(deltas)
    values = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(draws))
    return [values[int(.025 * (draws - 1))], values[int(.975 * (draws - 1))]]

def evaluate(variant):
    if variant not in VARIANTS:
        raise ValueError("unknown variant")
    totals = Counter()
    baseline = Counter()
    candidate = Counter()
    deltas = []
    operations = [0, 0]
    changed = 0
    for text, label in FIXTURE:
        before, bcost = classify(text, "baseline")
        after, ccost = classify(text, variant)
        totals[label] += 1
        b, c = int(before == label), int(after == label)
        baseline[label] += b
        candidate[label] += c
        deltas.append(c - b)
        operations[0] += bcost
        operations[1] += ccost
        changed += before != after
    n = len(deltas)
    return {
        "variant": variant, "dataset_sha256": digest(FIXTURE),
        "source_sha256": source_digest(), "n": n,
        "baseline_accuracy": sum(baseline.values()) / n,
        "candidate_accuracy": sum(candidate.values()) / n,
        "gain": sum(deltas) / n, "ci95": paired_interval(deltas),
        "changed_predictions": changed,
        "improved": deltas.count(1), "regressed": deltas.count(-1),
        "operations": operations,
        "per_class": {label: {"n": totals[label],
                       "baseline": baseline[label] / totals[label],
                       "candidate": candidate[label] / totals[label]}
                      for label in LABELS},
    }

def policy(metrics):
    checks = {
        "minimum_samples": metrics["n"] >= 20,
        "positive_gain": metrics["gain"] >= .05,
        "no_class_regression": all(x["candidate"] >= x["baseline"]
                                   for x in metrics["per_class"].values()),
        "bounded_operations": metrics["operations"][1] <= 2 * metrics["operations"][0],
    }
    return {"version": 1, "pass": all(checks.values()), "checks": checks}
