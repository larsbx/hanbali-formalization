"""Acquire exact canonical upstream Git objects for every initial job.

No historical-source attestation or scholarly acceptance is produced. The
source Git objects are verified and their digests recorded, without copying
third-party primary-text bytes into the artifact bundle.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from check_research_tracks import ROOT, git, require, validate
from plan_alpha import evaluate, make_plan


def verify_blobs(checkout, revision, source_blobs):
    require(git(checkout, "rev-parse", "HEAD") == revision, "Upstream checkout mismatch")
    evidence = {}
    for path, blob in sorted(source_blobs.items()):
        object_id = git(checkout, "rev-parse", f"{revision}:{path}")
        require(object_id == blob, f"Pinned blob mismatch: {path}")
        content = subprocess.check_output(["git", "-C", str(checkout), "cat-file", "blob", object_id])
        actual = subprocess.check_output(["git", "-C", str(checkout), "hash-object", "--stdin"],
                                         input=content).decode().strip()
        require(actual == blob, f"Git blob content mismatch: {path}")
        evidence[path] = {"path": path, "gitBlob": blob, "sha256": hashlib.sha256(content).hexdigest(),
                          "sizeBytes": len(content)}
    return evidence


def acquire(registry, lock, checkout, worker_revision, out):
    require(re.fullmatch(r"[0-9a-f]{40}", worker_revision), "Invalid worker revision")
    _, pins = validate(registry, lock)
    plan = make_plan(registry, lock)
    evidence = verify_blobs(checkout, registry["upstream"]["revision"], pins)
    out.mkdir(parents=True, exist_ok=True)
    root = out / "worker-output"
    root.mkdir(exist_ok=True)
    rows = []
    for job in plan["jobs"]:
        if job["stage"] != "acquire":
            continue
        path = f"{job['repository']}-acquire.json"
        limitations = [
            "Canonical upstream Git bytes identified and hash checked; this is not historical-source authentication.",
            "Domain-specific primary witness availability, interpretation and complete scope remain provisional.",
        ]
        artifact = {
            "jobId": job["id"],
            "planDigest": plan["planDigest"],
            "upstreamRevision": registry["upstream"]["revision"],
            "seedRevision": job["seedRevision"],
            "workerRevision": worker_revision,
            "canonicalEvidence": [evidence[row["path"]] for row in job["upstreamInputs"]],
            "limitations": limitations,
        }
        payload = (json.dumps(artifact, indent=2, ensure_ascii=False) + "\n").encode()
        (root / path).write_bytes(payload)
        rows.append({"jobId": job["id"], "result": "partial",
                     "revision": worker_revision, "artifact": path,
                     "sha256": hashlib.sha256(payload).hexdigest(),
                     "dependencyReceipts": {}, "limitations": limitations})
    reports = {"planDigest": plan["planDigest"], "jobs": rows}
    packet = evaluate(plan, reports, root)
    for name, content in (("automation-plan.json", plan), ("reports.json", reports),
                          ("alpha-review-packet.json", packet)):
        (out / name).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
    return packet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--worker-revision", required=True)
    args = parser.parse_args()
    registry = json.loads((ROOT / "research-tracks.json").read_text())
    lock = json.loads((ROOT / "upstream-lock.json").read_text())
    packet = acquire(registry, lock, args.checkout, args.worker_revision, args.out)
    print(f"Acquired {len(packet['reportedCandidateJobs'])} provisional source-input artifacts; "
          f"{len(packet['readyJobs'])} subsequent jobs ready. No release authorization.")


if __name__ == "__main__":
    main()
