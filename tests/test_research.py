import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from recursiveai.catalog import FIXTURE
from recursiveai.provider import Completion, OpenAIText, ProviderError
from recursiveai.registry import Registry
from recursiveai.research import sweep, graph_answer, model_harness_matrix
from recursiveai.research_graph import EvidenceGraph

class Fake:
    model = "test-model"
    def __init__(self, text):
        self.text, self.calls = text, 0
    def complete(self, instructions, content, *, max_output_tokens):
        self.calls += 1
        return Completion(self.text, self.model, "response-test", 50, 20)

class ResearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r = Registry(Path(tmp.name) / "evidence.db")

    def test_sweep_records_and_does_not_approve(self):
        result = sweep(self.r)
        self.assertEqual(len(result["runs"]), 3)
        self.assertIsNotNone(result["review_candidate"])
        self.assertIsNone(self.r.snapshot()["active"])
        self.assertTrue(self.r.verify())

    def test_sweep_rejects_duplicate(self):
        with self.assertRaises(ValueError):
            sweep(self.r, ["normalized", "normalized"])
        self.assertEqual(self.r.snapshot()["experiments"], [])

    def test_graph_has_real_edges_and_bounds(self):
        self.r.run("normalized")
        g = EvidenceGraph.from_registry(self.r)
        evidence = g.retrieve("normalized", limit=12)
        self.assertTrue(evidence["edges"])
        self.assertLessEqual(len(evidence["nodes"]), 12)
        self.assertEqual(g.retrieve("zzzznoresult")["nodes"], [])
        with self.assertRaises(ValueError):
            g.retrieve("normalized", hops=3)

    def test_graph_excludes_freeform_review(self):
        e = self.r.run("normalized")
        self.r.review(e["id"], "approve", "private-name", "private-reason")
        out = graph_answer(self.r, "normalized")
        self.assertNotIn("private-name", json.dumps(out))
        self.assertNotIn("private-reason", json.dumps(out))

    def test_graph_rejects_tampered_registry(self):
        self.r.run("normalized")
        with self.r.connect(True) as con:
            con.execute("UPDATE audit SET hash='wrong'")
        with self.assertRaises(ValueError):
            graph_answer(self.r, "normalized")

    def test_graph_summary_citation_validation(self):
        self.r.run("normalized")
        node = graph_answer(self.r, "normalized")["evidence"]["nodes"][0]["id"]
        valid = Fake(json.dumps({"answer": "Synthetic evidence.", "citations": [node]}))
        self.assertEqual(graph_answer(self.r, "normalized", valid)["answer"]["citations"], [node])
        invalid = Fake('{"answer":"test","citations":["invented"]}')
        with self.assertRaises(ValueError):
            graph_answer(self.r, "normalized", invalid)

    def test_matrix_fixed_two_calls_and_no_approval(self):
        f = Fake(json.dumps([label for _, label in FIXTURE]))
        result = model_harness_matrix([f])
        self.assertEqual(f.calls, 2)
        self.assertEqual(result["rows"][0]["accuracy"], 1.0)
        self.assertFalse(result["automatic_approval"])

    def test_matrix_invalid_output_is_not_scored(self):
        f = Fake('["invented"]')
        result = model_harness_matrix([f], ["direct"])
        self.assertIsNone(result["rows"][0]["accuracy"])
        self.assertFalse(result["rows"][0]["valid_format"])

    def test_provider_requires_explicit_network_and_key(self):
        with self.assertRaises(ValueError):
            OpenAIText("test")
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                OpenAIText("test", allow_network=True)

    def test_provider_parses_response_without_network(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "fake"}):
            client = OpenAIText("test", allow_network=True)
        result = {"id": "r", "model": "test", "status": "completed",
                  "output": [{"type": "message", "content": [{"type": "output_text", "text": "hello"}]}],
                  "usage": {"input_tokens": 3, "output_tokens": 1}}
        with patch.object(client._opener, "open") as request:
            request.return_value.__enter__.return_value.read.return_value = json.dumps(result).encode()
            completion = client.complete("test", "content")
            self.assertEqual(completion.text, "hello")
            payload = json.loads(request.call_args.args[0].data)
            self.assertFalse(payload["store"])
            self.assertNotIn("tools", payload)
            self.assertEqual(request.call_args.args[0].full_url, "https://api.openai.com/v1/responses")

if __name__ == "__main__":
    unittest.main()
