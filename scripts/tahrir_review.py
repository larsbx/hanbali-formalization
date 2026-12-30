"""TAH-01/02: exact witness intake and conditional scoped precedence."""
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from kernel_review import strict
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-tahrir-al-madhhab-research"
REV = "9fae0e99a9800e27fb7c36325a187bd9c0141fac"
INFERENCE = "d0ef4a4b05db02e367e8c30abb9f5e973c991dee"
PINS = {
    "HanbaliTahrir.lean": "922ffbfa39c7d243adeb3d8011ddc356e466741e",
    "check_axioms.py": "13128dbdc5a79f63ff764d03ee0b213125eb8a16",
    "lakefile.toml": "3874e84e4a14220c73063f21912579c7b9ac7a3c",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
    "scripts/controls.py": "dd75a0d0a5fc9e49e91abc75c2896fa8190386cd"
}
CONTEXT = {
    "Reconcile": ("prevail", "prevail_mem"),
    "Tarjih": ("Tier", "Murajjih"),
    "Taarud": ("resolve", "resolve_tawaqquf_iff"),
}
LIMITS = [
    "Edition metadata and digital byte identity only; no issue-level passages extracted.",
    "Synthetic positions, holders, riwaya/wajh, coverage and precedence; no actual attestations.",
    "Comparison is conditional on the supplied scoped relation. Descriptive labels are not votes.",
    "No general madhhab policy, legal tarjih, judgment, authority, or actual admission.",
]
FILES = ("TahrirProbe.lean", "tahrir.log", "tahrir-probe.log")
ENDPOINTS = ("copied_row_invariant", "unique_requires_bound_inputs", "bound_comparison")
CASES = ("baseline", "duplicate-row", "copy-edition", "reverse-carrier", "equal-label",
         "incomparable", "cycle", "duplicate-edge", "unreviewed-edge", "wrong-policy",
         "wrong-edge-profile", "foreign-issue", "wrong-row-profile", "missing-position",
         "contested", "missing-edition", "invalid-span", "incomplete", "invalid-rank", "equal-tie")
WITNESSES = {
    "mardawi.insaf": "openiti-insaf-shamela21609",
    "hajjawi.iqna": "openiti-hajjawi-iqna-shamela7360",
    "ibn_najjar.muntaha": "openiti-ibnnajjar-muntaha-sham19y13664",
}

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
                    if re.match(r"^(?:def|theorem|structure|inductive) " + re.escape(name) + r"(?=\s|:|$)", line)]
            require(len(hits) == 1, "Drift: " + name)
            positions[name] = hits[0]
        data[path] = {"sha256": sha(raw), "blob": entry["blob"], "declarations": positions}
    require(len(data) == 3, "Wrong context inventory")
    return data


def witness_inventory(upstream):
    registry, lock = [upstream / "corpus" / n for n in ("registry.json", "lock.json")]
    require(blob(registry.read_bytes()) == "3fbc26479d52d7c7b3663fbd0e03e0db1201c767", "Registry drift")
    require(blob(lock.read_bytes()) == "c0d8b4bc66303d2523c00e46df217284683023a7", "Lock drift")
    works = read(registry)["works"]
    locked = read(lock)["witnesses"]
    inventory = []
    for work_id, witness_id in WITNESSES.items():
        work, = [w for w in works if w["id"] == work_id]
        require(work["rights"] == "public_domain_text", "Unexpected rights")
        info, = [w for w in work["witnesses"] if w["id"] == witness_id]
        row = locked[witness_id]
        url = "https://raw.githubusercontent.com/OpenITI/{repo}/{commit}/{path}".format(**info)
        require(url == row["url"] and row["witness"] == witness_id, "Wrong witness origin")
        size = row["bytes"]
        require(type(size) is int and 0 < size <= 12_000_000, "Witness size bound")
        with urllib.request.urlopen(url, timeout=60) as response:
            require(response.geturl() == url, "Witness redirect")
            raw = response.read(size + 1)
        digest = sha(raw)
        require(len(raw) == size and digest == row["sha256"], "Witness bytes differ: " + witness_id)
        inventory.append(dict(workId=work_id, witnessId=witness_id, edition=info["edition"],
                              bytes=size, sha256=digest, revision=info["commit"], url=url,
                              passages=[], interpretation="unreviewed"))
        print("TAH witness", witness_id, size, digest, flush=True)
    return inventory


