"""HB-F03: cold replay the exact ontology and retain all unresolved candidates."""
import ontology_oracle
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

from kernel_review import report as kernel_report
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-juristic-ontology"
REV = "bf37a55ff06e4a300a8383fa4878541493aee018"
PINS = {
    "HanbaliOntology.lean": "b9d77180697442927c6dfcc055799d3b7528564a",
    "audit_replay.py": "733d56cb00ddecf9f19df1897883f1ceefe40d71",
    "canonical_act_index.py": "9e685ac834b6129251d38488580881557355d160",
    "evidence/canonical-act-summary.json": "ace66847d163377be930cc98820ff2e0e74f9d6c",
    "generate_catalogue_checks.py": "d25436504f072e78d47bf848662c8a12917c3f47",
    "upstream-lock.json": "c4ca590b1d131c9dbc98a43d5471839be10cfd6a",
    "validate_registry.py": "225498d667b855c0350880b0a09eb641e09fffdf"
}
EXPECTED_COUNTS = {
    "candidateActions": 34,
    "representableCandidates": 1,
    "unresolvedKinds": 33,
    "unresolvedRoleSlots": 64,
    "legacyIdentityCount": 34,
    "legacyMultiCandidateIds": 1,
    "normalizationCases": 12,
    "normalizationWithoutActTarget": 4,
}
LIMITS = [
    "Structural candidate-kind catalogue only; no target occurrence, subject or judgment binding.",
    "33 unresolved signatures and 64 unresolved role slots remain; one candidate is representable.",
    "Legacy agency identity has competing candidates; four normalization cases have no act target.",
    "No source meaning, authentication, admission, authority or legal result.",
]
ENDPOINTS = ["project_iff", "project_preserves_roles", "project_unknown_role_rejected",
             "project_conflict_rejected"]
MARKER = '"ontology-catalogue-replay: 34 canonical candidates, 2 registry guards, 6 negative controls"'


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=REV, limitations=LIMITS)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def audit(log):
    lines = log.decode().splitlines()
    require(len(lines) == 5 and lines[-1] == MARKER, "Ontology receipt length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(rf"'Hanbali\.Ontology\.{name}' (does not depend on any axioms|"
                             r"depends on axioms: \[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])",
                             line), "Bad ontology proof receipt: " + line)


def prepare(out, ontology, upstream):
    require(git(ontology, "rev-parse", "HEAD") == REV, "Ontology checkout drift")
    for path, pin in PINS.items():
        require(blob((ontology / path).read_bytes()) == pin, "Ontology input drift: " + path)
    registry = read(ROOT / "research-tracks.json")
    require(git(upstream, "rev-parse", "HEAD") == registry["upstream"]["revision"], "IDA checkout drift")
    track = next(t for t in registry["tracks"] if t["repository"] == TRACK)
    objects = {}
    for item in track["inputs"]:
        raw = (upstream / item["path"]).read_bytes()
        require(blob(raw) == item["blob"], "Canonical input drift")
        objects[item["path"]] = {"blob": item["blob"], "sha256": sha(raw)}
    sys.path.insert(0, str(ontology.resolve()))
    try:
        indexer = load_module("canonical_act_index", ontology / "canonical_act_index.py")
        generator = load_module("generate_catalogue_checks", ontology / "generate_catalogue_checks.py")
        index = indexer.build_index(upstream)
        frozen = read(ontology / "evidence/canonical-act-summary.json")
        computed = indexer.summary(index)
        require(computed == frozen, "Ontology summary drift")
        source = generator.generate(index, (ontology / "HanbaliOntology.lean").read_text()).encode()
    finally:
        sys.path.pop(0)
    require(frozen["counts"] == EXPECTED_COUNTS and index["authorityGranted"] is False, "Scope change")
    (out / "ontology-index.json").write_text(json.dumps(index, sort_keys=True, indent=2) + "\n")
    path = out / "OntologyReplay.lean"
    path.write_bytes(source)
    report(out, "extract", {"objects": objects, "summary": frozen, "ontologyBlobs": PINS})
    report(out, "model", {"source": path.name, "sourceSha256": sha(source),
                          "candidateActions": 34, "representableCandidates": 1})
    cwd = upstream / "formal/lean"
    subprocess.run(["lake", "build", "Usul.Typing.IDAActRegistry"], cwd=cwd, check=True)
    proc = subprocess.run(["lake", "env", "lean", "-DwarningAsError=true", str(path.resolve())],
                          cwd=cwd, stdout=subprocess.PIPE)
    log = proc.stdout
    (out / "ontology.log").write_bytes(log)
    print(log.decode(), flush=True)
    proc.check_returncode()
    audit(log)
    report(out, "prove", {"sourceSha256": sha(source), "logSha256": sha(log),
                          "receipts": log.decode().splitlines(),
                          "upstreamRevision": registry["upstream"]["revision"]})
    return index


