import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from acquire_seed_inputs import acquire, verify_blobs


class AcquisitionControls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.data = b"synthetic source input\n"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.repo / "source").write_bytes(self.data)
        self.git("add", "source")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "synthetic input")
        self.revision = self.git("rev-parse", "HEAD")
        self.blob = self.git("rev-parse", "HEAD:source")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def test_real_git_object_digest(self):
        result = verify_blobs(self.repo, self.revision, {"source": self.blob})
        self.assertEqual(result["source"]["sha256"], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(result["source"]["sizeBytes"], len(self.data))

    def test_forged_pin_rejected(self):
        with self.assertRaises(ValueError):
            verify_blobs(self.repo, self.revision, {"source": "0"*40})

    def test_changed_revision_rejected(self):
        with self.assertRaises(ValueError):
            verify_blobs(self.repo, "0"*40, {"source": self.blob})

    def test_full_synthetic_acquisition_unblocks_extraction(self):
        registry = json.loads((ROOT / "research-tracks.json").read_text())
        lock = json.loads((ROOT / "upstream-lock.json").read_text())
        paths = sorted({entry["path"] for track in registry["tracks"] for entry in track["inputs"]})
        for path in paths:
            file = self.repo / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("synthetic fixture only: " + path)
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "synthetic canonical package")
        revision = self.git("rev-parse", "HEAD")
        registry["upstream"]["revision"] = revision
        lock["canonicalIDA"]["revision"] = revision
        blobs = {path: self.git("rev-parse", f"{revision}:{path}") for path in paths}
        for track in registry["tracks"]:
            for entry in track["inputs"]:
                entry["blob"] = blobs[entry["path"]]
        with tempfile.TemporaryDirectory() as tmp:
            packet = acquire(registry, lock, self.repo, "b"*40, Path(tmp))
            self.assertEqual(len(packet["reportedCandidateJobs"]), 11)
            self.assertEqual(len(packet["readyJobs"]), 11)
            self.assertTrue(all(x.endswith(":extract") for x in packet["readyJobs"]))
            self.assertEqual(len(packet["limitations"]), 22)
            self.assertFalse(packet["releaseAuthorized"])


if __name__ == "__main__":
    unittest.main()
