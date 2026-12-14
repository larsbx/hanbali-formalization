"""Check the planning contract; optionally verify exact local Git checkouts."""

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEX = re.compile(r"[0-9a-f]{40}")
TRACKS = set(["hanbali-formal-kernel","hanbali-textual-corpus","hanbali-juristic-ontology","hanbali-legal-inference","hanbali-faraid-research","hanbali-usul-al-fiqh-research","hanbali-qawaid-research","hanbali-muamalat-research","hanbali-hadith-ilal-research","hanbali-tahrir-al-madhhab-research","taymiyyan-logic-research"])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def validate(data, lock):
    require(data["schemaVersion"] == 1, "Unknown schema")
    up, kernel = data["upstream"], data["sharedKernel"]
    require(up["repository"] == "usul-al-fiqh-deontic-circuits", "Wrong canonical owner")
    require(up["revision"] == lock["canonicalIDA"]["revision"] and sha(up["revision"]), "IDA pin mismatch")
    require(up["toolchain"] == lock["canonicalIDA"]["leanToolchain"], "Toolchain mismatch")
    require(kernel["repository"] == "hanbali-formal-kernel" and sha(kernel["revision"])
            and kernel["revision"] == lock["sharedKernel"]["revision"], "Kernel pin mismatch")
    rows = data["tracks"]
    repos = [t["repository"] for t in rows]
    require(len(repos) == len(set(repos)) and set(repos) == TRACKS, "Missing or duplicate track")
    by_repo = {t["repository"]: t for t in rows}
    require(by_repo[kernel["repository"]]["seedRevision"] == kernel["revision"], "Kernel seed/pin mismatch")
    seen_ids, source_blobs = set(), {}
    for row in rows:
        name = row["repository"]
        require(sha(row["seedRevision"]), f"{name}: invalid seed SHA")
        require(row["obligation"] and row["obligation"] not in seen_ids, f"{name}: duplicate obligation")
        seen_ids.add(row["obligation"])
        require(re.fullmatch(fr"https://github[.]com/larsbx/{name}/issues/[1-9][0-9]*", row["issue"]),
                f"{name}: issue mismatch")
        require(row["status"] == "proposed" and row["sourceCorrespondence"] == "unreviewed",
                f"{name}: unsupported promotion of initial work")
        require(all(row[key].strip() for key in ("title", "goal", "proofObligation")), f"{name}: missing contract")
        require(len(set(row["controls"])) >= 3 and all(c.strip() for c in row["controls"]),
                f"{name}: insufficient controls")
        deps = row["researchPrerequisites"]
        require(len(set(deps)) == len(deps) and set(deps) <= set(repos) - {name},
                f"{name}: invalid research dependency")
        require(row["inputs"], f"{name}: missing pinned upstream references")
        for entry in row["inputs"]:
            p = entry["path"]
            require(p.startswith(("formal/lean/", "formal/lean-mathlib/", "corpus/"))
                    and not any(x in ("", ".", "..") for x in p.split("/")), f"Unsafe path {p}")
            require(sha(entry["blob"]), f"{p}: invalid blob SHA")
            require(source_blobs.setdefault(p, entry["blob"]) == entry["blob"], f"{p}: conflicting blob pin")
        verification = row["verification"]
        run = verification["seedHostedPush"]
        require(type(run["runId"]) is int and run["runId"] > 0, f"{name}: invalid workflow run")
        require(run["conclusion"] in ("success", "failure"), f"{name}: unknown baseline status")
        if run["conclusion"] == "failure":
            require(re.fullmatch(fr"https://github[.]com/larsbx/{name}/pull/[1-9][0-9]*",
                                 verification["repairPR"]), f"{name}: repair PR mismatch")
            require(sha(verification["repairHead"]), f"{name}: invalid repair head")
            replay = verification["localReplay"]
            require(replay["kind"] == "exact-source-blobs-local-pinned-dependency-paths"
                    and type(replay["auditedEndpoints"]) is int and replay["auditedEndpoints"] > 0,
                    f"{name}: inadequate local replay descriptor")
            require(verification["repairHosted"] == "pending-at-snapshot",
                    f"{name}: unsupported repair acceptance")
        else:
            require(set(verification) == {"seedHostedPush"}, f"{name}: fabricated repair evidence")
    visiting, visited = set(), set()
    order = []

    def visit(name):
        require(name not in visiting, f"Research prerequisite cycle at {name}")
        if name in visited:
            return
        visiting.add(name)
        for dep in by_repo[name]["researchPrerequisites"]:
            visit(dep)
        visiting.remove(name)
        visited.add(name)
        order.append(name)

    for name in repos:
        visit(name)
    return order, source_blobs


def check_checkouts(data, source_blobs, root):
    upstream = root / data["upstream"]["repository"]
    expected = data["upstream"]["revision"]
    require(git(upstream, "rev-parse", "HEAD") == expected, "Canonical checkout HEAD differs from pin")
    for path, blob in source_blobs.items():
        require(git(upstream, "rev-parse", f"{expected}:{path}") == blob, f"Upstream blob mismatch: {path}")
    for row in data["tracks"]:
        name = row["repository"]
        require(git(root / name, "rev-parse", "HEAD") == row["seedRevision"], f"{name}: seed HEAD mismatch")
    print("Exact seed checkout and upstream Git-object verification passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout-root", type=Path, help="Optional directory of exact pinned Git checkouts")
    args = parser.parse_args()
    data = json.loads((ROOT / "research-tracks.json").read_text())
    lock = json.loads((ROOT / "upstream-lock.json").read_text())
    order, blobs = validate(data, lock)
    print(f"Validated {len(order)} research tracks; {len(blobs)} distinct upstream blob references")
    print("Prerequisite order: " + " -> ".join(order))
    if args.checkout_root:
        check_checkouts(data, blobs, args.checkout_root)
    else:
        print("Structural snapshot check only; no live Git checkouts or theorem replay performed")


if __name__ == "__main__":
    main()
