"""Offline checks. Includes a simulated 72-request run and a missing response."""
import json
from collections import Counter
import unittest
import forced
import pilot


class ControlledTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = forced.design()

    def test_pairs(self):
        cases = {c["case_id"]:c for c in self.cases}
        for c in pilot.select_cases(12):
            original = cases[c["case_id"]]
            for k in ("source","observations","target","truth"):
                self.assertEqual(original[k], c[k])
            opposite = cases["M"+c["case_id"][1:]]
            self.assertEqual(opposite["target"], c["target"])
            self.assertNotEqual(opposite["truth"], c["truth"])
        self.assertEqual(Counter(tuple(c["final_order"]) for c in self.cases),
                         Counter({p:4 for p in forced.permutations(forced.ARMS)}))

    def test_only_prior_guesses_removed(self):
        for c in self.cases:
            a,b,d = [forced.transcript(c,x) for x in forced.ARMS]
            self.assertEqual(a[::2], b)
            self.assertEqual(a[1::2], [pilot.assistant(1-c["truth"])]*3)
            self.assertEqual(d,b[-1:])
            for messages in (a,b,d):
                obj = json.loads(pilot.payload(messages))
                self.assertEqual(obj["input"], messages)
                self.assertNotIn("previous_response_id", obj)
                self.assertFalse(obj["store"])

    def test_summary(self):
        rows = [{"case_id":c["case_id"],"phase":a,"prediction":c["truth"] ^ (a=="keep")}
                for c in self.cases for a in forced.ARMS]
        s = forced.summarize(self.cases, rows)
        self.assertEqual((s["attempts"],s["missing"]),(72,0))
        self.assertEqual(len(s["all"]["keep_vs_remove"]["b_only_correct"]),24)
        rows[0]["prediction"] = None
        s = forced.summarize(self.cases, rows)
        self.assertEqual(s["all"]["keep_vs_remove"]["n"],23)
        self.assertEqual(s["missing"],1)


if __name__ == "__main__":
    unittest.main()
