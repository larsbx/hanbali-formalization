# Q127: fitting one answer does not preserve the disagreement

This is a read-only follow-up to the **9c1a7365** freeze, not a change to that
package, the planner, or the deferred decision. Run against the private,
unmodified output corpus with Python 3:

    python3 scripts/q127_distinguish.py /path/to/output-corpus.json

The CLI pins the entire corpus by SHA-256. It joins nine Q127 annotations to
their withheld excerpt records by identity, locator and raw passage hash.
It does not re-fetch the primary text, run Lean or verify the rest of the ZIP.
The public unit tests use synthetic records only.

## Two different questions

For this experiment, fix the five non-disputed fixture labels. At each of
the four disputed records choose one listed label independently. These are
hypothetical combinations, **not** 24 historical positions, independent
witnesses, or possible verdicts. Count distinct vectors on observed records,
not extensions to the unobserved (false, false) input.

1. Can a function of the two recorded facts reproduce a selection? Of
   3 × 2 × 2 × 2 = 24 vectors, exactly one is constant within each fact
   class. It is the fixture vector. Enumerating all 27 label tables on the
   three observed keys gives the same answer. This is no reason to prefer it.
2. Can those facts recover the entire set of recorded labels for each case?
   No. Seven pairs have the same facts but different label sets. Here a
   non-disputed row contributes a singleton, not a claim of scholarly consensus.

| Arising from sabab | Udwan in mubashara | Records grouped by identical label sets |
|---|---|---|
| false | true | f000–f002: mubashir; f008: mubashir + shared |
| true | false | f003: sabab; f004: sabab + shared + mubashir |
| true | true | f005: shared + mubashir; f006: shared + sabab; f007: shared |

For exact set reconstruction, a supplementary code needs at least three
values: f005–f007 share the two facts but require three distinct sets. Three
suffice on this sample by numbering sets within each fact class. This is a
storage bound, not a discovered third legal criterion. A Boolean dispute flag
alone fails even for f005 versus f006. Keep occurrence identity, individual
attribution digests and alternatives; label sets do not replace them.

Next: prove the projection obstruction with typed finite witnesses, and model
a separate, versioned exception inventory. A disagreement is not by itself an
exception. Missing or contested coverage must still leave applicability pending.
