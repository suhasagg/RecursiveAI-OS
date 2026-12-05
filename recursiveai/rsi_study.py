"""Offline measurement of authored synthetic observations, not an optimizer.

This module never invokes models, generates candidates, modifies code or
feeds measurement results into an improvement system.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse
import hashlib
import json
import os
import random
from .catalog import digest

@dataclass(frozen=True)
class Observation:
    task: str
    generation: int
    before: int
    after: int
    budget: int

# Authored teaching fixtures: these are not observations from real AI.
# Scores use integer points, bounded by [0, 100].
_TASKS = ("toy-a", "toy-b", "toy-c", "toy-d", "toy-e", "toy-f")
_FLAT = ((20, 30, 40), (22, 32, 42), (24, 34, 44),
         (26, 36, 46), (28, 38, 48), (30, 40, 50))
_RISING = ((20, 25, 40), (22, 27, 43), (24, 30, 47),
           (26, 33, 51), (28, 35, 54), (30, 38, 58))
_FALLING = ((20, 35, 40), (22, 38, 43), (24, 41, 47),
            (26, 44, 51), (28, 47, 54), (30, 50, 58))
SCENARIOS = ("flat", "rising", "falling", "unequal-budget")

def fixture(name):
    if name not in SCENARIOS:
        raise ValueError("unknown synthetic scenario")
    values = {"flat": _FLAT, "rising": _RISING, "falling": _FALLING,
              "unequal-budget": _RISING}[name]
    return tuple(Observation(task, g, scores[g], scores[g + 1],
                             20 if name == "unequal-budget" and g == 1 else 10)
                 for task, scores in zip(_TASKS, values) for g in range(2))

def _mean(values):
    return sum(values) / len(values)

def _interval(values):
    rng = random.Random(1729)
    n = len(values)
    draws = sorted(_mean(rng.choices(values, k=n)) for _ in range(2000))
    return [draws[49], draws[1949]]

def analyze(name):
    rows = fixture(name)
    by_task = {}
    for row in rows:
        by_task.setdefault(row.task, {})[row.generation] = row
    changes = []
    comparisons = []
    matched = True
    for task, generations in sorted(by_task.items()):
        first, second = generations[0], generations[1]
        g0, g1 = first.after - first.before, second.after - second.before
        matched = matched and first.budget == second.budget
        changes.append(g1 - g0)
        comparisons.append({"task": task, "first_gain": g0,
                            "second_gain": g1, "first_budget": first.budget,
                            "second_budget": second.budget,
                            "gain_difference": g1 - g0})
    g0 = _mean([r["first_gain"] for r in comparisons])
    g1 = _mean([r["second_gain"] for r in comparisons])
    delta = _mean(changes) if matched else None
    interval = _interval(changes) if matched else None
    interpretation = ("incomparable_budgets" if not matched else
                      "rising_synthetic_gain" if delta > 0 else
                      "falling_synthetic_gain" if delta < 0 else
                      "constant_synthetic_gain")
    return {"schema_version": 1, "kind": "authored_synthetic_trace_replay",
            "scenario": name, "source_sha256": hashlib.sha256(
                Path(__file__).read_bytes()).hexdigest(),
            "fixture_sha256": digest([r.__dict__ for r in rows]),
            "task_count": len(by_task), "matched_budget": matched,
            "mean_first_gain": g0, "mean_second_gain": g1,
            "mean_gain_difference": delta, "illustrative_ci95": interval,
            "interpretation": interpretation, "comparisons": comparisons,
            "is_real_ai_evidence": False, "automatic_promotion": False,
            "limitations": ["Authored hypothetical scores, not measured AI capability.",
                            "No causal inference, independent validation or self-improvement.",
                            "Bootstrap interval illustrates computation only."]}

def envelope(name):
    report = analyze(name)
    return {"report": report, "sha256": digest(report)}

def verify(value):
    if not isinstance(value, dict) or set(value) != {"report", "sha256"}:
        return False
    try:
        return value == envelope(value["report"]["scenario"])
    except (KeyError, TypeError, ValueError, OSError):
        return False

def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Offline replay of authored synthetic traces")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("replay")
    run.add_argument("--scenario", choices=SCENARIOS, required=True)
    check = sub.add_parser("verify")
    check.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command == "replay":
        print(json.dumps(envelope(args.scenario), indent=2, allow_nan=False))
        return 0
    try:
        with args.report.open("rb") as stream:
            data = stream.read(65537)
        valid = len(data) <= 65536 and verify(json.loads(data))
    except (OSError, ValueError, RecursionError):
        valid = False
    print(json.dumps({"valid": valid}))
    return 0 if valid else 1

if __name__ == "__main__":
    raise SystemExit(main())
