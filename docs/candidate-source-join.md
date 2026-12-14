# Provisional canonical act-source join

This independent integration step connects the actual canonical corpus index
from [textual corpus PR #2](https://github.com/larsbx/hanbali-textual-corpus/pull/2)
and the actual candidate kind index from
[ontology PR #2](https://github.com/larsbx/hanbali-juristic-ontology/pull/2).
It is **not contingent on merging the provisional research PRs**: it pins their
exact evidence/code revisions and verifies both regenerated index digests.
This does not override any of their pending hosted gates.

The input IDA repository revision is
`6df5be0b5d12bd36a0696a9052fc90b9b08e28e9`. The exact act reference, corpus lock
and ʿUmda chapter-record JSONL bytes independently reproduce pinned Git blob
and SHA-256 identities. The reproducible
[summary](../evidence/candidate-source-summary.json) records the precise
corpus/ontology worker revisions, input identity and joined index digest.

| Candidate metadata relationship | Count |
|---|---:|
| ACT-01 kinds | 34 |
| Existing chapter-record metadata rows | 207 |
| Exact candidate-to-record locus links | 44 |
| Distinct matched record IDs | 35 |
| Records linked to more than one candidate act | 6 |
| Source-lock pins matched | 3 |
| Methodological page-only candidate loci | 3 |
| Unreferenced records without pagination | 1 |
| Actual IDA SourceRefs issued | 0 |

For each candidate act, the join retains the full versioned ACT-01 kind,
definition digest and ordered roles; for each locus, the exact work, witness,
edition descriptor, locked byte count and hash, existing chapter record
identity, locator, inclusive page span and candidate mapping basis. Its
`recordLineSha256` hashes the *canonical JSONL metadata record line*, not a
passage of underlying primary-source bytes. The upstream record digest field
is retained separately and not recast as an IDA passage hash. Shared source
mentions do not prove equivalent act definitions. The three methodological
loci identify only pinned witness/page spans, so they are not supplied a
fabricated chapter record. The one unreferenced missing page span is retained
as an unresolved inventory gap instead of inventing a page.

The adapter cannot produce a real `SourceRef`: raw primary witness bytes,
exact half-open byte-range/passage hash and an explicit numeric source-ID
binding are all still necessary. Neither the existing chapter excerpts nor
their metadata are treated as independently authenticated primary witness
bytes. No excerpts or raw source text are exported in the result; source
rights and historical correspondence are unreviewed.

## Automated replay

CI checks out the exact three repositories/revisions, regenerates both
input indexes with their actual worker scripts, then independently matches
the act, registry lock and record metadata. Only the new metadata join and
its summary are exported. Eleven controls passed locally (including missing
record, changed page/locator/work/scope, modified input digest, source pin
mismatch, premature authority, duplicate identities, shared mentions,
unlocated record and non-minting of SourceRefs). The local run used retrieved
exact input blobs and previous locally generated indexes; hosted exact
checkout replay is separate and remains pending.

The joined output is a provisional source-indexed typed candidate package
for automated corpus modelling and ontology integration. The next
machine jobs acquire permitted witness bytes and establish passage byte
bounds and independent numeric source bindings. Final human authentication
is reserved for the [Alpha gate](https://github.com/larsbx/hanbali-formalization/issues/2).

## Exact-plan handoff

The [two partial reports](../evidence/source-join-worker-reports.json) advance
corpus model construction and provisional ontology integration. Separate
artifact receipts bind the shared join digest, both pinned upstream candidate
indexes and the exact previous worker receipts; no actual source proof status
is promoted. The [combined handoff](../evidence/source-join-worker-handoff.json)
replays all 14 candidate artifacts from the four exact report bundles without
mutating predecessor identities. The next corpus proof job is runnable; inference
integration still requires the shared-kernel replay stage. All subsequent
semantic proofs and authentication remain independent obligations. No release
is authorized.


## Prospective-base refresh

Coordinator automation PR #1 merged to `main` at
`8cc93bb6b4db3267b9617c41cec352ba8caa55fb` after this branch's original
hosted join run (`49199468154`). This evidence-only note triggers a fresh
pull-request prospective-merge replay against that exact current base. It
changes no candidate index, source locus, proof input, authority, admission, or
release claim.
