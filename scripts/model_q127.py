"""Partial QAW-01 model and proof. Never run Lean from a downloaded artifact."""
import json
import re
import subprocess
import sys
from pathlib import Path

from extract_q127 import extract, inputs, GAPS, ROOT, TRACK, git, require, sha
from plan_alpha import evaluate, make_plan

DOMAIN = "907f76dbd4ff60bfbb357de0868d515e68a69ee8"
KERNEL = "c73899225dca4ec35b4cb03d350786a784b4dc36"
GAPS_HERE = GAPS + [
    "Empty exception inventory; synthetic profile 1. No case is classified as an exception.",
    "Only conditional reading, position preservation and withholding; not full IDA integration.",
]
NAMES = ["q127_no_catalogue", "q127_keep_positions"] + [f"trace_{i}" for i in range(9)]


def read(path):
    return json.loads(path.read_bytes())


def render(rows):
    lines = [(ROOT / "scripts/Q127Model.lean").read_text()]
    for i, row in enumerate(rows):
        f = row["facts"]
        a, u = [json.dumps(f[k]) for k in ("arising_from_sabab", "udwan_in_mubashara")]
        positions = ", ".join(f'(.{p["label"]}, "{p["attributionDigest"]}")'
                              for p in row["alternatives"])
        lines.extend([
            f'def input_{i} : Q127Row :=',
            f'  ⟨"{row["id"]}", "{row["annotationDigest"]}", {a}, {u}, [{positions}]⟩',
            f'theorem trace_{i} : q127Trace input_{i} =',
            f'    (.{row["fixtureExpected"]}, [{positions}], .pending) := by decide',
            f'#print axioms trace_{i}',
        ])
    return ("\n".join(lines) + "\n").encode()


def audit(log):
    lines = log.decode().splitlines()
    require(len(lines) == len(NAMES), "Unexpected receipt count")
    for name, line in zip(NAMES, lines):
        require(re.fullmatch(rf"'{name}' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Unexpected receipt: " + line)


def advance(out, stage, evidence, *, track=TRACK, revision=DOMAIN, limitations=GAPS_HERE):
    root = out / "worker-output"
    reports = read(out / "reports.json")
    plan = make_plan(read(ROOT / "research-tracks.json"), read(ROOT / "upstream-lock.json"))
    before = evaluate(plan, reports, root)
    job = track + ":" + stage
    require(job in before["readyJobs"], "Not ready: " + job)
    needs = next(j["requires"] for j in plan["jobs"] if j["id"] == job)
    deps = {r["jobId"]: r["receiptDigest"] for r in before["receipts"] if r["jobId"] in needs}
    rev = git(ROOT, "rev-parse", "HEAD")
    prefixes = {TRACK: "q127-", "hanbali-textual-corpus": "q127-corpus-",
                "hanbali-formal-kernel": "kernel-",
                "hanbali-juristic-ontology": "ontology-",
                "hanbali-faraid-research": "faraid-",
                "hanbali-legal-inference": "inference-",
                "hanbali-usul-al-fiqh-research": "usul-",
                "hanbali-muamalat-research": "muamalat-",
                "hanbali-hadith-ilal-research": "hadith-",
                "hanbali-tahrir-al-madhhab-research": "tahrir-",
                "taymiyyan-logic-research": "tay-"}
    name = prefixes[track] + stage + ".json"
    data = dict(jobId=job, dependencyReceipts=deps, planDigest=plan["planDigest"],
                workerRevision=rev, domainRevision=revision, kernelRevision=KERNEL,
                upstreamRevision=read(ROOT / "research-tracks.json")["upstream"]["revision"],
                limitations=limitations, releaseAuthorized=False, evidence=evidence)
    payload = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()
    (root / name).write_bytes(payload)
    reports["jobs"].append(dict(jobId=job, result="partial", revision=rev, artifact=name,
                                dependencyReceipts=deps, limitations=limitations, sha256=sha(payload)))
    packet = evaluate(plan, reports, root)
    require(not packet["releaseAuthorized"], "Unexpected release")
    for key, value in (("reports", reports), ("alpha-review-packet", packet)):
        (out / (key + ".json")).write_text(json.dumps(value, indent=2) + "\n")
    print(job, rev, sha(payload), packet["packetDigest"], flush=True)


def run(out, domain, upstream):
    require(git(domain, "rev-parse", "HEAD") == DOMAIN, "Wrong domain")
    rows = read(out / "worker-output/q127.json")["rows"]
    pinned = extract(inputs(upstream))["rows"]
    require(json.dumps(rows, sort_keys=True) == json.dumps(pinned, sort_keys=True), "Stale rows")
    source = render(pinned)
    path = out / "Q127Trace.lean"
    path.write_bytes(source)
    advance(out, "model", {"lean": source.decode(), "sha256": sha(source)})
    subprocess.run(["lake", "build", "HanbaliQawaid", "+Usul.Readings.Mubashara"],
                   cwd=domain, check=True)
    proc = subprocess.run(["lake", "env", "lean", "-DwarningAsError=true",
                                   str(path.resolve())], cwd=domain, stdout=subprocess.PIPE)
    log = proc.stdout
    (out / "trace.log").write_bytes(log)
    print(log.decode())
    proc.check_returncode()
    audit(log)
    pins = {"usul": read(ROOT / "research-tracks.json")["upstream"]["revision"],
            "hanbaliFormalKernel": KERNEL}
    for package, rev in pins.items():
        require(git(domain / ".lake/packages" / package, "rev-parse", "HEAD") == rev,
                "Wrong dependency: " + package)
    advance(out, "prove", {"sourceSha256": sha(source), "logSha256": sha(log),
                           "receipts": log.decode().splitlines(), "pins": pins})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
