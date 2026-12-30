# Autonomous construction until Alpha

The full development cycle is intended to run unattended; final product and output authentication
is deferred to Alpha. The pre-Alpha pipeline is deliberately **provisional**:
it can build usable models, produce formal proofs and run independent checks
without asserting that a human has authenticated their historical or juristic
interpretations.

## Execution graph

Every specialist track has six machine worker stages:

1. Acquire exact pinned source bytes, identities, and gaps.
2. Extract candidate readings, entities and relations.
3. Generate typed models against the existing IDA interfaces.
4. Search for proofs or countermodels and record unclosed obligations.
5. Replay Lean, scoped axiom and independent executable controls.
6. Integrate provisional domain packages against the shared interfaces.

Eleven tracks start acquisition independently. Research prerequisites constrain
the integration stage only, so specialists can continue developing candidate
models against the pinned seed interfaces while upstream work proceeds.
Two global jobs assemble a frozen product and independently replay its outputs.

## Executable orchestration contract

```sh
python3 scripts/plan_alpha.py --out build/alpha
```

This deterministically emits an automation plan and current Alpha handoff packet.
This plan-only command does **not** execute document extraction, theorem discovery, or a remote worker; those are individual worker assignments described in the emitted plan. The initial source-input worker below is executable; remaining stages use the same worker report contract.

Workers submit a report JSON with the plan digest and one row per completed,
partial or failed job. Each report is tied to its artifact bytes, revision
descriptor, exact prerequisite report digests and limitations. For example,
a partial acquisition result records its missing witness and still allows
candidate extraction. A failed result is explicitly requeued and does not
unblock dependent work. A changed prerequisite invalidates stale downstream work.

```json
{
  "planDigest": "<exact plan digest>",
  "jobs": [
    {
      "jobId": "hanbali-textual-corpus:acquire",
      "result": "partial",
      "revision": "<40-character exact worker-revision descriptor>",
      "artifact": "corpus/acquire.json",
      "sha256": "<SHA-256 of artifact bytes>",
      "dependencyReceipts": {},
      "limitations": ["edition not authenticated"]
    }
  ]
}
```

The example is a schema illustration, not a real receipt. Process actual reports:

```sh
python3 scripts/plan_alpha.py --reports reports.json --artifacts worker-output --out build/alpha
```

The planner checks actual artifact bytes, dependency identity, plan scope and
receipt consistency. Its verified hashes do not authenticate worker identity,
prove that a worker performed the claimed experiment, or establish source
truth. Exact-head proof audits and independent reruns remain separate evidence.

### Deferred research and human review

Record each unverified interpretation, source gap, exception, competing reading,
unclosed proof or failed control in the work artifact and its limitations.
Partial reports can feed provisional construction; unsupported outcomes must be
withheld, marked conditional, or excluded from the release scope. Genuine build
or safety failures are automatically triaged and retried; never label a failed
check as passed.

Once all jobs report candidate artifacts (including explicitly partial artifacts)
the state becomes candidate-assembled-awaiting-alpha-authentication. This is a
**review handoff**, not a declaration of Alpha readiness, verification of the
full school, or permission to publish. The packet binds all artifact and
prerequisite digests and includes the consolidated human-review docket. Every
state sets releaseAuthorized to false; final authorization and authentication
are tracked in the [single Alpha release issue](https://github.com/larsbx/hanbali-formalization/issues/2) and must be performed outside this planner by the authorized reviewer of the exact
frozen package and outputs. A partial package may be rejected or narrowed.

## Automated initial acquisition worker

The CI workflow checks out the exact pinned canonical IDA revision (not a floating
branch), verifies every referenced Git blob against the lock, hashes the actual
bytes, and emits a partial source-input artifact for each of the eleven tracks:

```sh
python3 scripts/acquire_seed_inputs.py --checkout /path/to/pinned/upstream \
  --worker-revision "$(git rev-parse HEAD)" --out build/alpha/acquired
```

This worker records byte identity without redistributing third-party primary-text
bytes or authenticating their underlying historical provenance. It emits the
actual worker reports and then replans: the eleven extraction jobs become ready
without human authentication. The remaining automated stages are explicit worker
assignments; this initial implementation is not a complete autonomous proof or
historical-source extraction engine.

## Checks

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The controls exercise parallel initial work, partial evidence, failed work,
missing/stale predecessors, forged/repeated reports, altered artifacts, path
escape and a fully synthetic 68-job handoff that still cannot authorize release.
The synthetic handoff is not evidence that the real research product is complete.

## Scoped research freeze and output replay

The candidate is a research replay package, not an executable ruling service.
Its manifest binds the exact coordinator revision/tree and tracked file Git
objects, the canonical IDA checkout, all eleven domain revisions, the
provisional evidence directory, the withheld output corpus, and the deferred
review docket. The corpus contains the 285 fixture and excerpt rows; the
kernel's authority-free synthetic report is evidence rather than a ruling row.
Primary text bytes remain at the pinned sources. The package does not claim
source, edition or proposition authenticity.

The producer and fresh proof jobs stay separate. The proof replay job seals
the assembled package by digest. A third runner uses the exact checked-out
scripts and independent producer artifacts to recompute the integrations and
compare the serialized outputs and docket without running downloaded code.
Final planner reports are external to the frozen manifest to avoid a digest
cycle. The hosted workflow retains research artifact and receipt manifests;
it does not publish an Alpha package or a release.

No automated approval is possible. The authorization flag remains false even
after successful output replay. The exact frozen candidate is reviewable only
for the stated research scope; every tracked output stays withheld.