def oracle(raw):
    lines = raw.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Wrong tahrir log length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(r"'Hanbali\.Tahrir\.Provisional\." + name +
                             r"' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Wrong theorem receipt: " + line)
    # For these fixtures, only the witnessed edge 31 > 32 removes an
    # undominated ID. Occurrence counts and equal labels never vote.
    clear = [p for p in [31, 32] if p not in {32}]
    key = {"baseline": f"u:{clear[0]}", "duplicate-row": f"u:{clear[0]}",
           "copy-edition": f"u:{clear[0]}", "reverse-carrier": f"u:{clear[0]}",
           "equal-label": f"u:{clear[0]}", "incomparable": "i:31,32", "cycle": "cycle",
           "duplicate-edge": "malformed", "invalid-rank": "malformed", "equal-tie": "i:31,32"}
    rows = [dict(case=case, result=key.get(case, "withheld"),
                 sourceRef=None, disposition="withheld") for case in CASES]
    require(lines[-1].split(";") == [row["result"] for row in rows], "Wrong tahrir trace")
    return rows


def run(out, domain, inference, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV, "Wrong tahrir revision")
    for name, pin in PINS.items():
        require(blob((domain / name).read_bytes()) == pin, "Tahrir drift: " + name)
    report(out, "extract", {"contextOnly": context(upstream), "domainBlobs": PINS, "actualReadings": [],
                           "digitalWitnesses": witness_inventory(upstream)})
    probe = out / FILES[0]
    probe.write_bytes((ROOT / "scripts/TahrirProbe.lean").read_bytes())
    report(out, "model", {"sourceSha256": sha(probe.read_bytes()), "syntheticRows": 20, "historicalCorrespondence": "not established",
                          "inferenceRevision": INFERENCE})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    log = out / FILES[1]
    log.write_bytes(strict(domain, "HanbaliTahrir.lean"))
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    subprocess.run([sys.executable, "scripts/controls.py"], cwd=domain, check=True)
    require(git(inference, "rev-parse", "HEAD") == INFERENCE, "Wrong precedence engine")
    require(blob((inference / "HanbaliLegalInference.lean").read_bytes()) ==
            "c5e30c5a1873deed953c90a0d712cb0c42018643", "Precedence engine drift")
    # inference_review has already checked both exact dependencies of this build.
    # Reconcile is not in its default Lean target's import closure.
    subprocess.run(["lake", "build", "+Usul.Reconcile"], cwd=inference, check=True)
    raw = strict(inference, probe.resolve())
    (out / FILES[-1]).write_bytes(raw)
    rows = oracle(raw)
    report(out, "prove", {"files": {p: sha((out / p).read_bytes()) for p in FILES},
                          "scopedDomainEndpoints": 3, "comparisonEndpoints": len(ENDPOINTS),
                          "syntheticRows": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"u:31", b"u:32", 1),
                raw.replace(b"i:31,32", b"u:31", 1), raw.replace(b";cycle;", b";u:31;", 1),
                raw.replace(b"copied_row_invariant", b"other", 1),
                raw.replace(b"propext", b"sorryAx", 1) if b"propext" in raw else raw.split(b"\n", 1)[1]):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered tahrir evidence")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 6,
                           "independence": "Fresh runner; same Lean code, independent expected maxima and explicit refusal table."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "releaseAuthorized": False, "actualDecisions": []})
    packet = read(out / "worker-output/tahrir-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-textual-corpus:replay",
                                                "hanbali-legal-inference:replay"},
            "Wrong tahrir prerequisites")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Changed tahrir output")
    print("TAH-01/02: 20 withheld synthetic traces; six mutations refused; three replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