def project_actions(index):
    actions = []
    for row in index["actions"]:
        status = {"representable_candidate": "typed-candidate",
                  "unresolved_roles": "unresolved-roles"}[row["status"]]
        actions.append({"kindKey": row["kindKey"], "status": status,
                        "roles": row["orderedRoles"], "sourceOccurrence": None,
                        "disposition": "withheld"})
    return {"actions": actions, "representable": 1, "withheld": 34,
            "legacyAlternatives": {k: v for k, v in index["legacyCandidates"].items() if len(v) > 1},
            "sourceCorrespondence": "unreviewed", "releaseAuthorized": False}


def replay(out, index, hashes, upstream):
    log = (out / "ontology.log").read_bytes()
    audit(log)
    rejected_axiom = (b"'Hanbali.Ontology.project_iff' depends on axioms: [sorryAx]\n" +
                      b"\n".join(log.splitlines()[1:]) + b"\n")
    for bad in (log + log, log.replace(b"34 canonical", b"35 canonical"),
                log.replace(b"project_iff", b"project_conflict_rejected"), rejected_axiom):
        try:
            audit(bad)
        except ValueError:
            continue
        raise ValueError("Accepted malformed ontology evidence")
    report(out, "replay", {"compared": hashes, "logMutations": 4, "canonicalCandidates": 34,
                           "independence": "Fresh runner and upstream build; same pinned generator."})
    evidence = project_actions(index)
    audit_result = ontology_oracle.controls(evidence, upstream)
    report(out, "integrate", evidence)
    integrated = read(out / "worker-output/ontology-integrate.json")
    ontology_oracle.check(integrated["evidence"], ontology_oracle.expected(upstream))
    print("HB-F03 ACT-01 oracle:", json.dumps(audit_result, sort_keys=True))
    require(len(integrated["evidence"]["actions"]) == 34 and
            all(x["disposition"] == "withheld" and x["sourceOccurrence"] is None
                for x in integrated["evidence"]["actions"]), "Ontology output promotion")
    # Kernel integration becomes ready only after both dependency replays.
    kernel_report(out, "integrate", {
        "ontologyOutputAudit": audit_result,
        "ontologyOutputSha256": sha((out / "worker-output/ontology-integrate.json").read_bytes()),
        "ontologyReceipt": integrated["dependencyReceipts"].get("hanbali-juristic-ontology:replay"),
        "adapter": "CheckedReview", "result": "conditional-only",
        "actualRegistry": None, "authorizedReviewers": [], "releaseAuthorized": False,
    })
    kernel = read(out / "worker-output/kernel-integrate.json")
    require(set(kernel["dependencyReceipts"]) == {
        "hanbali-formal-kernel:replay", "hanbali-textual-corpus:replay",
        "hanbali-juristic-ontology:replay"
    }, "Kernel integration dependencies")
    print("HB-F03: 34 withheld candidates; HB-F01/F05: conditional integration only")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
