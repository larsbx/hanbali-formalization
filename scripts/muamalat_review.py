"""MUA-01: synthetic contract screening and replay under two candidate profiles."""
import re
import subprocess
import sys
from pathlib import Path

from kernel_review import strict
from model_q127 import ROOT, advance, git, read, require, sha
from witness_q127 import blob

TRACK = "hanbali-muamalat-research"
REV = "54e390562795792356da05d8c528edad4fd78509"
PINS = {
    "HanbaliMuamalat.lean": "e815291be56dd90d962f6cd8411710832cd24935",
    "check_axioms.py": "3a7f4b719af7ad90459d9137cd206bef926dbf74",
    "lakefile.toml": "32b8688af530d791fdab52889acccaac2c2e5f9d",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5"
}
CONTEXT = {
    "Muamalat": ("Exchange", "q12_mutual_consent_suffices"),
    "Agency": ("replay", "replay_eq_some_iff"),
    "IDAOmissionEventBridge": ("CaptureSound", "CaptureComplete"),
    "IDACaseWorkbench": ("reportStatus", "support_conflict_blocks"),
}
LIMITS = [
    "Synthetic sale screening, not validity, enforcement, proprietary effect or actual authority.",
    "Exactly scoped supplied history, mandate and consent are assumptions, not authentication.",
    "Both candidate revocation profiles retained, without adjudicating joint agency composition.",
    "Gift is outside this sale fragment; at-most-once depends on the supplied consumed inventory.",
    "No direct passage replay for al-Mughni §§3747/3776 or source authentication; asymmetric grants and third-party effects excluded.",
]
FILES = ("LifecycleProbe.lean", "muamalat.log", "lifecycle-probe.log")
ENDPOINTS = ("clear_requires_ready", "mismatch_or_stale_withheld", "consumed_withheld", "clear_has_joint_history")
HISTORIES = (
    ("appoint",), (), ("appoint", "revoke"), ("appoint", "revoke", "notifyA"),
    ("appoint", "revoke", "notifyB"), ("appoint", "withdrawA"), ("appoint", "execute"),
    ("appoint", "outside"), ("appoint", "stutter"), ("notifyA", "appoint"),
)
ATTACKS = ("buyer-absent", "seller-disputed", "mandate-unknown", "mandate-absent",
           "mandate-disputed", "consent-other-act", "consent-other-occurrence",
           "mandate-other-profile", "mandate-stale", "consent-stale", "already-consumed",
           "different-consumed", "gift-outside-scope", "history-other-occurrence",
           "history-stale", "coverage-incomplete", "screen-unknown", "screen-blocked")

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
    ledger = "docs/research/agency-source-profile.md"
    raw = (upstream / ledger).read_bytes()
    require(blob(raw) == "9879c00c7279537b86d5b2b711c4dc41b2e571eb", "Wrong candidate source profile")
    data[ledger] = {"blob": "9879c00c7279537b86d5b2b711c4dc41b2e571eb", "sha256": sha(raw),
                    "candidateLocators": ["al-Mughni §3747, 5:70", "al-Mughni §3776, 5:88–89"],
                    "readingStatus": "reported-by-pinned-profile; no independent passage replay"}
    return data


def joint(profile, history):
    # Independent set-of-events simulator for the bounded history grammar.
    seen = set()
    for event in (*history, "execute"):
        if event == "stutter":
            continue
        if event == "outside" or event in seen:
            return False
        if event != "appoint" and "appoint" not in seen:
            return False
        if event.startswith("notify") and "revoke" not in seen:
            return False
        if event == "execute":
            if "withdrawA" in seen:
                return False
            if profile == "immediate" and "revoke" in seen:
                return False
            if profile == "onKnowledge" and seen & {"notifyA", "notifyB"}:
                return False
        seen.add(event)
    return True


