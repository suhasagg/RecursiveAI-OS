"""Bounded relational evidence graph and lexical multi-hop retrieval.

No arbitrary database queries, external documents, or execution of retrieved text.
"""
from collections import defaultdict, deque
import re
from .catalog import digest

def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

class EvidenceGraph:
    def __init__(self):
        self.nodes = {}
        self.edges = defaultdict(set)

    def add(self, kind, identity, data):
        nid = kind + ":" + identity
        self.nodes[nid] = {"id": nid, "kind": kind, "data": data}
        return nid

    def link(self, a, relation, b):
        self.edges[a].add((relation, b))
        self.edges[b].add(("inverse_" + relation, a))

    @classmethod
    def from_registry(cls, registry):
        if not registry.verify():
            raise ValueError("registry integrity check failed")
        graph = cls()
        # Snapshot is capped by the existing registry contract. Reviewer names
        # and free-form reasons are intentionally omitted from outbound context.
        for record in registry.snapshot()["experiments"]:
            m = record["metrics"]
            e = graph.add("experiment", record["id"], {
                "variant": m["variant"], "created": record["created"],
                "baseline_accuracy": m["baseline_accuracy"],
                "candidate_accuracy": m["candidate_accuracy"],
                "gain": m["gain"], "n": m["n"], "ci95": m["ci95"],
                "operations": m["operations"], "decision": record["decision"],
                "policy_pass": record["policy"]["pass"]})
            v = graph.add("variant", m["variant"], {"name": m["variant"]})
            d = graph.add("dataset", m["dataset_sha256"],
                          {"sha256": m["dataset_sha256"], "scope": "synthetic support tickets"})
            s = graph.add("source", m["source_sha256"], {"sha256": m["source_sha256"]})
            graph.link(e, "used_variant", v)
            graph.link(e, "used_dataset", d)
            graph.link(e, "used_source", s)
            for label, values in sorted(m["per_class"].items()):
                shared = graph.add("class", label, {"label": label})
                detail = graph.add("metric", record["id"] + ":" + label,
                                   {"label": label, **values})
                graph.link(e, "has_class_metric", detail)
                graph.link(detail, "measures", shared)
            for name, passed in sorted(record["policy"]["checks"].items()):
                check = graph.add("check", name, {"name": name})
                result = graph.add("check_result", record["id"] + ":" + name,
                                   {"name": name, "passed": passed})
                graph.link(e, "has_check_result", result)
                graph.link(result, "evaluates", check)
        return graph

    def retrieve(self, query, *, limit=24, hops=2):
        if not isinstance(query, str) or not query.strip() or len(query) > 400:
            raise ValueError("query must be 1 to 400 characters")
        if not 1 <= limit <= 32 or not 0 <= hops <= 2:
            raise ValueError("invalid retrieval budget")
        keywords = terms(query)
        ranked = []
        for nid, node in self.nodes.items():
            score = len(keywords & terms(str(node["data"]) + " " + nid))
            if score:
                ranked.append((-score, nid))
        seeds = [nid for _, nid in sorted(ranked)[:min(4, limit)]]
        if not seeds:
            return {"nodes": [], "edges": [], "seeds": [], "sha256": digest([])}
        q = deque((nid, 0) for nid in seeds)
        seen = set(seeds)
        selected = []
        while q and len(selected) < limit:
            nid, depth = q.popleft()
            selected.append(nid)
            if depth < hops:
                for _, neighbor in sorted(self.edges[nid]):
                    if neighbor not in seen and len(seen) < limit:
                        seen.add(neighbor)
                        q.append((neighbor, depth + 1))
        included = set(selected)
        edges = [{"from": a, "relation": rel, "to": b}
                 for a in selected for rel, b in sorted(self.edges[a])
                 if b in included and not rel.startswith("inverse_")]
        result = {"nodes": [self.nodes[n] for n in selected],
                  "edges": edges, "seeds": seeds}
        return {**result, "sha256": digest(result)}
