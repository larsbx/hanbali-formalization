"""HB-F02 Q127 projection. Both runners compile their own inputs from pinned objects."""
import json
import re
import subprocess
import sys
from pathlib import Path

from model_q127 import DOMAIN, KERNEL, ROOT, advance, git, read, require, sha
from plan_alpha import digest
from witness_q127 import LIMITS, blob

TRACK = "hanbali-textual-corpus"
REV = "f6a49d96831903d93565dd9895d2079e92872bbe"
PROOFS = {
    "CorpusBoundProof.lean": "390dc4ad8e1465e5c8fdc1480859de75f3351f26",
    "SyntheticCorpusControls.lean": "bc83cb899c5cfc4e271c1cdeb43551c4eab88e56",
}
FROZEN = "cfd3ea92c230e955dc22855fe7bf3b4ab0f2bacf1014012b832f73f8317261a5"
GAPS = LIMITS + [
    "Python checks bytes, segmentation and digests; Lean checks metadata and conditional projection.",
    "No numeric bindings or actual attestations. No eligibility, authenticity or legal conclusion.",
    "Scoped Q127 excerpt replay only; same generator on both runners.",
]
BASE = ["project_iff", "project_binding_member", "project_wellFormed", "project_exact_interval",
        "no_numeric_binding", "invalid_receipt_no_projection", "invalid_bindings_no_projection",
        "changed_anchor_no_projection"]
LOCAL = ["pinned_iff", "pinned_sound", "unreviewed_withheld", "no_substitution"]
NAMES = ["Hanbali.CorpusBound." + n for n in BASE + ["Q127." + n for n in LOCAL]]
MARKER = '"corpus-bound-synthetic: 15 exact binding, offset and ambiguity controls"'
END = '"Q127: 10 valid receipts, 10 unbound and 10 unreviewed refusals"'


def report(out, stage, evidence):
    advance(out, stage, evidence, track=TRACK, revision=REV, limitations=GAPS)


def check_inputs(expected, actual, packet):
    require(digest(expected) == FROZEN and digest(actual) == FROZEN, "Witness receipt drift")
    anchors = [packet["parent"], *packet["rows"]]
    require(len(anchors) == 10 and packet["releaseAuthorized"] is False and
            all(r["disposition"] == "withheld" for r in packet["rows"]), "Scope drift")
    for anchor, row in zip(anchors, actual["ranges"], strict=True):
        require(all(anchor[k] == row[k] for k in ("id", "locator", "lineSha256")), "Foreign anchor")


def render(corpus, expected, actual, packet):
    # Check immutable digests before interpolating any data into Lean syntax.
    check_inputs(expected, actual, packet)
    lines = []
    for name, pin in PROOFS.items():
        raw = (corpus / name).read_bytes()
        require(blob(raw) == pin, "Corpus module drift: " + name)
        lines.append(raw.decode())
    lines.append((ROOT / "scripts/Q127Projection.lean").read_text())
    lines.append("namespace Hanbali.CorpusBound.Q127")

    def q(value):
        return json.dumps(value, ensure_ascii=False)

    def octets(value):
        return str(list(bytes.fromhex(value)))

    def fields(*values):
        return "⟨" + ", ".join(values) + "⟩"

    p = expected["provider"]
    lines.append("def locked : WitnessLock := " + fields(
        q(expected["work"]), q(p["witness"]), q(expected["edition"]),
        str(p["bytes"]), octets(p["sha256"])))
    for i in range(10):
        for prefix, evidence in (("expected", expected), ("seen", actual)):
            row = evidence["ranges"][i]
            provider = evidence["provider"]
            normalized = octets(row["excerptSha256"])
            anchor = fields(q(evidence["work"]), q(provider["witness"]), q(evidence["edition"]),
                            q(row["id"]), q(row["locator"]), normalized)
            receipt = fields(anchor, str(provider["bytes"]), octets(provider["sha256"]),
                             str(row["startByte"]), str(row["endByteExclusive"]),
                             octets(row["rawSha256"]), normalized)
            lines.append(f"def {prefix}{i} : Receipt := " + receipt)
        lines.extend([
            f"#guard decide (expected{i} = seen{i})",
            f"#guard decide (Valid locked expected{i}.anchor seen{i})",
            f"#guard decide (project locked expected{i}.anchor seen{i} [] = none)",
            f"#guard decide (projectPinned locked expected{i} seen{i} .unreviewed [] = none)",
        ])
    lines.extend(["#eval " + END, "end Hanbali.CorpusBound.Q127", ""])
    return "\n".join(lines).encode()


def audit(log):
    lines = log.decode().splitlines()
    require(len(lines) == len(NAMES) + 2 and lines[8] == MARKER and lines[-1] == END,
            "Missing controls or unexpected output")
    for name, line in zip(NAMES, lines[:8] + lines[9:-1], strict=True):
        require(re.fullmatch(rf"'{re.escape(name)}' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Bad corpus proof receipt: " + line)


def run(out, domain, corpus):
    require(git(corpus, "rev-parse", "HEAD") == REV and git(domain, "rev-parse", "HEAD") == DOMAIN,
            "Checkout drift")
    pins = {"hanbaliFormalKernel": KERNEL, "usul": read(ROOT / "research-tracks.json")["upstream"]["revision"]}
    for package, rev in pins.items():
        require(git(domain / ".lake/packages" / package, "rev-parse", "HEAD") == rev, "Dependency drift")
    packet = read(out / "worker-output/q127.json")
    witness = (out / "worker-output/q127-witness.json").read_bytes()
    require(sha(witness) == packet["witnessArtifactSha256"], "Wrong corpus artifact")
    source = render(corpus, read(ROOT / "evidence/q127-witness.json"), json.loads(witness)["evidence"], packet)
    path = out / "Q127Corpus.lean"
    path.write_bytes(source)
    report(out, "model", {"sourceSha256": sha(source), "source": path.name, "proofBlobs": PROOFS,
                          "rangeDigest": FROZEN, "numericBindings": [], "environment": DOMAIN})
    proc = subprocess.run(["lake", "env", "lean", "-DwarningAsError=true", str(path.resolve())],
                          cwd=domain, stdout=subprocess.PIPE)
    log = proc.stdout
    (out / "corpus.log").write_bytes(log)
    print(log.decode())
    proc.check_returncode()
    audit(log)
    report(out, "prove", {"sourceSha256": sha(source), "logSha256": sha(log), "pins": pins,
                          "receipts": log.decode().splitlines()})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
