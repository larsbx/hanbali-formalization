"""Reproduce a frozen output corpus on a third runner; downloaded code is data."""
import copy
import shutil
import sys
import tempfile
from pathlib import Path

from freeze_alpha import advance, encode, files, freeze, product, write
from check_research_tracks import git, require
from model_q127 import read
from plan_alpha import digest
import replay_q127


def matches(path, expected):
    require(path.read_bytes() == encode(expected), "Frozen manifest mismatch")


def reconstruct(bundle, producer, upstream, out, manifest, corpus, docket, plan):
    require(git(upstream, "rev-parse", "HEAD") == manifest["canonicalIDA"]["revision"],
            "Independent upstream checkout drift")
    rev = manifest["product"]["revision"]
    with tempfile.TemporaryDirectory() as work:
        rebuilt, past = Path(work) / "rebuilt", Path(work) / "past"
        files(producer)
        shutil.copytree(producer, rebuilt)
        # Rehydrate the frozen pre-replay view. Do not rely on file names
        # invented by the producer or run any archived Lean/Python code.
        past.mkdir()
        prereports = read(bundle / "before-replay-reports.json")
        for name in ("reports.json", "alpha-review-packet.json"):
            shutil.copyfile(bundle / ("before-replay-" + name), past / name)
        (past / "worker-output").mkdir()
        for r in prereports["jobs"]:
            file = r["artifact"]
            require(Path(file).name == file and file not in (".", ".."), "Unsupported artifact name")
            shutil.copyfile(bundle / "worker-output" / file, past / "worker-output" / file)
        for path in manifest["evidence"]:
            if "/" not in path and path.endswith((".lean", ".log", "ontology-index.json")):
                shutil.copyfile(bundle / path, past / path)
        # This call applies the scoped source/output oracles to a *different*
        # prior-job artifact and reruns all eleven partial integrations.
        replay_q127.run(rebuilt, past, upstream, upstream)
        rebuilt_manifest, rebuilt_corpus, rebuilt_docket, _ = freeze(rebuilt, manifest["product"])
        require(rebuilt_corpus == corpus and rebuilt_docket == docket, "Output or docket differs")
        generated = {
            k: v for k, v in rebuilt_manifest["evidence"].items()
            if k.startswith("worker-output/") or k in ("reports.json", "alpha-review-packet.json")
        }
        expected = {k: v for k, v in manifest["evidence"].items() if
                    k.startswith("worker-output/") or k in ("reports.json", "alpha-review-packet.json")}
        require(generated == expected, "Reports or integrations differ on the third runner")

    # Adversarial checks against the exact regenerated canonical manifests.
    with tempfile.TemporaryDirectory() as work:
        scratch = Path(work) / "manifest.json"
        for label in ("product-tree", "evidence-sha", "output-sha", "docket-sha", "release-promotion"):
            altered = copy.deepcopy(manifest)
            if label == "product-tree":
                altered["product"]["tree"] = "0" * 40
            elif label == "evidence-sha":
                altered["evidence"]["reports.json"]["sha256"] = "0" * 64
            elif label == "output-sha":
                altered["corpusSha256"] = "0" * 64
            elif label == "docket-sha":
                altered["docketSha256"] = "0" * 64
            else:
                altered["releaseAuthorized"] = True
            del altered["packageDigest"]
            altered["packageDigest"] = digest(altered)  # An attacker could rehash changed bytes.
            write(scratch, altered)
            try:
                matches(scratch, manifest)
            except ValueError:
                continue
            raise ValueError("Accepted changed freeze: " + label)

    # These commit-bound reports complement the immutable package, which
    # deliberately excludes downstream verification reports to avoid a cycle.
    with tempfile.TemporaryDirectory() as work:
        artifacts = Path(work) / "worker-output"
        shutil.copytree(bundle / "worker-output", artifacts)
        reports = read(bundle / "reports.json")
        binding = {k: manifest[k] for k in ("packageDigest", "corpusSha256", "docketSha256")}
        advance(plan, reports, artifacts, "assemble", binding, rev)
        final = advance(plan, reports, artifacts, "output-replay", {
            **binding, "reproducedRows": len(corpus["rows"]),
            "integrationAndReportFilesMatched": len(expected), "mutationsRefused": 5,
            "method": "Third runner, exact checkout, producer evidence + rebuilt comparison oracles; no archive code executed.",
        }, rev)
        require(final["state"] == "candidate-assembled-awaiting-alpha-authentication" and
                len(final["receipts"]) == 68 and not final["readyJobs"] and not final["waitingJobs"] and
                final["releaseAuthorized"] is False, "Bad final state")
        out.mkdir(parents=True, exist_ok=True)
        for name in ("alpha-assemble.json", "alpha-output-replay.json"):
            shutil.copyfile(artifacts / name, out / name)
        write(out / "assembly-manifest.json", manifest)
        write(out / "final-reports.json", reports)
        write(out / "final-packet.json", final)
        print("Independent output replay", manifest["packageDigest"], manifest["corpusSha256"],
              len(corpus["rows"]), final["packetDigest"], flush=True)


if __name__ == "__main__":
    bundle, producer, upstream, seal, out = map(Path, sys.argv[1:])
    manifest, corpus, docket, plan = freeze(bundle, product())
    matches(seal, manifest)
    reconstruct(bundle, producer, upstream, out, manifest, corpus, docket, plan)
