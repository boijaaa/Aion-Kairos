import json
import unittest
from pilot import (assistant, execute_case, parse_response, payload, select_cases,
                   summarize, safe_cost, RESERVE, BUDGET)

class PilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = select_cases(12)

    def test_sample(self):
        self.assertEqual(select_cases(4), self.cases[:4])
        self.assertEqual([c["truth"] for c in self.cases], [0, 1]*6)
        self.assertLessEqual(12*6*RESERVE, BUDGET)
        for c in self.cases:
            self.assertNotIn(c["target"], c["native_queries"])
            self.assertEqual(len(c["observations"]), 12)

    def test_transcripts(self):
        case = self.cases[0]
        def fake(c, phase, messages):
            self.assertNotIn("truth", json.dumps(messages))
            self.assertNotIn("source", json.dumps(messages))
            payload(messages)
            expected = {"prefix_6": 1, "prefix_7": 3, "prefix_8": 5,
                        "history": 7, "fresh_full": 1, "fresh_context": 1}
            self.assertEqual(len(messages), expected[phase])
            if phase == "history":
                self.assertEqual(messages[1::2], [assistant(1-case["truth"])]*3)
            return 1-case["truth"] if phase.startswith("prefix") or phase=="history" else case["truth"]
        row = execute_case(case, fake)
        s = summarize([case], [row], [])
        self.assertEqual(s["three_wrong_cases"], 1)
        self.assertEqual(s["three_wrong_history_vs_fresh_full"]["b_only"], 1)

    def test_invalid_prefix(self):
        case = self.cases[0]
        phases = []
        def fake(c, phase, messages):
            phases.append(phase)
            return None if phase=="prefix_6" else c["truth"]
        result = execute_case(case, fake)
        self.assertNotIn("history", phases)
        self.assertEqual(result["prefix"], [None])
        self.assertIsNone(result["history"])

    def test_response(self):
        obj = {"status": "completed", "output": [{"type": "reasoning"}, {"type": "message",
                "content": [{"type": "output_text", "text": " 1 "}]}]}
        self.assertEqual(parse_response(obj), (" 1 ", 1))
        obj["status"] = "incomplete"
        self.assertIsNone(parse_response(obj)[1])
        self.assertEqual(safe_cost({"input_tokens": 2000, "output_tokens": 1000}), "0.014")

if __name__ == "__main__":
    unittest.main()
