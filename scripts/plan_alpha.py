"""Deterministic, provisional pre-Alpha work planner and artifact handoff.

This is a worker contract, not a proof prover, signature verifier or release authority.
Worker reports are artifact-integrity checked scheduling inputs, not attestations.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from check_research_tracks import ROOT, require, validate

STAGES = [
    ("acquire", "Resolve pinned source IDs, lawful available bytes and exact hashes; record missing evidence."),
    ("extract", "Produce machine-readable candidate passages, variant readings, attribution and source locators; preserve unknowns."),
    ("model", "Generate typed, explicit-profile formal semantics; reuse canonical IDA interfaces and encode alternative interpretations."),
    ("prove", "Attempt Lean proofs and exact counterexamples; record failed/open obligations separately rather than fabricate a theorem."),
    ("replay", "Independently run applicable exact-head build, axiom audit, finite oracle and adversarial checks; attach actual results."),
    ("integrate", "Assemble a provisional domain package with typed interfaces and independently reproducible outputs; expose gaps."),
]
HUMAN_DOCKET = [
    "Authenticate provenance, edition identity and passage interpretation for the declared release scope.",
    "Adjudicate competing readings, exception coverage, precedence and legal applicability.",
    "Review open mathematical and evidential claims; restrict or withhold unsupported outputs.",
    "Authenticate the exact frozen package, evidence manifest and output replay; approve or refuse release.",
]


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def make_plan(registry, lock):
    order, _ = validate(registry, lock)
    by_repo = {row["repository"]: row for row in registry["tracks"]}
    jobs = []
    for name in order:
        row = by_repo[name]
        previous = None
        for stage, instruction in STAGES:
            job_id = f"{name}:{stage}"
            deps = [] if previous is None else [previous]
            if stage == "integrate":
                deps += [f"{d}:replay" for d in row["researchPrerequisites"]]
            jobs.append({
                "id": job_id,
                "repository": name,
                "obligation": row["obligation"],
                "stage": stage,
                "requires": deps,
                "seedRevision": row["seedRevision"],
                "upstreamRevision": registry["upstream"]["revision"],
                "upstreamInputs": row["inputs"],
                "issue": row["issue"],
                "instruction": instruction,
                "goal": row["goal"],
                "proofObligation": row["proofObligation"],
                "negativeControls": row["controls"],
                "authority": "provisional-candidate-only",
                "humanPrerequisites": [],
            })
            previous = job_id
    jobs += [
        {"id": "alpha:assemble", "repository": "hanbali-formalization",
         "stage": "assemble", "requires": [f"{name}:integrate" for name in order],
         "instruction": "Freeze integrated candidate package, dependency manifest, proof evidence, assumptions, gaps and output corpus.",
         "authority": "provisional-candidate-only", "humanPrerequisites": []},
        {"id": "alpha:output-replay", "repository": "hanbali-formalization",
         "stage": "output-replay", "requires": ["alpha:assemble"],
         "instruction": "Independently replay frozen candidate outputs; retain exact package identity and every failure/unsupported case.",
         "authority": "provisional-candidate-only", "humanPrerequisites": []},
    ]
    core = {"schemaVersion": 1, "policy": "automation-first-alpha-review-only",
            "sourceSnapshotDigest": digest(registry), "jobs": jobs,
            "humanReviewDocket": HUMAN_DOCKET, "releaseAuthorized": False}
    return {**core, "planDigest": digest(core)}


def read_artifact(root, path):
    require(isinstance(path, str) and path and not Path(path).is_absolute(), "Artifact path must be relative")
    require(all(p not in ("", ".", "..") for p in path.split("/")), "Unsafe artifact path")
    root = root.resolve()
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root) and resolved.is_file(), "Artifact missing or outside root")
    return hashlib.sha256(resolved.read_bytes()).hexdigest()


def evaluate(plan, reports, artifacts):
    core = {key: value for key, value in plan.items() if key != "planDigest"}
    require(digest(core) == plan["planDigest"], "Invalid plan digest")
    require(reports["planDigest"] == plan["planDigest"], "Report from different plan")
    require(plan["releaseAuthorized"] is False, "Planner cannot authorize release")
    jobs = {job["id"]: job for job in plan["jobs"]}
    rows = reports["jobs"]
    ids = [row["jobId"] for row in rows]
    require(len(ids) == len(set(ids)) and set(ids) <= jobs.keys(), "Duplicate or unknown job")
    by_id = {row["jobId"]: row for row in rows}
    done, accepted, limitations, artifacts_seen = set(), {}, [], set()
    for job in plan["jobs"]:
        job_id = job["id"]
        if job_id not in by_id:
            continue
        row = by_id[job_id]
        require(set(row) == {"jobId", "result", "revision", "artifact", "sha256",
                             "dependencyReceipts", "limitations"}, "Unexpected worker report fields")
        result = row["result"]
        require(result in ("candidate", "partial", "failed"), "Invalid worker status")
        require(all(dep in done for dep in job["requires"]), f"{job_id}: missing successful prerequisite")
        expected = {dep: accepted[dep]["receiptDigest"] for dep in job["requires"]}
        require(row["dependencyReceipts"] == expected, f"{job_id}: stale or mismatched prerequisite receipt")
        require(isinstance(row["revision"], str) and re.fullmatch(r"[0-9a-f]{40}", row["revision"]),
                "Invalid worker revision descriptor")
        require(isinstance(row["limitations"], list) and
                all(isinstance(x, str) and x.strip() for x in row["limitations"]), "Invalid limitation list")
        require(result == "candidate" or row["limitations"], "Partial/failed result must declare gaps")
        require(row["artifact"] not in artifacts_seen, "Reused artifact path")
        artifacts_seen.add(row["artifact"])
        require(read_artifact(artifacts, row["artifact"]) == row["sha256"], "Artifact digest mismatch")
        accepted[job_id] = {"receiptDigest": digest(row), **row}
        # Partial outputs unblock further provisional construction, never claims of verification.
        if result != "failed":
            done.add(job_id)
        limitations += [{"job": job_id, "detail": x, "disposition": "deferred-or-retry"}
                        for x in row["limitations"]]
    ready = [job["id"] for job in plan["jobs"]
             if job["id"] not in done and all(dep in done for dep in job["requires"])]
    waiting = [job["id"] for job in plan["jobs"] if job["id"] not in done and job["id"] not in ready]
    assembled = len(done) == len(jobs)
    # Reports could describe failed proof attempts, unreviewed sources, or structural-only checks.
    # Even a complete report set is merely a handoff; human authorization is deliberately absent.
    packet = {
        "schemaVersion": 1,
        "planDigest": plan["planDigest"],
        "state": "candidate-assembled-awaiting-alpha-authentication" if assembled else "automation-in-progress",
        "releaseAuthorized": False,
        "reportMeaning": "artifact-byte-identity-only; worker revision and claims require independent replay",
        "readyJobs": ready,
        "waitingJobs": waiting,
        "reportedCandidateJobs": sorted(done),
        "receipts": list(accepted.values()),
        "limitations": limitations,
        "humanReviewDocket": plan["humanReviewDocket"],
        "unsupportedOutputsMustBeWithheld": True,
    }
    return {**packet, "packetDigest": digest(packet)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports", type=Path, help="Optional worker report JSON for this plan digest")
    parser.add_argument("--artifacts", type=Path, default=Path("."), help="Worker artifact root")
    parser.add_argument("--out", type=Path, required=True, help="Directory for reproducible plan and packet")
    args = parser.parse_args()
    registry = json.loads((ROOT / "research-tracks.json").read_text())
    lock = json.loads((ROOT / "upstream-lock.json").read_text())
    plan = make_plan(registry, lock)
    reports = json.loads(args.reports.read_text()) if args.reports else {"planDigest": plan["planDigest"], "jobs": []}
    packet = evaluate(plan, reports, args.artifacts)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in (("automation-plan.json", plan), ("alpha-review-packet.json", packet)):
        (args.out / name).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(plan['jobs'])} jobs; {len(packet['readyJobs'])} ready; {len(packet['reportedCandidateJobs'])} candidate reports")
    print(f"State: {packet['state']}; release authorized: {packet['releaseAuthorized']}")


if __name__ == "__main__":
    main()