def oracle(raw):
    lines = raw.decode().splitlines()
    require(len(lines) == len(ENDPOINTS) + 1, "Wrong lifecycle log length")
    for name, line in zip(ENDPOINTS, lines[:-1], strict=True):
        require(re.fullmatch(r"'Hanbali\.Muamalat\.Lifecycle\." + name +
                             r"' (does not depend on any axioms|depends on axioms: "
                             r"\[(?:propext|Quot\.sound)(?:, (?:propext|Quot\.sound))*\])", line),
                "Wrong theorem receipt: " + line)
    rows = []
    for p in ("immediate", "onKnowledge"):
        for h in HISTORIES:
            rows.append(dict(profile=p, case=list(h), result="candidate-clear" if joint(p, h)
                             else "unresolved", sourceRef=None, disposition="withheld"))
    controls = {"different-consumed": "candidate-clear", "screen-blocked": "screen-defect"}
    rows.extend(dict(profile="immediate", case=name, result=controls.get(name, "unresolved"),
                     sourceRef=None, disposition="withheld") for name in ATTACKS)
    require(lines[-1].split(";") == [row["result"] for row in rows], "Wrong lifecycle trace")
    return rows


def run(out, domain, upstream):
    require(git(domain, "rev-parse", "HEAD") == REV, "Wrong muamalat revision")
    for name, pin in PINS.items():
        require(blob((domain / name).read_bytes()) == pin, "Muamalat drift: " + name)
    report(out, "extract", {"contextOnly": context(upstream), "domainBlobs": PINS, "actualReadings": [], "actualMandates": []})
    probe = out / FILES[0]
    probe.write_bytes((ROOT / "scripts/LifecycleProbe.lean").read_bytes())
    report(out, "model", {"sourceSha256": sha(probe.read_bytes()), "syntheticRows": 38, "historyCorrespondence": "not established"})
    subprocess.run(["lake", "build"], cwd=domain, check=True)
    log = out / FILES[1]
    log.write_bytes(strict(domain, "HanbaliMuamalat.lean"))
    subprocess.run([sys.executable, "check_axioms.py", "--check-pins", str(log.resolve())],
                   cwd=domain, check=True)
    raw = strict(domain, probe.resolve())
    (out / FILES[-1]).write_bytes(raw)
    rows = oracle(raw)
    report(out, "prove", {"files": {p: sha((out / p).read_bytes()) for p in FILES},
                          "scopedDomainEndpoints": 4, "lifecycleEndpoints": len(ENDPOINTS),
                          "syntheticRows": len(rows)})


def replay(out, hashes):
    raw = (out / FILES[-1]).read_bytes()
    rows = oracle(raw)
    for bad in (raw + raw, raw.replace(b"candidate-clear", b"unresolved", 1),
                raw.replace(b"unresolved", b"candidate-clear", 1),
                raw.replace(b"screen-defect", b"candidate-clear", 1),
                raw.replace(b"clear_requires_ready", b"other", 1),
                raw.replace(b"propext", b"sorryAx", 1) if b"propext" in raw else raw.split(b"\n", 1)[1]):
        try:
            oracle(bad)
        except ValueError:
            continue
        raise ValueError("Accepted altered lifecycle evidence")
    report(out, "replay", {"compared": {p: hashes[p] for p in FILES}, "mutations": 6,
                           "independence": "Fresh runner; same Lean code, separate bounded transition simulator and fixture table."})
    report(out, "integrate", {"rows": rows, "sourceCorrespondence": "unreviewed",
                              "releaseAuthorized": False, "actualJudgments": []})
    packet = read(out / "worker-output/muamalat-integrate.json")
    require(set(packet["dependencyReceipts"]) == {TRACK + ":replay", "hanbali-formal-kernel:replay",
                                                "hanbali-usul-al-fiqh-research:replay"},
            "Wrong muamalat prerequisites")
    require(packet["evidence"]["rows"] == oracle(raw) and packet["releaseAuthorized"] is False,
            "Changed muamalat output")
    print("MUA-01: 38 withheld synthetic traces; six mutations refused; three replay receipts")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
