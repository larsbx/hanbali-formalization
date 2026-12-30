"""Freeze the narrowly scoped research output, never a publication or an admission."""
import re
import sys
from pathlib import Path

from check_research_tracks import ROOT, git, require
from plan_alpha import canonical, digest, evaluate, make_plan
from model_q127 import read, sha

REPO = "larsbx/hanbali-formalization"
PROFILE = "research-replay-only; all outputs withheld"
DOMAIN_REVISIONS = {
    "hanbali-formal-kernel": "c73899225dca4ec35b4cb03d350786a784b4dc36",
    "hanbali-textual-corpus": "f6a49d96831903d93565dd9895d2079e92872bbe",
    "hanbali-juristic-ontology": "bf37a55ff06e4a300a8383fa4878541493aee018",
    "hanbali-legal-inference": "d0ef4a4b05db02e367e8c30abb9f5e973c991dee",
    "hanbali-faraid-research": "c4ec91db935c46c219262e26907dbec11b587afe",
    "hanbali-usul-al-fiqh-research": "cc177b977b864f1fb11c20fead528b756ffcd75d",
    "hanbali-qawaid-research": "907f76dbd4ff60bfbb357de0868d515e68a69ee8",
    "hanbali-muamalat-research": "54e390562795792356da05d8c528edad4fd78509",
    "hanbali-hadith-ilal-research": "5556673d166c1db273393b72df662ea0f016fe62",
    "hanbali-tahrir-al-madhhab-research": "9fae0e99a9800e27fb7c36325a187bd9c0141fac",
    "taymiyyan-logic-research": "a0018cfa99d5e7a45e64ef778cc2bef7c221cbc2"
}
# Exact integration schema for this scope; changes require a reviewed manifest revision.
ROWS = {
    "hanbali-textual-corpus": ("outputs", 10, "recordId"),
    "hanbali-juristic-ontology": ("actions", 34, "kindKey"),
    "hanbali-legal-inference": ("rows", 84, None),
    "hanbali-faraid-research": ("rows", 17, "case"),
    "hanbali-usul-al-fiqh-research": ("rows", 42, None),
    "hanbali-qawaid-research": ("rows", 9, "id"),
    "hanbali-muamalat-research": ("rows", 38, None),
    "hanbali-hadith-ilal-research": ("rows", 18, "case"),
    "hanbali-tahrir-al-madhhab-research": ("rows", 20, "case"),
    "taymiyyan-logic-research": ("rows", 13, "case"),
}
EXCLUSIONS = {
    "hanbali-formal-kernel": "No actual registry, numeric source binding or authorized reviewer; synthetic checks are not authority.",
    "hanbali-textual-corpus": "Only ten locked Q127 excerpt identities; physical edition authentication and full corpus coverage excluded.",
    "hanbali-juristic-ontology": "34 ACT-01 candidate kinds; 33 unresolved signatures and 64 role slots. Agency alternatives, scope and source occurrences unresolved.",
    "hanbali-legal-inference": "Synthetic scoped graph comparisons, not a complete historical precedence policy or legal applicability.",
    "hanbali-faraid-research": "Synthetic exact-only previews; primary passage and share-rule binding, eligibility derivation, distribution, rounding and priorities excluded.",
    "hanbali-usul-al-fiqh-research": "Finite supplied silence inventory only; M16/ACT-08 capture completeness and actual interpretation excluded.",
    "hanbali-qawaid-research": "Nine pinned Q127 annotations, four disputes; alternatives preserved. No completed exception catalogue or authenticated reading.",
    "hanbali-muamalat-research": "Both joint-agency revocation readings retained, including unadjudicated mixed-knowledge composition. No Mughni passage authentication, actual validity or effects.",
    "hanbali-hadith-ilal-research": "Synthetic transmission identities only; no identification of historical narrators, hidden defects, chronology, independence, or grading.",
    "hanbali-tahrir-al-madhhab-research": "Three digital witness byte matches, no issue-level passages or late-school precedence rule. All scoped comparisons synthetic.",
    "taymiyyan-logic-research": "Finite Boolean feature fixtures; no historical attribution, causal claim, or Mathlib cardinality verification.",
}


def encode(value):
    return canonical(value) + b"\n"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode(value))


def files(root):
    require(root.is_dir() and not root.is_symlink(), "Expected artifact directory")
    result = {}
    total = 0
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        require(not p.is_symlink() and re.fullmatch(r"[A-Za-z0-9_.\-/]+", rel), "Invalid evidence path")
        if p.is_dir():
            continue
        require(p.is_file() and p.stat().st_size <= 10_000_000, "Unsupported evidence file")
        raw = p.read_bytes()
        total += len(raw)
        require(total <= 30_000_000 and len(result) < 200, "Evidence bounds exceeded")
        result[rel] = {"sha256": sha(raw), "bytes": len(raw)}
    return result


def product():
    entries = []
    for line in git(ROOT, "ls-tree", "-r", "HEAD").splitlines():
        spec, path = line.split("\t", 1)
        mode, kind, oid = spec.split()
        require(kind == "blob" and mode in ("100644", "100755") and
                re.fullmatch(r"[A-Za-z0-9_.\-/]+", path), "Unexpected product entry")
        entries.append({"path": path, "mode": mode, "gitBlob": oid})
    return {"repository": REPO, "revision": git(ROOT, "rev-parse", "HEAD"),
            "tree": git(ROOT, "rev-parse", "HEAD^{tree}"), "entries": entries,
            "entryPoint": ".github/workflows/q127.yml"}


