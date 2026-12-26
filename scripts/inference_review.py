"""HB-F04. Keep descriptive order separate from authority and argument acceptance."""
import re
import subprocess
import sys
from itertools import permutations
from pathlib import Path

from kernel_review import strict
from model_q127 import KERNEL, ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-legal-inference"
REV = "d0ef4a4b05db02e367e8c30abb9f5e973c991dee"
PINS = {
    "HanbaliLegalInference.lean": "c5e30c5a1873deed953c90a0d712cb0c42018643",
    "ScopedControls.lean": "5675a25f0e68b8dfac78887ac61122cb430b27b3",
    "audit_priority.py": "2a5de811b2eab622fa08dc795e7cdfca5177643b",
    "check_priority.py": "ef14e0a6e70ccfef8378c2634bd11615737aba0a",
    "generate_priority_replay.py": "b61c57193eb450a0012767f0806897ac0855acae",
    "lakefile.toml": "99b3ca28bc1a57aa65b97836a31b9ad0d71e0775",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
    "priority_oracle.py": "a39bd989623452b35101cc1d49fa05ad43b5f6a3",
    "tests/test_audit_priority.py": "4fd3296b061a4faf648008971661b2b115f67e78",
    "tests/test_priority.py": "8798c45c5eaa2195774fc7bce83f1166aca8bb0f",
    "tests/test_priority_oracle.py": "be2fe97e814dad29d3ead83bb6bf238db967fda5"
}
GENERATED = "b179a0827eaea22d54b8d0407ccca13b71b84f6a6fcd3e55707a414bfe1a4c02"
LIMITS = [
    "Synthetic carrier and fixture evidence only. No real precedence edge or historical completeness.",
    "Agreement assumes two successes and permutations of identifiers and pairs, not source equivalence.",
    "No transfer from graph order to tarjih, argument acceptance, or actual IDA admission.",
    "No reading authenticated; no real question answered, registry changed or reviewer authorized.",
]
CONTEXT = {
    "FiniteGrounded": ("grounded_fixed", "grounded_least"),
    "Tarjih": ("Tier", "Murajjih"),
    "Taarud": ("resolve", "resolve_tawaqquf_iff"),
    "IDAAdmission": ("Certificate", "Certificate.Authorized"),
}
FILES = ("PriorityReplay.lean", "PriorityProbe.lean", "priority.log", "priority-probe.log")
CASES = ("chain", "edge-permutation", "rerank", "fork", "antichain", "missing-transitive",
         "cycle", "omitted", "duplicate", "stale-coverage", "unknown-loser", "contested",
         "foreign-policy", "invalid-rank")


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=REV, limitations=LIMITS)


def context(upstream):
    registry = read(ROOT / "research-tracks.json")
    require(git(upstream, "rev-parse", "HEAD") == registry["upstream"]["revision"], "Wrong IDA")
    track = next(t for t in registry["tracks"] if t["repository"] == TRACK)
    result = {}
    for item in track["inputs"]:
        path = item["path"]
        raw = (upstream / path).read_bytes()
        require(blob(raw) == item["blob"], "Wrong upstream blob: " + path)
        lines = raw.decode().splitlines()
        refs = {}
        for name in CONTEXT[Path(path).stem]:
            hits = [i for i, line in enumerate(lines, 1)
                    if re.match(r"^(?:def|theorem|structure|inductive) " + re.escape(name) + r"(?=\s|:|$)", line)]
            require(len(hits) == 1, "Ambiguous declaration: " + name)
            refs[name] = hits[0]
        result[path] = {"blob": item["blob"], "sha256": sha(raw), "lines": refs}
    require(len(result) == 4, "Wrong inference context")
    return result


def expected():
    # Independent of the domain graph oracle. Rank is never a tie breaker.
    for order in permutations((2, 7, 9)):
        fork = ",".join(str(x) for x in order if x != 9)
        all_ids = ",".join(map(str, order))
        outcomes = ["u:7"] * 3 + ["i:" + fork, "i:" + all_ids, "malformed", "cycle",
                                 "incomplete", "malformed", "incomplete", "withheld",
                                 "withheld", "scope", "malformed"]
        for case, outcome in zip(CASES, outcomes, strict=True):
            yield dict(order=list(order), case=case, structuralResult=outcome,
                       disposition="withheld", sourceRef=None)


def oracle(log):
    lines = log.decode().splitlines()
    require(len(lines) == 3 and lines[0] ==
            '"scoped-priority-replay: 30 synthetic scope, evidence, receipt, omission and graph controls"',
            "Priority marker or length")
    require(re.fullmatch(r"'Hanbali\.LegalInference\.scoped_unique_agreement' "
                         r"(does not depend on any axioms|depends on axioms: "
                         r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", lines[1]),
            "Unexpected scoped agreement receipt")
    rows = list(expected())
    require(lines[2].split(";") == [r["structuralResult"] for r in rows], "Wrong priority trace")
    return rows


def run(out, domain, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV, "Wrong inference revision")
    for path, pin in PINS.items():
        require(blob((domain / path).read_bytes()) == pin, "Inference drift: " + path)
    report(out, "extract", {"contextOnly": context(upstream), "domain": PINS, "actualEdges": []})
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                   cwd=domain, check=True)
    native, probe, log, probe_log = [out / f for f in FILES]
    subprocess.run([sys.executable, "generate_priority_replay.py", "--out", str(native.resolve())],
                   cwd=domain, check=True)
    require(sha(native.read_bytes()) == GENERATED, "Unexpected graph fixture bytes")
    probe.write_bytes(b"import HanbaliLegalInference\n" + (domain / "ScopedControls.lean").read_bytes()
                      + b"\n" + (ROOT / "scripts/PriorityProbe.lean").read_bytes())
    report(out, "model", {"nativeSha256": GENERATED, "probeSha256": sha(probe.read_bytes()),
                          "syntheticCases": CASES, "enumerations": 6})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    log.write_bytes(strict(domain, native.resolve()))
    subprocess.run([sys.executable, "audit_priority.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    require(git(domain / ".lake/packages/hanbaliFormalKernel", "rev-parse", "HEAD") == KERNEL,
            "Shared kernel mismatch")
    probe_log.write_bytes(strict(domain, probe.resolve()))
    rows = oracle(probe_log.read_bytes())
    report(out, "prove", {"sha256": {f: sha((out / f).read_bytes()) for f in FILES},
                          "domainReceipts": log.read_text().splitlines(),
                          "agreementReceipt": probe_log.read_text().splitlines()[1],
                          "syntheticTraces": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"u:7", b"u:2", 1), raw.replace(b"i:2,7", b"u:7", 1),
                raw.replace(b"cycle", b"incomplete", 1), raw.replace(b"withheld", b"u:7", 1),
                raw.replace(b"scope", b"other", 1), raw.replace(b"scoped_unique_agreement", b"other")):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered inference trace")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 7,
                           "scope": "Fresh runner, same generator; separate finite trace expectations."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "judgments": [], "releaseAuthorized": False})
    packet = read(out / "worker-output/inference-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-formal-kernel:replay"},
            "Wrong inference dependencies")
    require(packet["evidence"]["rows"] == list(expected()) and packet["releaseAuthorized"] is False,
            "Changed inference outputs")
    print("HB-F04: 84 withheld scoped traces, 7 mutations refused, two replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
