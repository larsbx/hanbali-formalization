"""QAW-01: join existing candidate annotations, never infer additional cases."""
import hashlib
import json
import sys
from pathlib import Path

import witness_q127
from acquire_seed_inputs import acquire
from check_research_tracks import ROOT, git, require
from plan_alpha import digest, evaluate, make_plan

TRACK = "hanbali-qawaid-research"
WORK = "ibn_rajab.taqrir_qawaid"
WITNESS = "openiti-rajab-shamela21730"
Q = WORK + ".openiti_rajab_shamela21730.q127"
LOC = "src:" + WITNESS + "/v01:p284#q127"
INDEX = "corpus/worklists/rajab_m8.json"
CASES = "corpus/takhrij/rajab_m8_q127_furu.json"
RECORDS = f"corpus/records/{WITNESS}.jsonl"
LEAN = "formal/lean/Usul/Readings/Mubashara.lean"
PINS = {INDEX: "445026f15bdcee81baf0ab2705f662149324d609",
        CASES: "094cd3bc29460971f936f534e2429e617964cd96",
        RECORDS: "b599ebdb37efc8383295c189569188b6026b33ef",
        LEAN: "10c1858e2ed6e9398ccc54792c58de1225634595"}
GAPS = [
    "Only M8 q127, nine far records, not nine proven exceptions or an exhaustive catalogue.",
    "Locked digital excerpt bounds only; no edition authentication, interpretation review or SourceRef.",
    "Facts, classifications and attributions unreviewed. Four disputes retained; no adjudication.",
    "Only the two-factor reading; cause alone without direct act and other maxims excluded.",
    "No inference of validity, authority, school position or legal judgment. M16/ACT admission not attempted.",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs(root):
    data = {path: (root / path).read_bytes() for path in PINS}
    for path, raw in data.items():
        blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        require(blob == PINS[path], f"Unexpected object: {path}")
    index = json.loads(data[INDEX])
    for path in (CASES, RECORDS):
        require(sha(data[path]) == index["input_sha256"][path[7:]], "Stale worklist")
    return data


def join(index, suite, records):
    require(index["source"]["witness"] == WITNESS and index["status"] == "candidate"
            and suite["suite"] == "m8_rajab_q127" and suite["status"] == "candidate", "Scope")
    matches = [x for x in index["qawaid"] if x["number"] == 127 or x["qaida"] == Q]
    require(len(matches) == 1, "Ambiguous worklist")
    q = matches[0]
    require(q["qaida"] == Q and q["number"] == 127 and q["locator"] == LOC
            and q["segmented_furu"] == q["annotated_furu"] == 9 and not q["pending_furu"]
            and q["home_encoders"] == ["mubashara_tasabbub"], "Inventory")
    ids = [Q + f".f{i:03d}" for i in range(9)]
    selected = {}
    for line in records.splitlines():
        r = json.loads(line)
        key = r["id"]
        if key != Q and not key.startswith(Q + ".") and r.get("qaida") != Q:
            continue
        require(key not in selected and key in [Q] + ids and r["work"] == WORK
                and r["witness"] == WITNESS and r["status"] == "candidate"
                and r["locator"] == LOC + key[len(Q):], "Record identity")
        if key == Q:
            require(r["record_type"] == "qaida" and r["furu_count"] == 9, "Parent")
        else:
            require(r["record_type"] == "far" and r["qaida"] == Q, "Foreign parent")
        selected[key] = {"id": key, "locator": r["locator"], "lineSha256": sha(line)}
    require(set(selected) == {Q, *ids} and [x["far"] for x in suite["cases"]] == ids,
            "Missing, reordered or surplus case")
    rows = []
    for case in suite["cases"]:
        facts = case["facts"]
        require(case["encoder"] == "mubashara_tasabbub"
                and set(facts) == {"arising_from_sabab", "udwan_in_mubashara"}
                and all(type(v) is bool for v in facts.values()), "Fact schema")
        alternatives = case.get("positions", [])
        disputed = case["class"] == "genuine_ikhtilaf"
        labels = [x["ruling"] for x in alternatives]
        require(case["expected"] in ("sabab", "shared", "mubashir") and
                ((disputed and len(set(labels)) >= 2 and case["expected"] in labels)
                 or (case["class"] == "derivable" and not alternatives)), "Reading")
        rows.append({**selected[case["far"]], "facts": facts, "annotation": case["class"],
                     "fixtureExpected": case["expected"], "annotationDigest": digest(case),
                     "alternatives": [{"label": x["ruling"], "attributionDigest": digest(x["who"])}
                                      for x in alternatives], "disposition": "withheld"})
    return {"witnessMetadata": index["source"], "parent": selected[Q], "rows": rows,
            "sourceCorrespondence": "unreviewed", "releaseAuthorized": False}


def extract(data):
    return join(json.loads(data[INDEX]), json.loads(data[CASES]), data[RECORDS])


def render(result):
    lines = ["import Usul.Readings.Mubashara", "open Usul.Readings.Mubashara"]
    for row in result["rows"]:
        f = row["facts"]
        a, u = (json.dumps(f[k]) for k in ("arising_from_sabab", "udwan_in_mubashara"))
        lines.append("-- " + row["id"])
        name = "q127_" + row["id"].split(".")[-1]
        lines.append(f"theorem {name} : damanOn {a} {u} = .{row['fixtureExpected']} := by decide")
        lines.append("#print axioms " + name)
    return "\n".join(lines) + "\n"


def corpus_report(packet, registry, rev, evidence, root):
    job = "hanbali-textual-corpus:extract"
    require(job in packet["readyJobs"], "Corpus extraction not ready")
    dep = next(r for r in packet["receipts"] if r["jobId"] == "hanbali-textual-corpus:acquire")
    deps = {dep["jobId"]: dep["receiptDigest"]}
    artifact = dict(jobId=job, dependencyReceipts=deps, planDigest=packet["planDigest"],
                    workerRevision=rev, upstreamRevision=registry["upstream"]["revision"],
                    evidence=evidence, limitations=witness_q127.LIMITS, releaseAuthorized=False)
    payload = (json.dumps(artifact, indent=2, sort_keys=True) + "\n").encode()
    name = "q127-witness.json"
    (root / name).write_bytes(payload)
    print(job, rev, sha(payload), digest(evidence))
    return dict(jobId=job, result="partial", revision=rev, artifact=name, sha256=sha(payload),
                dependencyReceipts=deps, limitations=witness_q127.LIMITS)


def run(checkout, out, witness):
    registry = json.loads((ROOT / "research-tracks.json").read_bytes())
    lock = json.loads((ROOT / "upstream-lock.json").read_bytes())
    plan = make_plan(registry, lock)
    rev = git(ROOT, "rev-parse", "HEAD")
    packet = acquire(registry, lock, checkout, rev, out)
    dep = next(r for r in packet["receipts"] if r["jobId"] == TRACK + ":acquire")
    data = inputs(checkout)
    for path, blob in PINS.items():
        require(git(checkout, "rev-parse", "HEAD:" + path) == blob, "Checkout mismatch")
    result = extract(data)
    evidence = witness_q127.replay(checkout, witness.read_bytes(), result)
    corpus = corpus_report(packet, registry, rev, evidence, out / "worker-output")
    result["witnessArtifactSha256"] = corpus["sha256"]
    source = render(result).encode()
    (out / "Q127.lean").write_bytes(source)
    job = TRACK + ":extract"
    deps = {dep["jobId"]: dep["receiptDigest"]}
    artifact = dict(result, jobId=job, planDigest=plan["planDigest"], workerRevision=rev,
                    upstreamRevision=registry["upstream"]["revision"], dependencyReceipts=deps,
                    objects={p: {"blob": PINS[p], "sha256": sha(v)} for p,v in data.items()},
                    leanInputSha256=sha(source), limitations=GAPS)
    payload = (json.dumps(artifact, indent=2, sort_keys=True) + "\n").encode()
    root = out / "worker-output"
    (root / "q127.json").write_bytes(payload)
    reports = json.loads((out / "reports.json").read_bytes())
    reports["jobs"].append(corpus)
    reports["jobs"].append(dict(jobId=job, result="partial", revision=rev,
                                artifact="q127.json", sha256=sha(payload),
                                dependencyReceipts=deps, limitations=GAPS))
    updated = evaluate(plan, reports, root)
    require(TRACK + ":model" in updated["readyJobs"] and "hanbali-textual-corpus:model" in updated["readyJobs"]
            and not updated["releaseAuthorized"], "Plan")
    for name, obj in (("reports", reports), ("alpha-review-packet", updated)):
        (out / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n")
    print("partial QAW-01 extraction", rev, sha(payload), updated["packetDigest"])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
