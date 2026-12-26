"""Partial FAR-01 replay: upstream context is not evidence for a share rule."""
import subprocess
import sys
from pathlib import Path

from kernel_review import strict
from model_q127 import KERNEL, ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-faraid-research"
REV = "c4ec91db935c46c219262e26907dbec11b587afe"
DOMAIN_KERNEL = "e3ab076964f3ce3f98ce5a7fe93c9cf5b276e09e"
PINS = {
    "HanbaliFaraid.lean": "68a375ddda9c54b0f52e4e6112cf4edee7c74d51",
    "check_axioms.py": "96e52bf9d21a11d21536a8b90ede9464d2cf9f7d",
    "estate_controls.py": "a8d2f02117618ea057b258a21d7cc1b93bfc86c5",
    "lakefile.toml": "95c09c7efb64986310825a6a80b3cfebd9e0e906",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
}
AXIOMS = "b931f5561e1f94a4a5370d3ea4bf42009d0fd5198793fbdb755845fa7e7dbcac"
CONTROLS = "c45b50b921ba77756c3bd6b790afec06b34966f5f46c8acd58674abd09ce29ec"
LIMITS = [
    "Synthetic proposals only. Title, deductions, selection, rule identifiers and clearance are inputs.",
    "No authenticated al-Burhaniyya or al-Adhb al-Faid edition or fixed-share passage.",
    "IDA references are context only; no estate evidence or rule follows from Q127.",
    "No conflict detection, priority, blocker derivation, redistribution, rounding or legal judgment.",
    "Two kernel builds compared on finite probes, not a general equivalence theorem.",
]
CASES = ("exact", "reversed", "liability-change", "zero", "negative", "unknown-title",
         "disputed-deductions", "over", "under", "duplicate", "unknown-role", "blocked",
         "missing-rule", "zero-weight", "incomplete", "conflict", "unresolved")
FILES = ("EstateProbe.lean", "CombinedEstate.lean", "EstateControls.lean",
         "estate-axioms.log", "estate-domain.log", "estate-coordinator.log")


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=REV, limitations=LIMITS)


def oracle(raw):
    # Literal expected common-denominator numerators: 17*(2,3), then 16*(2,3).
    expected = ["5:31=34,11=51", "5:11=51,31=34", "5:31=32,11=48"] + ["none"] * 14
    require(raw == (";".join(expected) + "\n").encode(), "Wrong estate probe outputs")
    return [{"case": name, "syntheticTrace": value, "disposition": "withheld", "sourceRef": None}
            for name, value in zip(CASES, raw.decode().strip().split(";"), strict=True)]


def run(out, domain, kernel, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV and
            git(kernel, "rev-parse", "HEAD") == KERNEL, "Wrong estate or kernel revision")
    for path, pin in PINS.items():
        require(blob((domain / path).read_bytes()) == pin, "Wrong estate blob: " + path)
    registry = read(ROOT / "research-tracks.json")
    require(git(upstream, "rev-parse", "HEAD") == registry["upstream"]["revision"], "Wrong IDA")
    track = next(t for t in registry["tracks"] if t["repository"] == TRACK)
    context = {}
    for item in track["inputs"]:
        raw = (upstream / item["path"]).read_bytes()
        require(blob(raw) == item["blob"], "Wrong IDA context")
        context[item["path"]] = {"sha256": sha(raw), "blob": item["blob"],
                                 "declarations": [line.split()[1] for line in raw.decode().splitlines()
                                                  if line.startswith(("def ", "theorem ", "structure "))]}
    report(out, "extract", {"contextOnly": context, "shareRuleBindings": [], "domainBlobs": PINS})
    probes = (ROOT / "scripts/EstateProbe.lean").read_bytes()
    native = out / "EstateProbe.lean"
    native.write_bytes(b"import HanbaliFaraid\n" + probes)
    combined = out / "CombinedEstate.lean"
    combined.write_bytes((domain / "HanbaliFaraid.lean").read_bytes() + b"\n" + probes)
    report(out, "model", {"cases": CASES, "probeSha256": sha(probes),
                          "domainKernel": DOMAIN_KERNEL, "coordinatorKernel": KERNEL})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    proof = strict(domain, "HanbaliFaraid.lean")
    log = out / "estate-axioms.log"
    log.write_bytes(proof)
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    require(sha(proof) == AXIOMS, "Changed 13-endpoint receipt")
    require(git(domain / ".lake/packages/hanbaliFormalKernel", "rev-parse", "HEAD") == DOMAIN_KERNEL,
            "Wrong domain kernel")
    subprocess.run([sys.executable, "estate_controls.py"], cwd=domain, check=True)
    controls = (domain / "EstateControls.lean").read_bytes()
    require(sha(controls) == CONTROLS, "Changed Fraction comparisons")
    (out / "EstateControls.lean").write_bytes(controls)
    strict(domain, "EstateControls.lean")
    first = strict(domain, native.resolve())
    second = strict(kernel, combined.resolve())
    (out / "estate-domain.log").write_bytes(first)
    (out / "estate-coordinator.log").write_bytes(second)
    require(second == proof + first, "Kernel replay or proof footprint differs")
    oracle(first)
    report(out, "prove", {"artifacts": {p: sha((out / p).read_bytes()) for p in FILES},
                          "fractionControls": 120, "scopedEndpoints": 13, "domainKernel": DOMAIN_KERNEL})


def replay(out, hashes):
    raw = (out / "estate-domain.log").read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"31=34", b"31=35"), raw.replace(b"11=51", b"31=51"),
                raw.replace(b"none", b"5:31=85", 1), raw.replace(b"5:", b"6:", 1)):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered estate output")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "traceMutations": 5,
                           "scope": "Fresh runner, same source; independent literal finite oracle."})
    report(out, "integrate", {"rows": rows, "domainKernel": DOMAIN_KERNEL, "actualClaims": [],
                              "sourceCorrespondence": "unreviewed", "releaseAuthorized": False})
    packet = read(out / "worker-output/faraid-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-formal-kernel:replay",
            "hanbali-textual-corpus:replay"}, "Missing FAR-01 prerequisite")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Estate output drift")
    print("FAR-01: 17 withheld synthetic traces, 5 mutations refused, 3 replay dependencies")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
