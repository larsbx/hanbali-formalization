"""Fresh runner comparison and independent finite oracle for the nine Q127 cases."""
import copy
import hashlib
import json
import sys
from pathlib import Path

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


def run(fresh, producer, upstream):
    # Reconstruct locally before reading the other job's files. Never execute those files.
    files = ["reports.json", "alpha-review-packet.json", "Q127Trace.lean", "trace.log",
             "Q127.lean"] + ["worker-output/" + p.name for p in (fresh / "worker-output").iterdir()]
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
    # Preserve the exact compared packet before advancing the planner.
    for path in ("reports.json", "alpha-review-packet.json"):
        (fresh / ("before-replay-" + path)).write_bytes((fresh / path).read_bytes())
    advance(fresh, "replay", {"compared": hashes, "cases": 9, "negativeControls": 11,
                              "scope": "Separate runner, same generator; independent fixture oracle only."})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
