"""HIL-01: report-, narrator- and passage-bound synthetic chain scores."""
import re
import subprocess
import sys
from pathlib import Path

from kernel_review import strict
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-hadith-ilal-research"
REV = "5556673d166c1db273393b72df662ea0f016fe62"
PINS = {
    "HanbaliHadithIlal.lean": "37da2d216e5ff30c0275a8a2e3dd03aa1d991baf",
    "check_axioms.py": "65a880e4a2b898ae822ef47e03cd674eecae80a0",
    "lakefile.toml": "15260e9b06b2736062569e217d06ad571e0082fb",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
    "scripts/controls.py": "92fcfa734df9a1d24953d0305b2f7c0c116821ab"
}
CONTEXT = {
    "Isnad": ("Link", "Isnad.verdict"),
    "Turuq": ("supports", "not_liftable_of_one_madar"),
    "ClassicalCriteria": ("RouteFindings", "intrinsic_none_of_unreviewed_defect"),
}
LIMITS = [
    "Synthetic IDs, byte ranges and attestation labels. No actual narrator or report identification.",
    "Conditional upstream score, not a historical grade or an intrinsic authenticity claim.",
    "First narrator is a fixture pivot; deduplication does not prove independence or absence of hidden defects.",
    "No direct primary passage replay, complete registry, chronology proof or authority.",
]
FILES = ("WitnessBindingProbe.lean", "hadith.log", "hadith-probe.log")
ENDPOINTS = ("score_requires_binding", "score_binds_each_edge", "unresolved_defect_withheld")
CASES = ("matched", "same-name-swapped", "duplicate-narrator", "wrong-witness-narrator",
         "contested", "unreviewed-tail", "empty", "other-passage", "other-report",
         "edge-order", "missing-edge", "hidden-defect-unknown", "defect-refuted",
         "invalid-witness-range", "unwitnessed-link-value")
PIVOTS = (
    ("shared-pivot", [(1, "scored"), (1, "scored")]),
    ("distinct-pivot", [(1, "scored"), (4, "scored")]),
    ("withheld-route", [(1, "scored"), (4, "withheld")]),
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
                    if re.match(r"^(?:def|theorem|structure) " + re.escape(name) + r"(?=\s|:|$)", line)]
            require(len(hits) == 1, "Drift: " + name)
            positions[name] = hits[0]
        data[path] = {"sha256": sha(raw), "blob": entry["blob"], "declarations": positions}
    require(len(data) == 3, "Wrong context inventory")
    return data


def oracle(raw):
    lines = raw.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Wrong hadith log length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(r"'Hanbali\.HadithIlal\.WitnessBinding\." + name +
                             r"' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Wrong theorem receipt: " + line)
    rows = [dict(case=case, result="scored" if case == "matched" else "withheld",
                 sourceRef=None, disposition="withheld") for case in CASES]
    rows.extend(dict(case=case, result=str(len({pivot for pivot, status in inputs if status == "scored"})),
                     sourceRef=None, disposition="withheld") for case, inputs in PIVOTS)
    require(lines[-1].split(";") == [row["result"] for row in rows], "Wrong witness trace")
    return rows


def run(out, domain, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV, "Wrong hadith revision")
    for name, pin in PINS.items():
        require(blob((domain / name).read_bytes()) == pin, "Hadith drift: " + name)
    report(out, "extract", {"contextOnly": context(upstream), "domainBlobs": PINS, "actualReadings": [], "actualWitnesses": []})
    probe = out / FILES[0]
    probe.write_bytes((ROOT / "scripts/WitnessBindingProbe.lean").read_bytes())
    report(out, "model", {"sourceSha256": sha(probe.read_bytes()), "syntheticRows": 18, "historicalIdentity": "not established"})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    log = out / FILES[1]
    log.write_bytes(strict(domain, "HanbaliHadithIlal.lean"))
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    subprocess.run([sys.executable, "scripts/controls.py"], cwd=domain, check=True)
    raw = strict(domain, probe.resolve())
    (out / FILES[-1]).write_bytes(raw)
    rows = oracle(raw)
    report(out, "prove", {"files": {p: sha((out / p).read_bytes()) for p in FILES},
                          "scopedDomainEndpoints": 4, "bindingEndpoints": len(ENDPOINTS),
                          "syntheticRows": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"scored;", b"withheld;", 1),
                raw.replace(b"withheld;", b"scored;", 1), raw.replace(b";1;2;1", b";2;2;1"),
                raw.replace(b"score_requires_binding", b"other", 1),
                raw.replace(b"propext", b"sorryAx", 1) if b"propext" in raw else raw.split(b"\n", 1)[1]):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered hadith evidence")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 6,
                           "independence": "Fresh runner; same Lean code, independent pivot deduplication and explicit expected rejection table."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "releaseAuthorized": False, "actualGrades": []})
    packet = read(out / "worker-output/hadith-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-textual-corpus:replay",
                                                "hanbali-juristic-ontology:replay"},
            "Wrong hadith prerequisites")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Changed hadith output")
    print("HIL-01: 18 withheld synthetic traces; six mutations refused; three replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
