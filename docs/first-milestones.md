# First-milestone execution scaffold

Snapshot: December 13, 2026. This is a research backlog and observed verification baseline, not a release or an accepted school profile.

The [machine-readable register](../research-tracks.json) records the exact existing source pins, seed revisions, concrete next obligations, issue links, research prerequisites and adversarial controls. Its prerequisite relation is **research sequencing**, not an installation dependency graph. The existing IDA repository remains canonical. No duplicated corpus or ruling carrier is added.

| Track | First work item | Seed hosted verification | Repair |
|---|---|---|---|
| [hanbali-formal-kernel](https://github.com/larsbx/hanbali-formal-kernel/tree/e3ab076964f3ce3f98ce5a7fe93c9cf5b276e09e) | [HB-F01/F05: Bind finite coverage and candidate review to exact IDA evidence](https://github.com/larsbx/hanbali-formal-kernel/issues/2) | [failure](https://github.com/larsbx/hanbali-formal-kernel/actions/runs/49050923303) | [PR](https://github.com/larsbx/hanbali-formal-kernel/pull/1), pending when recorded |
| [hanbali-textual-corpus](https://github.com/larsbx/hanbali-textual-corpus/tree/9f3254fe7334b925c29dfc293685fa53653ee5b3) | [HB-F02: Bind passage witnesses to the canonical corpus registry](https://github.com/larsbx/hanbali-textual-corpus/issues/1) | [success](https://github.com/larsbx/hanbali-textual-corpus/actions/runs/49051101581) | not needed |
| [hanbali-juristic-ontology](https://github.com/larsbx/hanbali-juristic-ontology/tree/67ff83b1c03abb16e4a40582b75ab5ee0632e519) | [HB-F03: Use canonical typed act IDs and versioned role signatures](https://github.com/larsbx/hanbali-juristic-ontology/issues/1) | [success](https://github.com/larsbx/hanbali-juristic-ontology/actions/runs/49051099362) | not needed |
| [hanbali-legal-inference](https://github.com/larsbx/hanbali-legal-inference/tree/034af0d6f669f8a4903d3ee4439d79bf90dfa30a) | [HB-F04: Formalize finite scoped precedence without silent conflict resolution](https://github.com/larsbx/hanbali-legal-inference/issues/1) | [success](https://github.com/larsbx/hanbali-legal-inference/actions/runs/49051128136) | not needed |
| [hanbali-faraid-research](https://github.com/larsbx/hanbali-faraid-research/tree/13602bd5acf20c5b40ab1696b461cfd1f1359848) | [FAR-01: Scaffold net-estate and exact heir-eligibility model](https://github.com/larsbx/hanbali-faraid-research/issues/2) | [failure](https://github.com/larsbx/hanbali-faraid-research/actions/runs/49051166020) | [PR](https://github.com/larsbx/hanbali-faraid-research/pull/1), pending when recorded |
| [hanbali-usul-al-fiqh-research](https://github.com/larsbx/hanbali-usul-al-fiqh-research/tree/11922fbeabe3265eb8366c1ebc0deef4f208672c) | [USUL-01: Source-silence coverage certificates over existing IDA judgment scopes](https://github.com/larsbx/hanbali-usul-al-fiqh-research/issues/2) | [failure](https://github.com/larsbx/hanbali-usul-al-fiqh-research/actions/runs/49051167386) | [PR](https://github.com/larsbx/hanbali-usul-al-fiqh-research/pull/1), pending when recorded |
| [hanbali-qawaid-research](https://github.com/larsbx/hanbali-qawaid-research/tree/ac9f45e397a046ad32dc7ea2a4a06c1d28925d85) | [QAW-01: Reuse the M8 maxim/exception worklist in one scoped applicability pilot](https://github.com/larsbx/hanbali-qawaid-research/issues/2) | [failure](https://github.com/larsbx/hanbali-qawaid-research/actions/runs/49051162809) | [PR](https://github.com/larsbx/hanbali-qawaid-research/pull/1), pending when recorded |
| [hanbali-muamalat-research](https://github.com/larsbx/hanbali-muamalat-research/tree/5bfd94aa8c12c3c8c5860772d82b9a6934b62476) | [MUA-01: Typed contract lifecycle and conditional consent screening](https://github.com/larsbx/hanbali-muamalat-research/issues/2) | [failure](https://github.com/larsbx/hanbali-muamalat-research/actions/runs/49051192025) | [PR](https://github.com/larsbx/hanbali-muamalat-research/pull/1), pending when recorded |
| [hanbali-hadith-ilal-research](https://github.com/larsbx/hanbali-hadith-ilal-research/tree/031e6b243a9e196f4123e2c7dee0e3d6529ea4f5) | [HIL-01: Witness-bound narrator and transmission-edge identity](https://github.com/larsbx/hanbali-hadith-ilal-research/issues/2) | [failure](https://github.com/larsbx/hanbali-hadith-ilal-research/actions/runs/49051210059) | [PR](https://github.com/larsbx/hanbali-hadith-ilal-research/pull/1), pending when recorded |
| [hanbali-tahrir-al-madhhab-research](https://github.com/larsbx/hanbali-tahrir-al-madhhab-research/tree/3967880fddde921eb9a240952dd3d783de93e364) | [TAH-01/02: Issue-indexed attribution and source-bound precedence certificates](https://github.com/larsbx/hanbali-tahrir-al-madhhab-research/issues/2) | [failure](https://github.com/larsbx/hanbali-tahrir-al-madhhab-research/actions/runs/49051205992) | [PR](https://github.com/larsbx/hanbali-tahrir-al-madhhab-research/pull/1), pending when recorded |
| [taymiyyan-logic-research](https://github.com/larsbx/taymiyyan-logic-research/tree/762eeb0a9ca5e2e46d92655d3c37964f5c1621ad) | [TAY-02/03: Bind finite observational identifiability to IDA-01](https://github.com/larsbx/taymiyyan-logic-research/issues/2) | [failure](https://github.com/larsbx/taymiyyan-logic-research/actions/runs/49051207698) | [PR](https://github.com/larsbx/taymiyyan-logic-research/pull/1), pending when recorded |

## Verification boundaries

Eight Lean-bearing seed workflows failed before compilation (missing Lake manifest). The repair migrates to explicit cold Lake builds and strict rechecks; 44 named local proof endpoints have been replayed from exact seed source blobs against local copies of pinned dependencies. The new hosted gates check dependency Git revisions and axiom receipts at the PR head. Their outcomes remain pending in this snapshot; never substitute the local result for a clean remote build. Three structural seed workflows already succeeded. The IDA façade succeeded independently and is not changed.

The source references are exact upstream path/blob identities, not an appraisal of source passages, nor claims that the upstream theorem set is all checked. Every new milestone is still proposed. For machine-check status, record the declared finite scope, exact proof/replay receipts, independent controls and provisional source-to-model mappings. Human assessment of those mappings and all unresolved source/research obligations is deferred to a single consolidated Alpha authentication docket, as required by the [automation-first protocol](protocol.md).

## Reproduction

```sh
python3 scripts/check_research_tracks.py
python3 -m unittest discover -s tests -p test_research_tracks.py -v
```

Optionally, check exact seed HEADs and upstream blob identities against real local Git checkouts, with each directory named after the repository:

```sh
python3 scripts/check_research_tracks.py --checkout-root /path/to/checkouts
```

This optional command checks Git-object identity, not theorem truth, and will reject newer checkouts instead of silently treating them as the pinned snapshot.

