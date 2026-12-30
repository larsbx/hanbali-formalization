"""TAY-02/03: reachable observational identification, without cardinality promotion."""
import re
import subprocess
import sys
from itertools import product
from pathlib import Path

from kernel_review import strict
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "taymiyyan-logic-research"
REV = "a0018cfa99d5e7a45e64ef778cc2bef7c221cbc2"
PINS = {
    "TaymiyyanLogic.lean": "c17c624e1731792c803e20cf49562d3edf0f383f",
    "check_axioms.py": "3a093e7fd0b54d7f927a956019170d9b97fd9c4d",
    "lakefile.toml": "1c8f4e83306a4e5e7b92ff1ad7a2a6b497391799",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
    "scripts/controls.py": "199ffbb6043c62dda7e45758b159f1ec674602c4"
}
CONTEXT = {
    "Factor": ("factorsOnB_iff", "unattested_assignment", "extensions_unique_iff_attested"),
    "Qiyas": ("Agrees", "dawaran_not_unique"),
    "IDAIdentifiability": ("extension_card", "hukm_extension_card"),
}
LIMITS = [
    "Synthetic scope, features, answer labels and observations only. Fit is not causal identification.",
    "Only the nominal finite feature model and reachable case domain are considered.",
    "Mathlib cardinality declarations are pinned metadata, not compiled or counted in this scope.",
    "No primary textual attribution, historical or legal identification, authority, or admission.",
]
FILES = ("IdentificationProbe.lean", "tay.log", "identification-probe.log")
ENDPOINTS = ("reachable_identification_iff", "unseen_two_extensions", "identified_checks_source_scope")
# (case, observations, authority-free structural evidence gate)
CASES = (
    ("covered", ((0, True), (2, False)), True),
    ("reverse-and-add", ((2, False), (1, True), (0, True)), True),
    ("duplicate-particular", ((0, True), (0, True), (2, False)), True),
    ("unseen-reachable", ((0, True), (1, True)), True),
    ("conflicting-fiber", ((0, True), (1, False)), True),
    ("conflicting-particular", ((0, True), (0, False), (2, False)), True),
    ("empty", (), False),
    ("coverage-incomplete", ((0, True), (2, False)), False),
    ("foreign-profile", ((0, True), (2, False)), False),
    ("contested", ((0, True), (2, False)), False),
    ("invalid-span", ((0, True), (2, False)), False),
    ("other-unseen-reachable", ((2, False),), True),
    ("both-false", ((0, False), (2, False)), True),
)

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
                    if re.match(r"^(?:def|theorem|structure|abbrev) " + re.escape(name) + r"(?=\s|:|$)", line)]
            require(len(hits) == 1, "Drift: " + name)
            positions[name] = hits[0]
        data[path] = {"sha256": sha(raw), "blob": entry["blob"], "declarations": positions}
    require(len(data) == 3, "Wrong context inventory")
    return data


def classify(observations, ready):
    if not ready:
        return "withheld"
    # Enumerate Boolean interpretations on actual cases; enforce the fiber
    # condition independently, rather than duplicating Lean's coverage test.
    fits = [r for r in product((False, True), repeat=3)
            if r[0] == r[1] and all(r[a] == b for a, b in observations)]
    return "conflict" if not fits else "identified" if len(fits) == 1 else "underdetermined"


def oracle(raw):
    lines = raw.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Wrong identification log length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(r"'Hanbali\.TaymiyyanLogic\.Bounded\." + name +
                             r"' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound|Classical\.choice)"
                             r"(?:, (?:propext|Quot\.sound|Classical\.choice))*\])", line),
                "Wrong theorem receipt: " + line)
    rows = [dict(case=case, result=classify(observations, ready),
                 sourceRef=None, disposition="withheld") for case, observations, ready in CASES]
    require(lines[-1].split(";") == [row["result"] for row in rows], "Wrong identification trace")
    return rows


def run(out, domain, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV, "Wrong Taymiyyan revision")
    for name, pin in PINS.items():
        require(blob((domain / name).read_bytes()) == pin, "Taymiyyan drift: " + name)
    report(out, "extract", {"contextOnly": context(upstream), "domainBlobs": PINS, "actualReadings": [], "mathlibCardinalityReplayed": False})
    probe = out / FILES[0]
    probe.write_bytes((ROOT / "scripts/IdentificationProbe.lean").read_bytes())
    report(out, "model", {"sourceSha256": sha(probe.read_bytes()), "syntheticRows": 13, "actualAttributions": []})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    log = out / FILES[1]
    log.write_bytes(strict(domain, "TaymiyyanLogic.lean"))
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    subprocess.run([sys.executable, "scripts/controls.py"], cwd=domain, check=True)
    raw = strict(domain, probe.resolve())
    (out / FILES[-1]).write_bytes(raw)
    rows = oracle(raw)
    report(out, "prove", {"files": {p: sha((out / p).read_bytes()) for p in FILES},
                          "scopedDomainEndpoints": 3, "identificationEndpoints": len(ENDPOINTS),
                          "syntheticRows": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"identified;", b"underdetermined;", 1),
                raw.replace(b"underdetermined;", b"identified;", 1), raw.replace(b";conflict;", b";identified;", 1),
                raw.replace(b"unseen_two_extensions", b"other", 1),
                raw.replace(b"Classical.choice", b"sorryAx", 1) if b"Classical.choice" in raw else raw.split(b"\n", 1)[1]):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered identification evidence")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 6,
                           "independence": "Fresh runner; same Lean code, independent finite enumeration of case interpretations."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "releaseAuthorized": False, "actualRulings": [], "mathlibCardinalityReplayed": False})
    packet = read(out / "worker-output/tay-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-formal-kernel:replay"},
            "Wrong Taymiyyan prerequisites")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Changed identification output")
    print("TAY-02/03: 13 withheld synthetic traces; six mutations refused; two replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
