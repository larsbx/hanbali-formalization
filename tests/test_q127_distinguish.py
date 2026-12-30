"""Synthetic cases; private frozen output bytes are not in the repository."""
import unittest

from scripts.q127_distinguish import BASE, FACTS, LABELS, analyze, audit, observations


def synthetic():
    rows = []
    for i in range(-1, 9):
        ref = BASE if i == -1 else BASE + f".f{i:03d}"
        common = dict(disposition="withheld", sourceRef=None, locator=f"test:{i}", rawSha256=str(i))
        rows.append(dict(track="hanbali-textual-corpus", identity=ref, disposition="withheld",
                         record=dict(common, recordId=ref)))
        if i < 0:
            continue
        key = [(False, True)] * 3 + [(True, False)] * 2 + [(True, True)] * 3 + [(False, True)]
        options = {4: LABELS, 5: LABELS[::2], 6: LABELS[1:], 8: LABELS[::2]}.get(i, ())
        expected = [0, 0, 0, 1, 1, 2, 2, 2, 0][i]
        row = dict(common, id=ref, facts=dict(zip(FACTS, key[i])), fixtureExpected=LABELS[expected],
                   annotation="genuine_ikhtilaf" if options else "derivable",
                   alternatives=[dict(label=x) for x in options])
        rows.append(dict(track="hanbali-qawaid-research", identity=ref, disposition="withheld",
                         record=row))
    return dict(releaseAuthorized=False, rows=rows)


class TestDistinguish(unittest.TestCase):
    def test_choice_is_not_recovery_of_sets(self):
        data = synthetic()
        r = analyze(observations(data))
        self.assertEqual((r["hypotheticalSelections"], r["factorableSelections"]), (24, 1))
        self.assertTrue(r["fixtureVectorFactorable"])
        self.assertEqual(len(r["collisionPairs"]), 7)
        self.assertEqual(r["minExtraStatesForSets"], 3)
        data["rows"].reverse()
        self.assertEqual(r, analyze(observations(data)))

    def test_zero_and_multiple_solutions(self):
        a, b, _ = LABELS
        key = (True, False)
        r = analyze([("x", key, (a,), a), ("y", key, (b,), b)])
        self.assertEqual(r["factorableSelections"], 0)
        r = analyze([("x", key, (a, b), a), ("y", key, (a, b), b)])
        self.assertEqual(r["factorableSelections"], 2)
        self.assertFalse(r["fixtureVectorFactorable"])
        self.assertEqual(r["minExtraStatesForSets"], 1)

    def test_reject_drift(self):
        for field, value in [("sourceRef", 1), ("disposition", "admitted"),
                             ("alternatives", []), ("locator", "wrong"),
                             ("rawSha256", "wrong"), ("facts", dict(zip(FACTS, (0, True))))]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                data = synthetic()
                data["rows"][-1]["record"][field] = value
                list(observations(data))
        data = synthetic()
        data["rows"].append(data["rows"][-1])
        with self.assertRaises(ValueError):
            list(observations(data))
        with self.assertRaises(ValueError):
            audit(b"{}")
