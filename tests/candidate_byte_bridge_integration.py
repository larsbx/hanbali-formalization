import copy
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bridge_candidate_byte_receipts import bridge, JOIN_DIGEST, RECEIPT_BLOB
from join_candidate_sources import canonical, git_blob, sha

class CandidateByteBridge(unittest.TestCase):
    def setUp(self):
        self.join = json.loads(Path(os.environ["JOIN_INDEX"]).read_bytes())
        raw = Path(os.environ["BYTE_RECEIPTS"]).read_bytes()
        self.bundle = json.loads(raw)
        self.assertEqual(sha(canonical(self.join)), JOIN_DIGEST)
        self.assertEqual(git_blob(raw), RECEIPT_BLOB)

    def test_exact_scope_and_withholding(self):
        result = bridge(self.join, self.bundle)
        self.assertEqual(result["counts"], dict(actions=34,links=44,receipts=35,pageOnly=3,actualSourceRefs=0))
        self.assertFalse(result["releaseAuthorized"])
        self.assertFalse(result["authorityGranted"])
        for act in result["actions"]:
            for locus in act["loci"]:
                self.assertIsNone(locus["sourceRef"])
                self.assertIsNone(locus["byteReceipt"]["numericSourceId"])

    def test_mutation_controls(self):
        cases = [
            ("receipt omission", lambda j,b: b["receipts"].pop()),
            ("duplicate receipt", lambda j,b: b["receipts"].append(copy.deepcopy(b["receipts"][0]))),
            ("link omission", lambda j,b: b["candidateLinks"].pop()),
            ("duplicate link", lambda j,b: b["candidateLinks"].append(copy.deepcopy(b["candidateLinks"][0]))),
            ("changed locator", lambda j,b: b["receipts"][0].update(locator="wrong")),
            ("changed edition", lambda j,b: b["receipts"][0].update(editionId="wrong")),
            ("out of bounds", lambda j,b: b["receipts"][0].update(passageEnd=9999999)),
            ("boolean offset", lambda j,b: b["receipts"][0].update(passageStart=False)),
            ("normalized mismatch", lambda j,b: b["receipts"][0].update(replayedNormalizedSha256="0"*64)),
            ("raw digest mismatch", lambda j,b: b["candidateLinks"][0].update(rawPassageSha256="0"*64)),
            ("invented source id", lambda j,b: b["receipts"][0].update(numericSourceId=1)),
            ("invented source ref", lambda j,b: b["receipts"][0].update(sourceRef={})),
            ("authority escalation", lambda j,b: j["actions"][0].update(authorityGranted=True)),
            ("historical authentication", lambda j,b: b["witnessLock"].update(historicalAuthenticationPerformed=True)),
            ("release escalation", lambda j,b: b.update(releaseAuthorized=True)),
            ("methodology escalation", lambda j,b: j["methodologicalLoci"][0].update(sourceRefEligible=True)),
            ("wrong version", lambda j,b: b["candidateLinks"][0]["kindKey"].update(version=2)),
            ("stale index", lambda j,b: b.update(sourceIndexSha256="0"*64)),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                j,b = copy.deepcopy(self.join),copy.deepcopy(self.bundle)
                mutate(j,b)
                with self.assertRaises(ValueError):
                    bridge(j,b)
