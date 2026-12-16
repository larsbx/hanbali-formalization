"""Run with PYTHONPATH=scripts and Q127_ROOT pointing at canonical checkout."""
import json
import os
import unittest
from pathlib import Path

import extract_q127 as worker


class Q127(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = worker.inputs(Path(os.environ["Q127_ROOT"]))

    def test_independent_inventory(self):
        result = worker.extract(self.data)
        rows = result["rows"]
        self.assertFalse(result["releaseAuthorized"])
        self.assertEqual(len(rows), 9)
        self.assertEqual([i for i,r in enumerate(rows) if r["alternatives"]], [4,5,6,8])
        self.assertEqual([len(r["alternatives"]) for r in rows], [0,0,0,0,3,2,2,0,2])
        oracle = {(False,True): "mubashir", (True,False): "sabab", (True,True): "shared"}
        for i, row in enumerate(rows):
            self.assertEqual(row["disposition"], "withheld")
            self.assertTrue(row["locator"].endswith(f"#q127.f{i:03d}"))
            f = row["facts"]
            self.assertEqual(row["fixtureExpected"],
                             oracle[f["arising_from_sabab"], f["udwan_in_mubashara"]])
        self.assertEqual(worker.render(result).count("theorem q127_"), 9)

    def test_mutations_beyond_blob_pins(self):
        for mutation in ("missing", "duplicate", "foreign", "bool", "erased", "wrong witness",
                         "wrong page", "extra record", "parent mismatch"):
            with self.subTest(mutation=mutation):
                index = json.loads(self.data[worker.INDEX])
                suite = json.loads(self.data[worker.CASES])
                cases = suite["cases"]
                raw = self.data[worker.RECORDS]
                line = next(l for l in raw.splitlines() if b'.q127.f001"' in l)
                if mutation == "missing":
                    cases.pop()
                elif mutation == "duplicate":
                    cases[-1] = cases[0]
                elif mutation == "foreign":
                    cases[1]["encoder"] = "other"
                elif mutation == "bool":
                    cases[0]["facts"]["arising_from_sabab"] = 0
                elif mutation == "erased":
                    cases[4]["positions"] = []
                elif mutation == "wrong witness":
                    index["source"]["witness"] = "other"
                elif mutation == "wrong page":
                    raw = raw.replace(line, line.replace(b"p284", b"p285"))
                elif mutation == "extra record":
                    raw = raw.rstrip() + b"\n" + line
                else:
                    raw = raw.replace(line, json.dumps(dict(json.loads(line), qaida="other")).encode())
                with self.assertRaises(ValueError):
                    worker.join(index, suite, raw)
