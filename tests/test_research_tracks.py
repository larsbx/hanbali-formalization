import copy
import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_research_tracks import check_checkouts, validate


class ResearchTracks(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "research-tracks.json").read_text())
        self.lock = json.loads((ROOT / "upstream-lock.json").read_text())

    def row(self, name):
        return next(t for t in self.data["tracks"] if t["repository"] == name)

    def bad(self):
        with self.assertRaises(ValueError):
            validate(self.data, self.lock)

    def test_valid_snapshot(self):
        order, blobs = validate(self.data, self.lock)
        self.assertEqual(len(order), 11)
        self.assertEqual(len(blobs), 27)
        self.assertLess(order.index("hanbali-textual-corpus"), order.index("hanbali-formal-kernel"))

    def test_wrong_ida_pin(self):
        self.data["upstream"]["revision"] = "0" * 40
        self.bad()

    def test_duplicate_track(self):
        self.data["tracks"].append(copy.deepcopy(self.data["tracks"][0]))
        self.bad()

    def test_missing_track(self):
        self.data["tracks"].pop()
        self.bad()

    def test_cycle(self):
        self.row("hanbali-textual-corpus")["researchPrerequisites"] = ["hanbali-formal-kernel"]
        self.bad()

    def test_unknown_dependency(self):
        self.data["tracks"][0]["researchPrerequisites"].append("unregistered")
        self.bad()

    def test_misdirected_issue(self):
        self.data["tracks"][0]["issue"] = self.data["tracks"][1]["issue"]
        self.bad()

    def test_unreviewed_source_promoted(self):
        self.data["tracks"][0]["sourceCorrespondence"] = "verified"
        self.bad()

    def test_forged_ci_success(self):
        self.row("hanbali-formal-kernel")["verification"]["repairHosted"] = "success"
        self.bad()

    def test_unsafe_path(self):
        self.data["tracks"][0]["inputs"][0]["path"] = "formal/lean/../../wrong"
        self.bad()

    def test_conflicting_blob_pin(self):
        entry = next(x for x in self.row("hanbali-usul-al-fiqh-research")["inputs"]
                     if x["path"] == "formal/lean/Usul/Typing/IDAJudgment.lean")
        entry["blob"] = "0" * 40
        self.bad()

    def test_exact_git_object_gate(self):
        def commit(repo, path, content):
            repo.mkdir(exist_ok=True)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / path).write_text(content)
            subprocess.run(["git", "-C", str(repo), "add", path], check=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=Synthetic",
                            "-c", "user.email=synthetic@example.invalid",
                            "commit", "-qm", "fixture"], check=True)
            return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                           text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up, seed = root / "upstream", root / "seed"
            revision = commit(up, "source", "synthetic source")
            seed_revision = commit(seed, "module", "synthetic module")
            blob = subprocess.check_output(["git", "-C", str(up), "rev-parse",
                                            f"{revision}:source"], text=True).strip()
            data = {"upstream": {"repository": "upstream", "revision": revision},
                    "tracks": [{"repository": "seed", "seedRevision": seed_revision}]}
            check_checkouts(data, {"source": blob}, root)
            with self.assertRaises(ValueError):
                check_checkouts(data, {"source": "0" * 40}, root)
            data["tracks"][0]["seedRevision"] = "0" * 40
            with self.assertRaises(ValueError):
                check_checkouts(data, {"source": blob}, root)


if __name__ == "__main__":
    unittest.main()
