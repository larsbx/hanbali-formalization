"""Independent HB-F03 output oracle. No catalogue generator or registry imports."""
import hashlib
import json
from copy import deepcopy

REFERENCE = "c8464164bbba4a2133cecd6d3e969e8edf12e175b4b13f6379539087a9222f65"


def expected(upstream):
    raw = (upstream / "corpus/proposals/fiqh-acts/reference.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Wrong ACT-01 reference bytes")
    actions, legacy = [], {}
    for proposal in json.loads(raw)["proposals"]:
        key = {"symbol": {"space": "fiqh.act.candidate.v1", "name": proposal["proposed_kind_id"]},
               "version": proposal["proposed_definition_version"]}
        for old in proposal["legacy_concept_ids"]:
            legacy.setdefault(old, []).append(key)
        roles = [{"role": p["role"], "kind": p["ref_kind"]}
                 for p in proposal["ida_bridge"]["parameters"]]
        missing = any(r["kind"] is None for r in roles)
        actions.append(dict(kindKey=key, roles=roles, sourceOccurrence=None,
                            status="unresolved-roles" if missing else "typed-candidate",
                            disposition="withheld"))
    typed = [r["kindKey"]["symbol"]["name"] for r in actions if r["status"] == "typed-candidate"]
    if len(actions) != 34 or typed != ["transfer.pay_zakat"]:
        raise ValueError("Unexpected ACT-01 coverage")
    return dict(actions=actions, representable=len(typed), withheld=len(actions),
                legacyAlternatives={k: v for k, v in legacy.items() if len(v) > 1},
                sourceCorrespondence="unreviewed", releaseAuthorized=False)


def check(actual, target):
    # JSON types matter: Python alone would accept True as version 1.
    if json.dumps(actual, sort_keys=True, allow_nan=False) != json.dumps(target, sort_keys=True):
        raise ValueError("Ontology integration differs from ACT-01")


def controls(actual, upstream):
    target = expected(upstream)
    check(actual, target)
    changes = {
        "role order": lambda x: x["actions"][0]["roles"].reverse(),
        "invented sort": lambda x: x["actions"][0]["roles"][0].update(kind="asset"),
        "false typing": lambda x: x["actions"][0].update(status="typed-candidate"),
        "boolean version": lambda x: x["actions"][0]["kindKey"].update(version=True),
        "duplicate": lambda x: x["actions"].__setitem__(1, x["actions"][0]),
        "lost alternative": lambda x: x["legacyAlternatives"]["wakala.wakala"].pop(),
        "invented occurrence": lambda x: x["actions"][0].update(sourceOccurrence=1),
        "promotion": lambda x: x["actions"][0].update(disposition="released"),
        "authorization": lambda x: x.update(releaseAuthorized=True),
        "extra judgment": lambda x: x.update(judgmentIssued=True),
    }
    for name, change in changes.items():
        bad = deepcopy(actual)
        change(bad)
        try:
            check(bad, target)
        except ValueError:
            continue
        raise ValueError("Accepted mutation: " + name)
    return {"referenceSha256": REFERENCE, "comparedActions": len(target["actions"]),
            "refused": sorted(changes)}
