"""USUL-01 conditional inventory; no real silence, reading or authorization."""
import re
import subprocess
import sys
from itertools import product
from pathlib import Path

from kernel_review import strict
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-usul-al-fiqh-research"
REV = "cc177b977b864f1fb11c20fead528b756ffcd75d"
PINS = {
    "HanbaliUsul.lean": "15dd97bc573fa8c319b30993c3c99c531ce4ec6c",
    "check_axioms.py": "337b2c79a4afd292f700a0f1f7d3cd18502ae142",
    "lakefile.toml": "19b80314312267ab1fb682b98714048a056102b8",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5"
}
CONTEXT = {
    "IDA": ("Constraint", "Key"),
    "Sadi": ("ruled", "q06_no_worship_without_dalil", "q06_customs_permitted_by_default"),
    "IDAJudgment": ("Answer", "Scope", "accepted_iff"),
    "IDAOmissionSemantics": ("Exhaustive", "covered_no_completion_iff"),
}
LIMITS = [
    "Synthetic finite inventories only; status labels are assumptions, not authentications.",
    "No historical coverage, source meaning, or conclusion from mere absence of a report.",
    "M16/ACT-08 completion-history exhaustivity and actual IDA authorization remain open.",
    "No validity or admitted judgment; explicit evidence is not adjudicated in the silence fragment.",
]
FILES = ("SilenceProbe.lean", "usul.log", "silence-probe.log")
ATTACKS = ("profile", "time", "question-id", "validity-question", "domain", "empty",
           "missing-passage", "missing-exception", "duplicate-passage", "swapped-passage")
ENDPOINTS = ("constraint_requires_binding", "unbound_pending", "bound_conflict", "candidate_requires_inventory")


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=REV, limitations=LIMITS)


def context(upstream):
    reg = read(ROOT / "research-tracks.json")
    require(git(upstream, "rev-parse", "HEAD") == reg["upstream"]["revision"], "Wrong IDA revision")
    track = next(t for t in reg["tracks"] if t["repository"] == TRACK)
    data = {}
    for entry in track["inputs"]:
        path = entry["path"]
        raw = (upstream / path).read_bytes()
        require(blob(raw) == entry["blob"], "Drift: " + path)
        positions = {}
        for name in CONTEXT[Path(path).stem]:
            hits = [idx for idx, line in enumerate(raw.decode().splitlines(), 1)
                    if re.match(r"^(?:def|theorem|structure) " + re.escape(name) + r"(?=\s|:|$)", line)]
            require(len(hits) == 1, "Drift: " + name)
            positions[name] = hits[0]
        data[path] = {"sha256": sha(raw), "blob": entry["blob"], "declarations": positions}
    require(len(data) == 4, "Wrong context inventory")
    return data


def oracle(raw):
    lines = raw.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Wrong trace length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(r"'Hanbali\.UsulTheory\.BoundedSilence\." + name +
                             r"' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Wrong theorem receipt: " + line)
    rows = []
    # Independent table: only the silent/silent pair is eligible, unless
    # an explicit conflict is being preserved instead.
    states = ("silent", "unresolved", "explicit", "conflicting")
    for d, code in (("ada", "mubah"), ("ibada", "haram")):
        for pair in product(states, repeat=2):
            result = "conflict" if "conflicting" in pair else "pending"
            if pair == ("silent", "silent"):
                result = "candidate-" + code
            rows.append({"syntheticDomain": d, "case": list(pair), "result": result,
                         "sourceRef": None, "disposition": "withheld"})
    rows.extend({"syntheticDomain": "ada", "case": name, "result": "pending",
                 "sourceRef": None, "disposition": "withheld"} for name in ATTACKS)
    require(lines[-1].split(";") == [row["result"] for row in rows], "Wrong bounded silence trace")
    return rows


def run(out, usul, upstream):
    require(git(usul, "rev-parse", "HEAD") == REV, "Wrong usul revision")
    for name, pin in PINS.items():
        require(blob((usul / name).read_bytes()) == pin, "Usul drift: " + name)
    report(out, "extract", {"contextOnly": context(upstream), "domainBlobs": PINS, "actualReadings": []})
    probe = out / FILES[0]
    probe.write_bytes((ROOT / "scripts/SilenceProbe.lean").read_bytes())
    report(out, "model", {"sourceSha256": sha(probe.read_bytes()), "syntheticRows": 42,
                          "omissionEquivalence": "not established"})
    subprocess.run(["lake", "build"], cwd=usul, check=True)
    log = out / FILES[1]
    log.write_bytes(strict(usul, "HanbaliUsul.lean"))
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=usul, check=True)
    raw = strict(usul, probe.resolve())
    (out / FILES[-1]).write_bytes(raw)
    rows = oracle(raw)
    report(out, "prove", {"files": {p: sha((out / p).read_bytes()) for p in FILES},
                          "scopedDomainEndpoints": 11, "inventoryEndpoints": len(ENDPOINTS),
                          "syntheticRows": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"candidate-mubah", b"candidate-haram", 1),
                raw.replace(b"pending", b"candidate-mubah", 1), raw.replace(b"conflict;", b"pending;", 1),
                raw.replace(b"candidate_requires_inventory", b"other", 1),
                raw.rsplit(b";", 1)[0] + b";candidate-mubah\n"):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered silence evidence")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 6,
                           "independence": "Fresh runner; same Lean code, separate finite table."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "releaseAuthorized": False, "actualJudgments": []})
    packet = read(out / "worker-output/usul-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-formal-kernel:replay"},
            "Wrong usul prerequisites")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Changed usul output")
    print("USUL-01: 42 withheld synthetic traces; six mutations refused; two replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
