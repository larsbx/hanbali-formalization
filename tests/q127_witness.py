"""Independent byte-slice checks for both Q127 runners, using locked external inputs."""
import copy
import json
import os
import re
import unittest
from pathlib import Path

import extract_q127 as extract
import witness_q127 as worker
from plan_alpha import digest

BOUNDS = [(1083303, 1084037), (1083910, 1084100), (1084114, 1084251),
          (1084266, 1085013), (1085559, 1086292), (1089609, 1090346),
          (1094769, 1094991), (1095006, 1095398), (1095413, 1095745), (1095760, 1096491)]


class Witness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["Q127_ROOT"])
        cls.raw = Path(os.environ["Q127_WITNESS"]).read_bytes()
        cls.data = extract.inputs(cls.root)
        cls.packet = extract.extract(cls.data)

    def test_literal_slices(self):
        result = worker.replay(self.root, self.raw, self.packet)
        records = {r["id"]: r for r in map(json.loads, self.data[extract.RECORDS].splitlines())}
        for i, (span, (a, b)) in enumerate(zip(result["ranges"], BOUNDS, strict=True)):
            key = extract.Q + (f".f{i-1:03d}" if i else "")
            self.assertEqual((span["id"], span["startByte"], span["endByteExclusive"]), (key, a, b))
            excerpt = records[key]["case_ar" if i else "excerpt_ar"]
            raw = self.raw[a:b]
            text = re.sub(r"(?m)^~~|^#|PageV\d+P\d+", "", raw.decode())
            self.assertEqual("".join(text.split()), "".join(excerpt.split()))
            self.assertEqual(span["rawSha256"], extract.sha(raw))
            self.assertEqual(span["excerptSha256"], extract.sha(excerpt.encode()))
        frozen = json.loads((extract.ROOT / "evidence/q127-witness.json").read_bytes())
        self.assertEqual(result, frozen)
        self.assertEqual(digest(result), "cfd3ea92c230e955dc22855fe7bf3b4ab0f2bacf1014012b832f73f8317261a5")

    def test_identity_refusals(self):
        for change in ("edition", "duplicate", "unregistered", "stale", "truncated", "outside", "inside"):
            with self.subTest(change=change):
                registry = json.loads((self.root / "corpus/registry.json").read_bytes())
                lock = json.loads((self.root / "corpus/lock.json").read_bytes())
                entries = next(w for w in registry["works"] if w["id"] == extract.WORK)["witnesses"]
                raw = self.raw
                if change == "edition":
                    entries[0]["edition"] += " other"
                elif change == "duplicate":
                    entries.append(entries[0])
                elif change == "unregistered":
                    entries.clear()
                elif change == "stale":
                    lock["witnesses"][extract.WITNESS]["sha256"] = "0" * 64
                elif change == "truncated":
                    raw = raw[:-1]
                else:
                    offset = 0 if change == "outside" else BOUNDS[5][0]
                    raw = raw[:offset] + bytes([raw[offset] ^ 1]) + raw[offset+1:]
                with self.assertRaises(ValueError):
                    worker.identity(registry, lock, self.packet["witnessMetadata"], raw)

    def test_swapped_binding(self):
        bad = copy.deepcopy(self.packet)
        bad["rows"][1], bad["rows"][2] = bad["rows"][2], bad["rows"][1]
        with self.assertRaisesRegex(ValueError, "Candidate record mismatch"):
            worker.replay(self.root, self.raw, bad)
