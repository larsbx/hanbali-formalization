"""HB-F01/F05: direct cold replay of the shared kernel and conditional review adapter."""
import json
import re
import subprocess
import sys
from pathlib import Path

from model_q127 import KERNEL, ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-formal-kernel"
PINS = {
    "HanbaliFormalKernel.lean": "d3f868a31e6845bd3a72bbb1163a32d0f20fd2af",
    "KernelChecks.lean": "87228e8dfefc9c3afd828512c61335840c94cf8e",
    "check_axioms.py": "9b7d3a5c4047c3c431636513409474202f016851",
    "lakefile.toml": "d54a67bfbd7e627770348f6f288552931b3692b5",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5"
}
INTERFACES = {
    "IDAJudgment": ["structure Scope", "structure SourceRef", "structure Registry",
                    "structure Request", "def validate", "theorem accepted_iff"],
    "IDAAdmission": ["structure Certificate"],
    "IDADerivation": ["structure ScopeKey"],
    "IDAOmissionSemantics": ["def Exhaustive"],
}
LIMITS = [
    "Synthetic requests only. The caller fixes the catalogue, active reviewer set and registry.",
    "Catalogue covers candidate rows, not historical completeness, exception or omission coverage.",
    "Exact scope and encoded answer comparison, not scholarly interpretation or real admission.",
    "No real reviewer, authority, attestation, source binding or judgment is created.",
]
ENDPOINTS = ["ready_of_result", "exact_catalogue", "row_sound", "removed_reviewer", "stale_snapshot"]


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=KERNEL, limitations=LIMITS)


def interfaces(upstream):
    registry = read(ROOT / "research-tracks.json")
    require(git(upstream, "rev-parse", "HEAD") == registry["upstream"]["revision"], "IDA checkout drift")
    track = next(t for t in registry["tracks"] if t["repository"] == TRACK)
    result = {}
    for item in track["inputs"]:
        path = item["path"]
        raw = (upstream / path).read_bytes()
        require(blob(raw) == item["blob"], "Wrong canonical object")
        lines = raw.decode().splitlines()
        declarations = {}
        for prefix in INTERFACES[Path(path).stem]:
            hits = [i for i, line in enumerate(lines, 1) if line.startswith(prefix + " ")]
            require(len(hits) == 1, "Ambiguous interface: " + prefix)
            declarations[prefix] = hits[0]
        result[path] = dict(blob=item["blob"], sha256=sha(raw), lines=declarations)
    require({Path(p).stem for p in result} == set(INTERFACES), "Missing IDA module")
    return result


def audit(log):
    lines = log.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Review log length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(rf"'Hanbali\.CheckedReview\.{name}' (does not depend on any axioms|"
                             r"depends on axioms: \[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])",
                             line), "Bad review receipt: " + line)
    # Independent expected truth table: only the all-clear input passes.
    require(lines[-1] == "[0]", "Unexpected accepted synthetic contexts")


def strict(kernel, path):
    proc = subprocess.run(["lake", "env", "lean", "-DwarningAsError=true", str(path)],
                          cwd=kernel, stdout=subprocess.PIPE)
    print(proc.stdout.decode(), flush=True)
    proc.check_returncode()
    return proc.stdout


def run(out, kernel, upstream):
    require(git(kernel, "rev-parse", "HEAD") == KERNEL, "Wrong kernel revision")
    for name, pin in PINS.items():
        require(blob((kernel / name).read_bytes()) == pin, "Kernel input drift: " + name)
    report(out, "extract", {"interfaces": interfaces(upstream), "kernelBlobs": PINS})
    source = ROOT / "scripts/CheckedReview.lean"
    report(out, "model", {"source": source.read_text(), "sourceSha256": sha(source.read_bytes())})
    subprocess.run(["lake", "build"], cwd=kernel, check=True)
    log = strict(kernel, "HanbaliFormalKernel.lean") + strict(kernel, "KernelChecks.lean")
    (out / "kernel.log").write_bytes(log)
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str((out / "kernel.log").resolve())],
                   cwd=kernel, check=True)
    review = strict(kernel, source)
    (out / "review.log").write_bytes(review)
    audit(review)
    report(out, "prove", {"kernelLogSha256": sha(log), "reviewLogSha256": sha(review),
                          "reviewReceipts": review.decode().splitlines(), "kernelReceipts": log.decode().splitlines(),
                          "sourceSha256": sha(source.read_bytes())})


def replay(out, hashes):
    log = (out / "review.log").read_bytes()
    audit(log)
    for bad in (log + log, log.replace(b"[0]", b"[0, 1]"), log.replace(b"row_sound", b"exact_catalogue"),
                log.replace(b"propext", b"sorryAx")):
        try:
            audit(bad)
        except ValueError:
            continue
        raise ValueError("Accepted malformed review evidence")
    report(out, "replay", {"compared": hashes, "logMutations": 4, "syntheticContexts": 32,
                           "independence": "Fresh checkout and build; same Lean code, separate expected truth table."})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