def freeze(bundle, descriptor):
    reg = read(ROOT / "research-tracks.json")
    lock = read(ROOT / "upstream-lock.json")
    plan = make_plan(reg, lock)
    reports = read(bundle / "reports.json")
    packet = evaluate(plan, reports, bundle / "worker-output")
    require(packet == read(bundle / "alpha-review-packet.json") and
            plan == read(bundle / "automation-plan.json"), "Planner packet drift")
    require(packet["readyJobs"] == ["alpha:assemble"] and
            packet["waitingJobs"] == ["alpha:output-replay"] and len(packet["receipts"]) == 66 and
            all(r["revision"] == descriptor["revision"] and r["result"] == "partial"
                for r in packet["receipts"]), "Not a complete provisional input")
    cores = {}
    rows = []
    for r in (x for x in packet["receipts"] if x["jobId"].endswith(":integrate")):
        track = r["jobId"].split(":")[0]
        x = read(bundle / "worker-output" / r["artifact"])
        require(x["workerRevision"] == descriptor["revision"] and
                x["jobId"] == r["jobId"] and x["releaseAuthorized"] is False and
                x["planDigest"] == plan["planDigest"] and
                x["dependencyReceipts"] == r["dependencyReceipts"] and
                x["domainRevision"] == DOMAIN_REVISIONS[track] and
                x["upstreamRevision"] == reg["upstream"]["revision"], "Unbound integration")
        cores[track] = {"artifact": r["artifact"], "sha256": r["sha256"],
                        "receiptDigest": r["receiptDigest"], "domainRevision": x["domainRevision"]}
        data = x["evidence"]
        if track not in ROWS:
            require(track == "hanbali-formal-kernel" and data["actualRegistry"] is None and
                    data["authorizedReviewers"] == [] and data["releaseAuthorized"] is False,
                    "Nonempty authority or unknown track")
            continue
        field, n, identity = ROWS[track]
        require(len(data[field]) == n and data.get("releaseAuthorized", False) is False and
                data.get("sourceCorrespondence", "unreviewed") == "unreviewed", "Changed output scope")
        require(all(data[k] == [] for k in data if k.startswith("actual") or k == "judgments"),
                "Unexpected asserted output")
        for index, row in enumerate(data[field]):
            require(row["disposition"] == "withheld" and
                    row.get("sourceRef") is None and row.get("sourceOccurrence") is None, "Promoted output")
            ident = row[identity] if identity else index
            rows.append(dict(track=track, index=index, identity=ident,
                             disposition="withheld", record=row))
    require(set(cores) == set(DOMAIN_REVISIONS) and len(rows) == 285, "Incomplete output inventory")
    require(len({(r["track"], digest(r["identity"])) for r in rows}) == 285, "Duplicate output identities")
    docket = {
        "schemaVersion": 1,
        "profile": PROFILE,
        "decision": "deferred; exact package and replay only",
        "requiredReview": plan["humanReviewDocket"],
        "tracks": [
            dict(repository=t["repository"], obligation=t["obligation"], issue=t["issue"],
                 inputs=t["inputs"], unreviewed=t["sourceCorrespondence"],
                 outstanding=t["proofObligation"], exclusions=EXCLUSIONS[t["repository"]],
                 evidence=cores[t["repository"]],
                 limitations=sorted({q["detail"] for q in packet["limitations"]
                                     if q["job"].startswith(t["repository"] + ":")}))
            for t in reg["tracks"]
        ],
        "releaseAuthorized": False,
    }
    corpus = {"schemaVersion": 1, "profile": PROFILE, "rows": rows, "releaseAuthorized": False}
    manifest = {
        "schemaVersion": 1, "profile": PROFILE, "product": descriptor,
        "planDigest": plan["planDigest"], "inputPacketDigest": packet["packetDigest"],
        "canonicalIDA": lock["canonicalIDA"], "trackRevisions": DOMAIN_REVISIONS,
        "dependencyNote": "Exact build pins and scoped receipts remain in the evidence and product source.",
        "evidence": files(bundle), "docketSha256": sha(encode(docket)),
        "corpusSha256": sha(encode(corpus)), "rows": len(rows), "releaseAuthorized": False,
    }
    manifest["packageDigest"] = digest(manifest)
    return manifest, corpus, docket, plan


def advance(plan, reports, artifacts, stage, evidence, revision):
    packet = evaluate(plan, reports, artifacts)
    job = "alpha:" + stage
    require(job in packet["readyJobs"], "Alpha stage not ready")
    deps = next(j["requires"] for j in plan["jobs"] if j["id"] == job)
    links = {r["jobId"]: r["receiptDigest"] for r in packet["receipts"] if r["jobId"] in deps}
    name = job.replace(":", "-") + ".json"
    payload = dict(jobId=job, revision=revision, evidence=evidence, dependencyReceipts=links,
                   releaseAuthorized=False)
    write(artifacts / name, payload)
    reports["jobs"].append(dict(jobId=job, revision=revision, artifact=name, result="partial",
        sha256=sha((artifacts / name).read_bytes()), dependencyReceipts=links,
        limitations=["Research replay scope only. All output rows withheld; source and release authentication deferred."]))
    return evaluate(plan, reports, artifacts)


if __name__ == "__main__":
    bundle, out = map(Path, sys.argv[1:])
    manifest, _, _, _ = freeze(bundle, product())
    write(out / "manifest.json", manifest)
    print("Frozen research package digest", manifest["packageDigest"], flush=True)
