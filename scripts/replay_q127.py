"""Fresh runner comparison and independent finite oracle for the nine Q127 cases."""
import copy
import hashlib
import json
import sys
from pathlib import Path

import faraid_review
import inference_review
import kernel_review
import hadith_review
import tahrir_review
import tay_review
import muamalat_review
import usul_review
import ontology_review
import project_q127 as projection
from model_q127 import advance, audit, read, require, sha

# Literal, ordered inventory from the pinned candidate annotations, not extracted outputs.
TABLE = {(False, False): "mubashir", (False, True): "mubashir",
         (True, False): "sabab", (True, True): "shared"}
FACTS = [(False, True)] * 3 + [(True, False)] * 2 + [(True, True)] * 3 + [(False, True)]
POSITIONS = {4: ["sabab", "shared", "mubashir"], 5: ["shared", "mubashir"],
             6: ["shared", "sabab"], 8: ["mubashir", "shared"]}
BASE = "ibn_rajab.taqrir_qawaid.openiti_rajab_shamela21730.q127"


def oracle(packet, cases):
    rows = packet["rows"]
    require(packet["releaseAuthorized"] is False and packet["sourceCorrespondence"] == "unreviewed",
            "Authority change")
    require(len(rows) == len(cases) == 9, "Inventory")
    for i, (row, case) in enumerate(zip(rows, cases)):
        require(row["id"] == case["far"] == BASE + f".f{i:03d}" and
                row["locator"] == f"src:openiti-rajab-shamela21730/v01:p284#q127.f{i:03d}",
                "Foreign case")
        a, u = FACTS[i]
        expected = {"arising_from_sabab": a, "udwan_in_mubashara": u}
        require(json.dumps(row["facts"], sort_keys=True) == json.dumps(expected, sort_keys=True)
                and row["fixtureExpected"] == TABLE[a, u], "Reading")
        require(row["disposition"] == "withheld" and
                row["annotation"] == ("genuine_ikhtilaf" if i in POSITIONS else "derivable"),
                "Disposition")
        positions = row["alternatives"]
        require([p["label"] for p in positions] == POSITIONS.get(i, []), "Positions")
        for p, raw in zip(positions, case.get("positions", []), strict=True):
            identity = json.dumps(raw["who"], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            require(p["attributionDigest"] == hashlib.sha256(identity.encode()).hexdigest(),
                    "Attribution")


def controls(packet, cases, log):
    oracle(packet, cases)
    changes = [("fixtureExpected", "shared"), ("disposition", "released"), ("id", BASE),
               ("locator", "other"), ("annotation", "derivable"), ("alternatives", []),
               ("facts", {"arising_from_sabab": 1, "udwan_in_mubashara": False})]
    for key, value in changes:
        bad = copy.deepcopy(packet)
        bad["rows"][4][key] = value
        try:
            oracle(bad, cases)
        except ValueError:
            continue
        raise ValueError("Mutation accepted: " + key)
    audit(log)
    for bad in (log.split(b"\n", 1)[1], log + log, log.replace(b"trace_0", b"trace_1"),
                b"'q127_no_catalogue' depends on axioms: [sorryAx]\n" + log.split(b"\n", 1)[1]):
        try:
            audit(bad)
        except ValueError:
            continue
        raise ValueError("Bad proof log accepted")


def projection_controls(packet, witness, log):
    frozen = read(projection.ROOT / "evidence/q127-witness.json")
    projection.check_inputs(frozen, witness, packet)
    changes = {
        "startByte": 1083304, "endByteExclusive": 1084036, "rawSha256": "a" * 64,
        "excerptSha256": "b" * 64, "locator": "wrong", "lineSha256": "c" * 64,
    }
    for field, value in changes.items():
        bad = copy.deepcopy(witness)
        bad["ranges"][0][field] = value
        try:
            projection.check_inputs(frozen, bad, packet)
        except ValueError:
            continue
        raise ValueError("Accepted modified projection: " + field)
    projection.audit(log)
    for bad in (log + log, log.split(b"\n", 1)[1], log.replace(b"pinned_sound", b"pinned_iff"),
                b"'Hanbali.CorpusBound.project_iff' depends on axioms: [sorryAx]\n" + log.split(b"\n", 1)[1]):
        try:
            projection.audit(bad)
        except ValueError:
            continue
        raise ValueError("Accepted invalid projection log")


def run(fresh, producer, upstream, ontology):
    # Reconstruct locally before reading the other job's files. Never execute those files.
    files = ["reports.json", "alpha-review-packet.json", "Q127Trace.lean", "trace.log",
             "Q127.lean", "Q127Corpus.lean", "corpus.log", "kernel.log", "review.log", "OntologyReplay.lean", "ontology.log", "ontology-index.json",
             *faraid_review.FILES, *inference_review.FILES, *usul_review.FILES, *muamalat_review.FILES, *hadith_review.FILES, *tahrir_review.FILES, *tay_review.FILES] + ["worker-output/" + p.name for p in (fresh / "worker-output").iterdir()]
    hashes = {}
    for path in sorted(files):
        raw = (fresh / path).read_bytes()
        require(raw == (producer / path).read_bytes(), "Fresh replay mismatch: " + path)
        hashes[path] = sha(raw)
    packet = read(fresh / "worker-output/q127.json")
    witness = (fresh / "worker-output/q127-witness.json").read_bytes()
    require(sha(witness) == packet["witnessArtifactSha256"], "Wrong witness dependency")
    cases = read(upstream / "corpus/takhrij/rajab_m8_q127_furu.json")["cases"]
    controls(packet, cases, (fresh / "trace.log").read_bytes())
    projection_controls(packet, json.loads(witness)["evidence"], (fresh / "corpus.log").read_bytes())
    # Preserve the exact compared packet before advancing the planner.
    for path in ("reports.json", "alpha-review-packet.json"):
        (fresh / ("before-replay-" + path)).write_bytes((fresh / path).read_bytes())
    kernel_review.replay(fresh, hashes)
    inference_review.replay(fresh, hashes)
    usul_review.replay(fresh, hashes)
    muamalat_review.replay(fresh, hashes)
    advance(fresh, "replay", {"compared": hashes, "cases": 9, "negativeControls": 11,
                              "scope": "Separate runner, same generator; independent fixture oracle only."})

    projection.report(fresh, "replay", {"compared": hashes, "mutationControls": 10,
                                        "scope": "Fresh runner; same Lean generator; separate raw slice oracle."})
    # The exact ontology replay unlocks both its withheld integration and the
    # kernel's conditional-only integration after the kernel and corpus receipts.
    ontology_index = read(fresh / "ontology-index.json")
    ontology_review.replay(fresh, ontology_index, hashes, upstream)
    faraid_review.replay(fresh, hashes)
    hadith_review.replay(fresh, hashes)
    tahrir_review.replay(fresh, hashes)
    tay_review.replay(fresh, hashes)
    # A small metadata-only output corpus, not a registry or Alpha assembly.
    rows = json.loads(witness)["evidence"]["ranges"]
    projection.report(fresh, "integrate", {
        "rangeDigest": projection.FROZEN,
        "outputs": [dict(recordId=row["id"], locator=row["locator"],
                         startByte=row["startByte"], endByteExclusive=row["endByteExclusive"],
                         rawSha256=row["rawSha256"], sourceRef=None, disposition="withheld")
                    for row in rows],
        "reason": "Unreviewed digital transcript; empty numeric binding table.",
        "proofInput": hashes["Q127Corpus.lean"], "proofLog": hashes["corpus.log"],
    })

    integrated = read(fresh / "worker-output/q127-corpus-integrate.json")
    outputs = integrated["evidence"]["outputs"]
    frozen = read(projection.ROOT / "evidence/q127-witness.json")
    require(not integrated["releaseAuthorized"] and len(outputs) == 10, "Integration scope")
    for row, item in zip(frozen["ranges"], outputs, strict=True):
        require(item["recordId"] == row["id"] and item["sourceRef"] is None
                and item["disposition"] == "withheld"
                and all(item[k] == row[k] for k in ("locator", "startByte", "endByteExclusive", "rawSha256")),
                "Corpus output mismatch")
    print("HB-F02: 10 integrated excerpt identities checked; zero SourceRefs")

    # Require the planner's three exact replay receipts before even a partial join.
    joined = []
    for case, span in zip(packet["rows"], outputs[1:], strict=True):
        require(case["id"] == span["recordId"] and case["locator"] == span["locator"], "Crossed case")
        joined.append(dict(id=case["id"], locator=span["locator"], facts=case["facts"],
                           alternatives=case["alternatives"], annotation=case["annotation"],
                           fixtureExpected=case["fixtureExpected"], annotationDigest=case["annotationDigest"],
                           rawSha256=span["rawSha256"], sourceRef=None, disposition="withheld"))
    corpus_file = fresh / "worker-output/q127-corpus-integrate.json"
    advance(fresh, "integrate", {
        "corpusArtifactSha256": sha(corpus_file.read_bytes()),
        "traceSourceSha256": hashes["Q127Trace.lean"], "traceLogSha256": hashes["trace.log"],
        "rows": joined, "sourceCorrespondence": "unreviewed", "releaseAuthorized": False,
        "review": "Not attempted: no numeric source bindings, actual registry or exception catalogue.",
    })
    bundle = read(fresh / "worker-output/q127-integrate.json")
    require(set(bundle["dependencyReceipts"]) == {
        "hanbali-qawaid-research:replay", "hanbali-textual-corpus:replay", "hanbali-formal-kernel:replay"
    }, "Missing integration receipts")
    oracle(bundle["evidence"], cases)
    for row, frozen_span in zip(bundle["evidence"]["rows"], frozen["ranges"][1:], strict=True):
        require(row["sourceRef"] is None and row["rawSha256"] == frozen_span["rawSha256"],
                "Bad integrated source identity")
    print("QAW-01: nine withheld outputs; four disputes; three replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
