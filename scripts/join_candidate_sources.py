"""Provisional ACT-to-corpus source-locus join; metadata identity only.

Exact upstream data and the two exact provisional worker indexes are pinned.
No raw primary witness is fetched, no excerpt is exported, no passage offset
or numeric IDA binding is fabricated. A record pointer isn't a SourceRef.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

REV = "6df5be0b5d12bd36a0696a9052fc90b9b08e28e9"
CORPUS_REV = "da9a0ca9124a580173820e885ed1a03465b34889"
ONTOLOGY_REV = "352c3fd3ce7228bc257f8a22c3154d69800f66b3"
CORPUS_INDEX_SHA = "b4e5cf72027c7c0f8056d080913d1f5ec179dbf6e8531036e0e7d8e21c62cbc5"
ONTOLOGY_INDEX_SHA = "062faf3c04669e5bd1ed2f1d4fb7f3f80c38311b8390ce9a5f7e322e86c07603"
REFERENCE = "corpus/proposals/fiqh-acts/reference.json"
LOCK = "corpus/lock.json"
RECORDS = "corpus/records/openiti-ibnqudama-umda-shamela11315.jsonl"
INPUT_PINS = {
    REFERENCE: "995c4905e25d4ad8d8e223c11b21187ad4da737e",
    LOCK: "c0d8b4bc66303d2523c00e46df217284683023a7",
    RECORDS: "c16f4a705b5bc8ff2c70e846ca4453c0517cb84b",
}
HEX = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj, ascii=True):
    return json.dumps(obj, sort_keys=True, ensure_ascii=ascii, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def strict_json(raw):
    def unique(pairs):
        out = {}
        for k,v in pairs:
            require(k not in out, "Duplicate JSON key")
            out[k]=v
        return out
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-JSON constant")))


def nonempty(text):
    return isinstance(text, str) and bool(text.strip())


def page_span(v):
    require(type(v) is list and len(v)==2 and all(type(n) is int and n>0 for n in v) and
            v[0]<=v[1], "Malformed inclusive page span")
    return v


def candidate_key(key):
    require(type(key) is dict and set(key)=={"symbol","version"} and
            type(key["version"]) is int and key["version"]>0, "Malformed candidate key")
    sym=key["symbol"]
    require(type(sym) is dict and set(sym)=={"space","name"} and
            nonempty(sym["space"]) and nonempty(sym["name"]), "Malformed act symbol")
    return (sym["space"],sym["name"],key["version"])


def parse_records(raw):
    rows={}
    for line in raw.splitlines(keepends=True):
        if not line.strip():
            continue
        row=strict_json(line)
        record_id=row["id"]
        require(nonempty(record_id) and record_id not in rows, "Duplicate/empty record identity")
        require(row["status"]=="candidate", "Unexpected record status")
        require(isinstance(row["sha256"],str) and HEX.fullmatch(row["sha256"]), "Malformed record digest")
        if row["page_span"] is not None:
            page_span(row["page_span"])
        rows[record_id]=(row,sha(line))
    return rows


def build_join(corpus,ontology,reference,lock,records):
    """Join candidate indexes already checked against exact input identities.
    Kept separate for adversarial tests; production entry verifies all pins.
    """
    require(corpus["revisionDescriptor"]==REV and ontology["upstreamRevision"]==REV,
            "Cross-revision index mismatch")
    require(ontology["authorityGranted"] is False and ontology["sourceCorrespondence"]=="unreviewed",
            "Unexpected ontology authority")
    links={}
    for row in corpus["links"]:
        pair=(row["workId"],row["witnessId"])
        require(pair not in links and row["evidenceStatus"]=="unreviewed" and
                row["witnessBytesVerified"] is False and row["numericSourceId"] is None,
                "Unexpected/duplicate provisional corpus link")
        links[pair]=row
    locked=lock["witnesses"]
    source_pins={}
    for pin in reference["source_pins"]:
        pair=(pin["work"],pin["witness"])
        require(pair not in source_pins and pair in links and pair[1] in locked,
                "Unknown/duplicate source pin")
        link,entry=links[pair],locked[pair[1]]
        require(entry["witness"]==pair[1] and entry["sha256"]==pin["sha256"]==link["sourceHash"] and
                type(pin["bytes"]) is int and entry["bytes"]==pin["bytes"]==link["sourceBytes"] and
                entry["url"]==pin["url"], "Source pin/lock/index mismatch")
        source_pins[pair]=pin

    def binding(locus):
        pair=(locus["work"],locus["witness"])
        require(pair in source_pins, "Missing source pin")
        link=links[pair]
        require(nonempty(link["editionId"]), "Missing provisional edition descriptor")
        require(link["editionStatus"]=="descriptor-present-unreviewed", "Unexpected edition status")
        return {"workId":pair[0],"witnessId":pair[1],"editionId":link["editionId"],
                "lockedSourceSha256":link["sourceHash"],"lockedSourceBytes":link["sourceBytes"],
                "workRightsLabel":link["workRightsLabel"],
                "publicationDisposition":link["publicationDisposition"],
                "redistributionAuthorization":"not-evaluated"}

    proposals={}
    for item in reference["proposals"]:
        require(item["status"]=="candidate" and item["admitted"] is False and
                item["ida_bridge"]["profile_admitted"] is False, "Proposed authority changed")
        k=candidate_key({"symbol":item["ida_bridge"]["operation_symbol"],
                         "version":item["proposed_definition_version"]})
        require(k not in proposals, "Duplicate proposed kind")
        proposals[k]=item
    require(len(proposals)==reference["count"]==len(ontology["actions"]), "Incomplete candidate carrier")

    acts, seen, used={},set(),{}
    for action in ontology["actions"]:
        k=candidate_key(action["kindKey"])
        require(k in proposals and k not in seen, "Unknown/duplicate candidate key")
        seen.add(k)
        item=proposals[k]
        require(action["profileAdmitted"] is False and action["judgmentIssued"] is False and
                action["authorityGranted"] is False, "Claimed admission or judgment")
        expected=[{"role":p["role"],"kind":p["ref_kind"]} for p in item["ida_bridge"]["parameters"]]
        require(action["orderedRoles"]==expected and action["sourceLoci"]==item["source_loci"],
                "Missing or altered ordered roles/locus metadata")
        locus_rows=[]
        for locus in action["sourceLoci"]:
            require(locus["mapping_status"]=="candidate", "Locus status changed")
            ref_id=locus["record_id"]
            require(ref_id in records, "Missing exact referenced record")
            rec,line_sha=records[ref_id]
            bound=binding(locus)
            require(rec["work"]==locus["work"] and rec["witness"]==locus["witness"] and
                    rec["locator"]==locus["locator"] and page_span(rec["page_span"])==page_span(locus["page_span"])
                    and rec["status"]=="candidate", "Record/locus identity mismatch")
            require(nonempty(locus["locator"]) and nonempty(locus["basis"]), "Missing locus descriptor")
            require(not any(r["recordId"]==ref_id for r in locus_rows),"Duplicate locus within a candidate")
            used.setdefault(ref_id,[]).append(action["kindKey"])
            locus_rows.append({**bound,"recordId":ref_id,"recordType":rec["record_type"],
                               "locator":locus["locator"],"pageSpan":locus["page_span"],
                               "mappingBasis":locus["basis"],"recordLineSha256":line_sha,
                               "upstreamRecordDigestField":rec["sha256"],
                               "sourceRef":None,"sourceRefEligible":False,
                               "status":"metadata-linked-candidate"})
        require(locus_rows, "Missing candidate source loci")
        acts[k]={"kindKey":action["kindKey"],"definitionDigest":action["definitionDigest"],
                 "orderedRoles":action["orderedRoles"],"signatureStatus":action["status"],
                 "loci":locus_rows,"sourceCorrespondence":"unreviewed",
                 "authorityGranted":False,"judgmentIssued":False}
    require(seen==set(proposals),"Missing proposal")

    method=[]
    for locus in reference["methodological_loci"]:
        require(locus["status"]=="candidate" and type(locus["volume"]) is int and locus["volume"]>0,
                "Malformed methodological locus")
        method.append({**binding(locus),"volume":locus["volume"],"pageSpan":page_span(locus["page_span"]),
                       "recordId":None,"sourceRef":None,"sourceRefEligible":False,
                       "status":"page-locator-only-candidate"})
    return {"schemaVersion":1,"actions":list(acts.values()),"methodologicalLoci":method,
            "sharedRecordCandidates":{k:v for k,v in sorted(used.items()) if len(v)>1},
            "recordsWithoutPageSpan":[rid for rid,(rec,_) in sorted(records.items()) if rec["page_span"] is None],
            "counts":{"actionCandidates":len(acts),"recordMetadataRows":len(records),
                      "recordsWithoutPageSpan":sum(rec["page_span"] is None for rec,_ in records.values()),
                      "actionLocusLinks":sum(len(r["loci"]) for r in acts.values()),
                      "distinctLinkedRecordIds":len(used),"multiCandidateRecordIds":sum(len(v)>1 for v in used.values()),
                      "sourcePins":len(source_pins),"methodologicalPageLoci":len(method),"actualSourceRefs":0},
            "sourceRefBlockers":["Primary witness bytes not independently reacquired by this job.",
                                 "Exact passage byte boundaries and hash not supplied.",
                                 "Explicit numeric source ID binding not supplied."],
            "historicalAuthenticationPerformed":False,"releaseAuthorized":False}


def run(upstream,corpus_path,ontology_path):
    raw={}
    identity={}
    for path,expected in INPUT_PINS.items():
        data=(upstream/path).read_bytes()
        require(git_blob(data)==expected,"Upstream blob mismatch: "+path)
        raw[path]=data
        identity[path]={"gitBlob":expected,"sha256":sha(data),"bytes":len(data)}
    corpus=strict_json(corpus_path.read_bytes())
    ontology=strict_json(ontology_path.read_bytes())
    require(sha(canonical(corpus,ascii=False))==CORPUS_INDEX_SHA,"Corpus provisional index pin mismatch")
    require(sha(canonical(ontology))==ONTOLOGY_INDEX_SHA,"Ontology provisional index pin mismatch")
    result=build_join(corpus,ontology,strict_json(raw[REFERENCE]),strict_json(raw[LOCK]),parse_records(raw[RECORDS]))
    return {**result,"upstreamRevision":REV,"corpusWorkerRevision":CORPUS_REV,
            "ontologyWorkerRevision":ONTOLOGY_REV,"inputIdentity":identity,
            "corpusIndexSha256":CORPUS_INDEX_SHA,"ontologyIndexSha256":ONTOLOGY_INDEX_SHA}


def summary(index):
    return {k:index[k] for k in ("schemaVersion","upstreamRevision","corpusWorkerRevision",
                                "ontologyWorkerRevision","inputIdentity","corpusIndexSha256","ontologyIndexSha256",
                                "counts","recordsWithoutPageSpan","sourceRefBlockers","historicalAuthenticationPerformed","releaseAuthorized")} | {
        "joinSha256":sha(canonical(index))}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--corpus-index",type=Path,required=True)
    p.add_argument("--ontology-index",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--check-summary",type=Path)
    a=p.parse_args()
    joined=run(a.upstream,a.corpus_index,a.ontology_index)
    s=summary(joined)
    if a.check_summary:
        require(strict_json(a.check_summary.read_bytes())==s,"Joined source metadata summary changed")
    a.out.mkdir(parents=True,exist_ok=True)
    for name,data in (("candidate-source-join.json",joined),("candidate-source-summary.json",s)):
        (a.out/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(s["counts"],sort_keys=True))
    print("No primary witness byte verification, real IDA SourceRef, authority or release")


if __name__=="__main__":
    main()
