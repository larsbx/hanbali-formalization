# Hanbali formalization

A coordination and research programme for **source-grounded, finite and mechanically checked models** of Hanbali legal sciences. It is not a new authority for issuing rulings. The mathematical object is an explicit interpretation profile, together with its evidence and open obligations.

## Continuity with the existing programme

The established Usul–Fiqh–Deontic Circuits project owns the core research and its existing worklists. See the [upstream continuity register](docs/upstream-continuity.md) for the source-pinned correspondence of every new repository to the existing tracks, proof claims, and remaining obligations. These repositories are companion specializations, not a restarted or competing research programme.

The [first-milestone execution scaffold](docs/first-milestones.md) connects each specialist repository to a concrete issue, pinned reuse inputs, research prerequisites and acceptance controls. It records verification separately from source correspondence.

## Automation-first development

All pre-Alpha research, construction, proof search, replay and integration are automated. Unresolved source or interpretation questions are retained in a deferred docket; final human authentication of the frozen product and its outputs occurs only at the Alpha release gate. See the [automation contract](docs/alpha-automation.md).

## Architecture

| Layer | Repository | Responsibility |
|---|---|---|
| Algebra | [usul-al-fiqh-deontic-circuits](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/tree/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9) | Existing Islamic Deontic Algebra (IDA); five rulings, algebraic semantics, judgment/admission/derivation records and Hadith libraries |
| Entry point | [islamic-deontic-algebra](https://github.com/larsbx/islamic-deontic-algebra) | Thin navigation/reference to the canonical existing algebra, not a duplicate implementation |
| Kernel | [hanbali-formal-kernel](https://github.com/larsbx/hanbali-formal-kernel/tree/e3ab076964f3ce3f98ce5a7fe93c9cf5b276e09e) | Shared finite types, provenance, scope/coverage, evidence-sensitive selection and mechanically checked interfaces |
| Corpus | [hanbali-textual-corpus](https://github.com/larsbx/hanbali-textual-corpus) | Edition/locator/hash-level textual evidence and attribution; no invented excerpts |
| Ontology | [hanbali-juristic-ontology](https://github.com/larsbx/hanbali-juristic-ontology) | Stable vocabulary, identities and typed relations |
| Inference | [hanbali-legal-inference](https://github.com/larsbx/hanbali-legal-inference) | Candidate admission, guard evaluation, explicit policy/precedence certificates, unresolved outcomes |
| Domains | [faraid](https://github.com/larsbx/hanbali-faraid-research), [usul](https://github.com/larsbx/hanbali-usul-al-fiqh-research), [qawaid](https://github.com/larsbx/hanbali-qawaid-research), [muamalat](https://github.com/larsbx/hanbali-muamalat-research), [hadith/ilal](https://github.com/larsbx/hanbali-hadith-ilal-research), [tahrir](https://github.com/larsbx/hanbali-tahrir-al-madhhab-research), [Taymiyyan logic](https://github.com/larsbx/taymiyyan-logic-research) | Specialized models and correspondence obligations |

A domain consumes shared interfaces; it must not fork the IDA ruling carrier or silently fix a contested juristic precedence policy. The ontology and corpus are data producers; the inference layer does not decide source authenticity. The kernel may establish properties of the encoded objects, but the source-to-object correspondence is a separate obligation.

## Proof status

- **Proposed**: a named obligation or formal signature, not a theorem.
- **Encoded**: executable/modelled, not established to match a textual source.
- **Checked**: a theorem replayed with an exact revision and environment; does not establish textual adequacy.
- **Source-bound**: a reviewed mapping with edition-specific evidence and a stated domain.
- **Conditional**: assumptions remain visible, particularly completeness, absence of blockers and selection of interpretation.
- **Disputed/unknown**: retained as evidence, not coerced to a canonical result.

See [future tracks](docs/future-tracks.md) for optional specialization proposals. The [research protocol](docs/protocol.md) defines versioning and review gates. The [obligation register](docs/obligations.md) defines initial deliverables. The programme uses source pins, not a floating claim about the latest mathematical or juristic text.

No domain is claimed closed. A computation conditional on a fully specified profile is different from a complete, authoritative characterization of the school.

## Canonical upstream

The [existing IDA implementation](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/tree/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9) is pinned in [upstream-lock.json](upstream-lock.json) at `6df5be0b5d12bd36a0696a9052fc90b9b08e28e9` (Lean 4.34.1). It already includes question-indexed judgments, source/derivation records, registry admission and Hadith modules. This repository adds a distinct research contract; it does not duplicate those definitions or claim independent Lean verification.

