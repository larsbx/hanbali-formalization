import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from join_candidate_sources import (build_join,run,summary,strict_json,parse_records,REFERENCE,LOCK,RECORDS)


class SourceJoinControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        required=("UPSTREAM_CHECKOUT","CORPUS_INDEX","ONTOLOGY_INDEX")
        missing=[name for name in required if name not in os.environ]
        if missing:
            raise unittest.SkipTest(
                "pinned integration inputs are supplied by candidate-source-join workflow: "
                + ",".join(missing)
            )
        cls.up=Path(os.environ["UPSTREAM_CHECKOUT"])
        cls.corpus_path=Path(os.environ["CORPUS_INDEX"])
        cls.ontology_path=Path(os.environ["ONTOLOGY_INDEX"])
        cls.corpus=strict_json(cls.corpus_path.read_bytes())
        cls.ontology=strict_json(cls.ontology_path.read_bytes())
        cls.reference=strict_json((cls.up/REFERENCE).read_bytes())
        cls.lock=strict_json((cls.up/LOCK).read_bytes())
        cls.records=parse_records((cls.up/RECORDS).read_bytes())
        cls.join=run(cls.up,cls.corpus_path,cls.ontology_path)

    def build(self,**changes):
        args={"corpus":self.corpus,"ontology":self.ontology,"reference":self.reference,
              "lock":self.lock,"records":self.records}
        args.update(changes)
        return build_join(**args)

    def test_actual_pinned_metadata_join(self):
        c=summary(self.join)["counts"]
        self.assertEqual(c,{"actionCandidates":34,"recordMetadataRows":207,"recordsWithoutPageSpan":1,
                            "actionLocusLinks":44,"distinctLinkedRecordIds":35,"multiCandidateRecordIds":6,
                            "sourcePins":3,"methodologicalPageLoci":3,"actualSourceRefs":0})
        self.assertFalse(self.join["releaseAuthorized"])
        self.assertFalse(self.join["historicalAuthenticationPerformed"])
        self.assertNotIn("excerpt_ar",json.dumps(self.join))

    def test_unlinked_missing_pagination_preserved(self):
        rid=self.join["recordsWithoutPageSpan"][0]
        self.assertNotIn(rid,{l["recordId"] for a in self.join["actions"] for l in a["loci"]})
        self.assertIsNone(self.records[rid][0]["page_span"])

    def test_no_real_source_reference_or_authority(self):
        for action in self.join["actions"]:
            self.assertFalse(action["authorityGranted"])
            self.assertFalse(action["judgmentIssued"])
            for locus in action["loci"]:
                self.assertIsNone(locus["sourceRef"])
                self.assertFalse(locus["sourceRefEligible"])
        for l in self.join["methodologicalLoci"]:
            self.assertIsNone(l["recordId"])
            self.assertIsNone(l["sourceRef"])

    def test_shared_records_preserve_different_candidate_keys(self):
        self.assertEqual(len(self.join["sharedRecordCandidates"]),6)
        for group in self.join["sharedRecordCandidates"].values():
            self.assertEqual(len(group),len({json.dumps(k,sort_keys=True) for k in group}))

    def test_omitted_record_rejected(self):
        records=dict(self.records)
        del records[self.reference["proposals"][0]["source_loci"][0]["record_id"]]
        with self.assertRaises(ValueError):
            self.build(records=records)

    def test_changed_locator_and_page_rejected(self):
        target=self.reference["proposals"][0]["source_loci"][0]["record_id"]
        for altered in ({"locator":"src:wrong"}, {"page_span":[999,999]}, {"page_span":None},
                        {"work":"other.work"}, {"witness":"other-witness"}, {"status":"admitted"}):
            records=dict(self.records)
            r,h=records[target]
            records[target]=(dict(r,**altered),h)
            with self.assertRaises(ValueError):
                self.build(records=records)

    def test_wrong_source_pin_and_source_size(self):
        for changed in ({"sha256":"0"*64},{"bytes":1},{"url":"https://example.invalid"}):
            ref=copy.deepcopy(self.reference)
            ref["source_pins"][0].update(changed)
            with self.assertRaises(ValueError):
                self.build(reference=ref)

    def test_wrong_edition_and_numeric_binding(self):
        for changed in ({"editionId":None},{"numericSourceId":1},{"witnessBytesVerified":True}):
            co=copy.deepcopy(self.corpus)
            p=self.reference["source_pins"][0]
            r=next(x for x in co["links"] if x["workId"]==p["work"] and x["witnessId"]==p["witness"])
            r.update(changed)
            with self.assertRaises(ValueError):
                self.build(corpus=co)

    def test_changed_roles_or_admission(self):
        for change in ("roles","admission","loci"):
            ont=copy.deepcopy(self.ontology)
            if change=="roles":ont["actions"][0]["orderedRoles"].reverse()
            if change=="admission":ont["actions"][0]["profileAdmitted"]=True
            if change=="loci":ont["actions"][0]["sourceLoci"].pop()
            with self.assertRaises(ValueError):
                self.build(ontology=ont)

    def test_duplicate_record_and_json_fields(self):
        raw=(self.up/RECORDS).read_bytes()
        with self.assertRaises(ValueError):
            parse_records(raw+raw)
        with self.assertRaises(ValueError):
            strict_json(b'{"work":1,"work":2}')

    def test_changed_artifact_pin_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"ontology.json"
            ont=copy.deepcopy(self.ontology)
            ont["scope"]="changed"
            f.write_text(json.dumps(ont))
            with self.assertRaises(ValueError):
                run(self.up,self.corpus_path,f)

if __name__=="__main__":
    unittest.main()
