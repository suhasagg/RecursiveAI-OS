"""Transactional local registry. Operator trust, not multi-tenant authorization."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .catalog import canonical, digest
from .evaluation import evaluate, policy, source_digest

SCHEMA = """
CREATE TABLE IF NOT EXISTS experiments(
 id TEXT PRIMARY KEY, created TEXT NOT NULL, evidence TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(
 experiment TEXT PRIMARY KEY REFERENCES experiments(id),
 decision TEXT NOT NULL CHECK(decision IN ('approve','reject')),
 reviewer TEXT NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS active(
 singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 experiment TEXT REFERENCES experiments(id));
INSERT OR IGNORE INTO active VALUES(1,NULL);
CREATE TABLE IF NOT EXISTS audit(
 seq INTEGER PRIMARY KEY, previous TEXT NOT NULL, payload TEXT NOT NULL,
 hash TEXT NOT NULL UNIQUE);
"""
GENESIS = "0" * 64

def now():
    return datetime.now(timezone.utc).isoformat()

class Registry:
    def __init__(self, path):
        self.path = str(path)
        if self.path == ":memory:":
            raise ValueError("use a persistent local database")
        self.init()

    @contextmanager
    def connect(self, write=False):
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("PRAGMA busy_timeout=10000")
            con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def init(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.path, timeout=10)
        try:
            con.executescript(SCHEMA)
            con.execute("PRAGMA journal_mode=WAL")
        finally:
            con.close()

    @staticmethod
    def _audit(con, payload):
        last = con.execute("SELECT seq, hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        seq, previous = (last["seq"] + 1, last["hash"]) if last else (1, GENESIS)
        value = canonical(payload)
        fingerprint = digest([seq, previous, payload])
        con.execute("INSERT INTO audit VALUES(?,?,?,?)", (seq, previous, value, fingerprint))

    def run(self, variant):
        metrics = evaluate(variant)
        evidence = {"metrics": metrics, "policy": policy(metrics)}
        eid, created = str(uuid.uuid4()), now()
        with self.connect(True) as con:
            con.execute("INSERT INTO experiments VALUES(?,?,?)", (eid, created, canonical(evidence)))
            self._audit(con, {"type": "experiment", "id": eid, "created": created,
                              "evidence": evidence})
        return {"id": eid, "created": created, **evidence}

    def review(self, eid, decision, reviewer, reason):
        if decision not in ("approve", "reject") or not reviewer.strip() or not reason.strip():
            raise ValueError("decision, reviewer and reason required")
        if len(reviewer) > 128 or len(reason) > 2000:
            raise ValueError("review fields too long")
        with self.connect(True) as con:
            row = con.execute("SELECT evidence FROM experiments WHERE id=?", (eid,)).fetchone()
            if not row:
                raise ValueError("unknown experiment")
            evidence = json.loads(row["evidence"])
            if decision == "approve":
                if evidence["metrics"]["source_sha256"] != source_digest():
                    raise ValueError("source changed; rerun experiment")
                if evaluate(evidence["metrics"]["variant"]) != evidence["metrics"]:
                    raise ValueError("stored evidence cannot be reproduced")
                if not policy(evidence["metrics"])["pass"]:
                    raise ValueError("policy gate failed")
            if con.execute("SELECT 1 FROM decisions WHERE experiment=?", (eid,)).fetchone():
                raise ValueError("already reviewed")
            created = now()
            con.execute("INSERT INTO decisions VALUES(?,?,?,?,?)",
                        (eid, decision, reviewer, reason, created))
            if decision == "approve":
                con.execute("UPDATE active SET experiment=? WHERE singleton=1", (eid,))
            self._audit(con, {"type": "review", "id": eid, "decision": decision,
                              "reviewer": reviewer, "reason": reason, "created": created})
        return self.snapshot()

    def rollback(self, reviewer, reason):
        if not reviewer.strip() or not reason.strip() or len(reviewer)>128 or len(reason)>2000:
            raise ValueError("valid reviewer and reason required")
        with self.connect(True) as con:
            previous = con.execute("SELECT experiment FROM active WHERE singleton=1").fetchone()[0]
            if previous is None:
                raise ValueError("nothing active")
            con.execute("UPDATE active SET experiment=NULL WHERE singleton=1")
            self._audit(con, {"type": "rollback", "id": previous, "reviewer": reviewer,
                              "reason": reason, "created": now()})
        return self.snapshot()

    def snapshot(self):
        with self.connect() as con:
            rows = con.execute("""SELECT e.*,d.decision,d.reviewer,d.reason
                       FROM experiments e LEFT JOIN decisions d ON d.experiment=e.id
                       ORDER BY e.created DESC, e.id DESC LIMIT 500""").fetchall()
            active = con.execute("SELECT experiment FROM active WHERE singleton=1").fetchone()[0]
            return {"active": active, "experiments": [
                {"id": r["id"], "created": r["created"], **json.loads(r["evidence"]),
                 "decision": r["decision"], "reviewer": r["reviewer"], "reason": r["reason"]}
                for r in rows]}

    def verify(self):
        previous, expected_seq, active = GENESIS, 1, None
        experiments, decisions = {}, {}
        with self.connect() as con:
            for row in con.execute("SELECT * FROM audit ORDER BY seq"):
                try:
                    event = json.loads(row["payload"])
                    if (row["seq"] != expected_seq or row["previous"] != previous
                        or row["hash"] != digest([expected_seq, previous, event])):
                        return False
                    eid = event["id"]
                    if event["type"] == "experiment":
                        if eid in experiments:
                            return False
                        experiments[eid] = (event["created"], canonical(event["evidence"]))
                    elif event["type"] == "review":
                        if eid not in experiments or eid in decisions:
                            return False
                        decisions[eid] = (event["decision"], event["reviewer"], event["reason"], event["created"])
                        if event["decision"] == "approve":
                            active = eid
                    elif event["type"] == "rollback":
                        if active != eid:
                            return False
                        active = None
                    else:
                        return False
                    previous, expected_seq = row["hash"], expected_seq + 1
                except (ValueError, KeyError, TypeError):
                    return False
            stored = {r["id"]: (r["created"], r["evidence"]) for r in con.execute("SELECT * FROM experiments")}
            reviewed = {r["experiment"]: (r["decision"],r["reviewer"],r["reason"],r["created"])
                        for r in con.execute("SELECT * FROM decisions")}
            return (stored == experiments and reviewed == decisions and
                    con.execute("SELECT experiment FROM active WHERE singleton=1").fetchone()[0] == active)
