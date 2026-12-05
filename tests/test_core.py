import tempfile
import unittest
from pathlib import Path
from recursiveai.catalog import classify
from recursiveai.evaluation import evaluate, policy, paired_interval
from recursiveai.registry import Registry
from recursiveai.dashboard import render

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.registry = Registry(Path(self.tmp.name) / "research.db")

    def test_unknown_variant(self):
        with self.assertRaises(ValueError):
            classify("hello", "../evil")

    def test_reproducible(self):
        self.assertEqual(evaluate("normalized"), evaluate("normalized"))

    def test_policy(self):
        self.assertFalse(policy(evaluate("baseline"))["pass"])
        self.assertTrue(policy(evaluate("normalized"))["pass"])

    def test_bootstrap(self):
        self.assertEqual(paired_interval([0, 0, 0]), [0, 0])

    def test_review_rollback(self):
        e = self.registry.run("normalized")
        self.assertIsNone(self.registry.snapshot()["active"])
        self.registry.review(e["id"], "approve", "operator", "reviewed")
        self.assertEqual(self.registry.snapshot()["active"], e["id"])
        self.assertTrue(self.registry.verify())
        self.registry.rollback("operator", "revoke selection")
        self.assertIsNone(self.registry.snapshot()["active"])
        self.assertTrue(self.registry.verify())

    def test_reject_and_duplicate(self):
        e = self.registry.run("baseline")
        with self.assertRaises(ValueError):
            self.registry.review(e["id"], "approve", "operator", "reviewed")
        self.registry.review(e["id"], "reject", "operator", "no gain")
        with self.assertRaises(ValueError):
            self.registry.review(e["id"], "reject", "operator", "again")
        self.assertTrue(self.registry.verify())

    def test_tamper(self):
        self.registry.run("normalized")
        with self.registry.connect(True) as con:
            con.execute("UPDATE audit SET hash='forged' WHERE seq=1")
        self.assertFalse(self.registry.verify())

    def test_evidence_tamper(self):
        self.registry.run("normalized")
        with self.registry.connect(True) as con:
            con.execute("UPDATE experiments SET evidence='{}'")
        self.assertFalse(self.registry.verify())

    def test_escape(self):
        e = self.registry.run("normalized")
        self.registry.review(e["id"], "approve", "<script>", "review")
        html = render(self.registry.snapshot())
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)

if __name__ == "__main__":
    unittest.main()
