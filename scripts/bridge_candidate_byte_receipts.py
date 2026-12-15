"""Join exact corpus byte receipts to the coordinator's provisional ACT index.
No source admission, semantic equivalence or historical authentication is inferred.
"""
import argparse
import json
from pathlib import Path
from join_candidate_sources import canonical, candidate_key, git_blob, require, sha, strict_json, HEX

RECEIPT_BLOB = "496e6c84d2715c9e99ce39dbe03f268a5eec6e43"
JOIN_DIGEST = "bbc515d1af4710cfab177dc47dfae8b5b1694e1965dc1852e3234200d7ef9c15"
INDEX_DIGEST = "78e4f9ff797c7d6fe364cef04c3ccbf61e34c3f1a21b6b96d9794ad90dd9c0e8"

def bridge(join, bundle):
    require(join["releaseAuthorized"] is False and bundle["releaseAuthorized"] is False,
            "Unexpected release authorization")
    require(join["historicalAuthenticationPerformed"] is False, "Unexpected join authentication")
    require(bundle["schemaVersion"] == 1 and bundle["sourceIndexSha256"] == INDEX_DIGEST,
            "Unexpected corpus index")
    lock = bundle["witnessLock"]
    require(lock["rawBytesVerified"] is True and lock["historicalAuthenticationPerformed"] is False,
            "Invalid witness status")
    records = {}
    for r in bundle["receipts"]:
        rid = r["recordId"]
        require(rid not in records, "Duplicate receipt")
        require(all(r[k] == lock[k] for k in ("workId","witnessId","editionId","sourceHash","sourceBytes")),
                "Witness mismatch")
        require(type(r["passageStart"]) is int and type(r["passageEnd"]) is int
                and 0 <= r["passageStart"] < r["passageEnd"] <= lock["sourceBytes"], "Invalid interval")
        require(all(isinstance(r[k],str) and HEX.fullmatch(r[k]) for k in
                    ("rawPassageSha256","normalizedRecordSha256","recordLineSha256")), "Malformed hash")
        require(r["normalizedRecordSha256"] == r["replayedNormalizedSha256"], "Normalized replay mismatch")
        require(r["sourceRef"] is None and r["numericSourceId"] is None and
                r["sourceRefEligible"] is False and r["historicalAuthenticationPerformed"] is False
                and r["status"] == "byte-verified-provisional", "Unexpected receipt authority")
        records[rid] = r
    links = {}
    for link in bundle["candidateLinks"]:
        key = (candidate_key(link["kindKey"]), link["recordId"])
        require(key not in links and key[1] in records, "Unknown or duplicate candidate link")
        require(link["sourceRef"] is None and link["status"] == "candidate-metadata-and-byte-span-linked",
                "Unexpected link authority")
        require(link["rawPassageSha256"] == records[key[1]]["rawPassageSha256"], "Link digest mismatch")
        links[key] = link
    seen, used, acts = set(), set(), []
    seen_acts = set()
    for action in join["actions"]:
        k = candidate_key(action["kindKey"])
        require(k not in seen_acts and action["authorityGranted"] is False and
                action["judgmentIssued"] is False and action["sourceCorrespondence"] == "unreviewed",
                "Unexpected action identity or authority")
        seen_acts.add(k)
        loci = []
        for locus in action["loci"]:
            rid = locus["recordId"]
            key = (k,rid)
            require(key in links and key not in seen, "Missing or duplicate joined locus")
            require(locus["sourceRef"] is None and locus["sourceRefEligible"] is False,
                    "Unexpected locus authority")
            r = records[rid]
            require(all(locus[f] == r[f] for f in
                ("workId","witnessId","editionId","recordId","locator","pageSpan","recordLineSha256")),
                    "Locus metadata mismatch")
            require(locus["lockedSourceSha256"] == r["sourceHash"] and
                    locus["lockedSourceBytes"] == r["sourceBytes"] and
                    locus["upstreamRecordDigestField"] == r["normalizedRecordSha256"],
                    "Locus digest mismatch")
            seen.add(key)
            used.add(rid)
            loci.append({**locus, "byteReceipt": r, "status": "candidate-metadata-and-byte-span-linked"})
        acts.append({**action, "loci": loci})
    require(seen == set(links) and used == set(records), "Incomplete or surplus receipt coverage")
    for locus in join["methodologicalLoci"]:
        require(locus["sourceRef"] is None and locus["sourceRefEligible"] is False,
                "Unexpected methodological authority")
    require((len(acts), len(seen), len(used),len(join["methodologicalLoci"])) == (34,44,35,3),
            "Unexpected scoped cardinality")
    return {"schemaVersion":1, "joinSha256":sha(canonical(join)),
            "sourceIndexSha256":bundle["sourceIndexSha256"],"actions":acts,
            "methodologicalLoci":join["methodologicalLoci"],
            "recordsWithoutPageSpan":join["recordsWithoutPageSpan"],
            "counts":{"actions":len(acts),"links":len(seen),"receipts":len(used),
                      "pageOnly":len(join["methodologicalLoci"]),"actualSourceRefs":0},
            "historicalAuthenticationPerformed":False,"authorityGranted":False,
            "releaseAuthorized":False,
            "limitations":["No authorized numeric source binding.",
                           "Byte intervals do not establish interpretation or proposition truth.",
                           "Methodological loci remain page-only."]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--join",type=Path,required=True)
    p.add_argument("--receipts",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    j=strict_json(a.join.read_bytes())
    raw=a.receipts.read_bytes()
    require(sha(canonical(j)) == JOIN_DIGEST, "Join pin mismatch")
    require(git_blob(raw) == RECEIPT_BLOB, "Receipt blob mismatch")
    result=bridge(j,strict_json(raw))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result["counts"],sort_keys=True))
if __name__ == "__main__":
    main()
