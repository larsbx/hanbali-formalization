# Autonomous construction until Alpha

The entire development cycle is automated; final product and output authentication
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
It does **not** execute document extraction, theorem discovery, or a remote worker;
those are individual worker assignments described in the emitted plan.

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
must be performed outside this planner by the authorized reviewer of the exact
frozen package and outputs. A partial package may be rejected or narrowed.

## Checks

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The controls exercise parallel initial work, partial evidence, failed work,
missing/stale predecessors, forged/repeated reports, altered artifacts, path
escape and a fully synthetic 68-job handoff that still cannot authorize release.
The synthetic handoff is not evidence that the real research product is complete.
