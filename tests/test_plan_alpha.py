import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from plan_alpha import digest, evaluate, make_plan


class CandidateAutomation(unittest.TestCase):
    def setUp(self):
        registry = json.loads((ROOT / "research-tracks.json").read_text())
        lock = json.loads((ROOT / "upstream-lock.json").read_text())
        self.plan = make_plan(registry, lock)
        self.reports = {"planDigest": self.plan["planDigest"], "jobs": []}
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def add(self, job, result="candidate", limitations=None):
        prior = {r["jobId"]: digest(r) for r in self.reports["jobs"]}
        path = f"artifact-{len(prior)}.json"
        payload = json.dumps({"job": job["id"], "synthetic": True}).encode()
        (self.root / path).write_bytes(payload)
        report = {"jobId": job["id"], "result": result, "revision": "a"*40,
                  "artifact": path, "sha256": hashlib.sha256(payload).hexdigest(),
                  "dependencyReceipts": {d: prior.get(d, "0"*64) for d in job["requires"]},
                  "limitations": limitations or []}
        self.reports["jobs"].append(report)
        return report

    def run_plan(self):
        return evaluate(self.plan, self.reports, self.root)

    def test_initial_parallel_jobs(self):
        packet = self.run_plan()
        self.assertEqual(len(self.plan["jobs"]), 68)
        self.assertEqual(len(packet["readyJobs"]), 11)
        self.assertTrue(all(j.endswith(":acquire") for j in packet["readyJobs"]))
        self.assertTrue(all(not j["humanPrerequisites"] for j in self.plan["jobs"]))
        self.assertFalse(packet["releaseAuthorized"])

    def test_partial_source_unblocks_extraction(self):
        job = self.plan["jobs"][0]
        self.add(job, "partial", ["edition identity not authenticated"])
        packet = self.run_plan()
        self.assertIn(job["repository"] + ":extract", packet["readyJobs"])
        self.assertEqual(len(packet["limitations"]), 1)
        self.assertFalse(packet["releaseAuthorized"])

    def test_missing_predecessor_rejected(self):
        self.add(self.plan["jobs"][1])
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_failed_job_requeued(self):
        job = self.plan["jobs"][0]
        self.add(job, "failed", ["artifact producer failed"])
        packet = self.run_plan()
        self.assertIn(job["id"], packet["readyJobs"])
        self.assertIn(job["repository"] + ":extract", packet["waitingJobs"])

    def test_tampered_artifact_rejected(self):
        row = self.add(self.plan["jobs"][0])
        (self.root / row["artifact"]).write_text("changed")
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_report_from_other_plan_rejected(self):
        self.reports["planDigest"] = "0" * 64
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_stale_prerequisite_rejected(self):
        row = self.add(self.plan["jobs"][0])
        self.add(self.plan["jobs"][1])
        row["limitations"] = ["changed scope"]
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_duplicate_report_rejected(self):
        row = self.add(self.plan["jobs"][0])
        self.reports["jobs"].append(copy.deepcopy(row))
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_partial_without_limitation_rejected(self):
        self.add(self.plan["jobs"][0], "partial")
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_full_synthetic_handoff_never_releases(self):
        for job in self.plan["jobs"]:
            self.add(job)
        packet = self.run_plan()
        self.assertEqual(packet["state"], "candidate-assembled-awaiting-alpha-authentication")
        self.assertFalse(packet["releaseAuthorized"])
        self.assertFalse(packet["readyJobs"])
        self.assertEqual(len(packet["receipts"]), 68)
        self.assertEqual(packet["packetDigest"], digest({k:v for k,v in packet.items() if k != "packetDigest"}))

    def test_path_escape_rejected(self):
        row = self.add(self.plan["jobs"][0])
        row["artifact"] = "../outside"
        with self.assertRaises(ValueError):
            self.run_plan()


if __name__ == "__main__":
    unittest.main()
