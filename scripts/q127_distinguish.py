"""Offline, read-only analysis of Q127 label sets in the PR 19 output corpus."""
import hashlib
import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

REVISION = "9c1a7365c9ff2a84865c0992cccc1db6679fbe27"
CORPUS = "dda3841f4e2bfcd38fed416a1b92d7395f3d16680ec574ff9fe7323dc640f945"
FACTS = ("arising_from_sabab", "udwan_in_mubashara")
BASE = "ibn_rajab.taqrir_qawaid.openiti_rajab_shamela21730.q127"
LABELS = ("mubashir", "sabab", "shared")


def check(value, message):
    if not value:
        raise ValueError(message)


def records(corpus, track, key, expected):
    out = {}
    for item in corpus["rows"]:
        if item["track"] != track:
            continue
        row = item["record"]
        ref = row[key]
        check(ref in expected and ref == item["identity"] and ref not in out, "identity")
        check(row["disposition"] == item["disposition"] == "withheld" and
              row["sourceRef"] is None, "promoted row")
        out[ref] = row
    check(set(out) == expected, "incomplete inventory")
    return out


def observations(corpus):
    check(corpus["releaseAuthorized"] is False, "release flag")
    cases = {BASE + f".f{i:03d}" for i in range(9)}
    sources = records(corpus, "hanbali-textual-corpus", "recordId", cases | {BASE})
    rows = records(corpus, "hanbali-qawaid-research", "id", cases)
    for ref, row in sorted(rows.items()):
        source = sources[ref]
        check(all(row[k] == source[k] for k in ("locator", "rawSha256")), "passage mismatch")
        facts = row["facts"]
        check(set(facts) == set(FACTS) and all(type(v) is bool for v in facts.values()), "facts")
        answers = [a["label"] for a in row["alternatives"]]
        expected = row["fixtureExpected"]
        check(expected in LABELS and set(answers) <= set(LABELS), "foreign label")
        if row["annotation"] == "derivable":
            check(not answers, "unexpected alternatives")
            answers = [expected]
        else:
            check(row["annotation"] == "genuine_ikhtilaf" and len(set(answers)) >= 2
                  and expected in answers, "lost disagreement")
        # Compare sets of labels, never the identities or independence of speakers.
        yield (ref, tuple(facts[k] for k in FACTS), tuple(sorted(set(answers))), expected)


def analyze(rows):
    rows = sorted(rows)
    groups = defaultdict(list)
    for ref, key, labels, _ in rows:
        groups[key].append((ref, labels))
    # Two independent finite counts. A selection factors through the observed
    # keys iff it is constant on every class. Unobserved keys do not count.
    selections = 0
    compatible = []
    same = [(i, j) for i, j in itertools.combinations(range(len(rows)), 2)
            if rows[i][1] == rows[j][1]]
    for vector in itertools.product(*(r[2] for r in rows)):
        selections += 1
        if all(vector[i] == vector[j] for i, j in same):
            compatible.append(vector)
    tables = []
    for values in itertools.product(LABELS, repeat=len(groups)):
        f = dict(zip(groups, values))
        if all(f[key] in labels for _, key, labels, _ in rows):
            tables.append(tuple(f[key] for _, key, _, _ in rows))
    check(sorted(tables) == sorted(compatible), "enumeration mismatch")
    return {
        "hypotheticalSelections": selections, "factorableSelections": len(compatible),
        "fixtureVectorFactorable": tuple(r[3] for r in rows) in compatible,
        "distinctLabelSetsPerKey": [
            {"facts": dict(zip(FACTS, key)), "sets": [
                {"labels": labels, "records": [ref for ref, ls in group if ls == labels]}
                for labels in sorted({ls for _, ls in group})]}
            for key, group in sorted(groups.items())],
        "collisionPairs": [[rows[i][0], rows[j][0]] for i, j in same if rows[i][2] != rows[j][2]],
        "minExtraStatesForSets": max(len({labels for _, labels in group})
                                     for group in groups.values()),
    }


def audit(raw):
    check(hashlib.sha256(raw).hexdigest() == CORPUS, "not the frozen output corpus")
    return dict(revision=REVISION, corpusSha256=CORPUS, releaseAuthorized=False,
                scope="unreviewed fixture label sets only; no preference or actual attribution",
                **analyze(observations(json.loads(raw))))


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes()), sort_keys=True, indent=2))
