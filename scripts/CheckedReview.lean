import HanbaliFormalKernel

/- HB-F01/F05. A conditional workflow filter, not registry admission.
The caller supplies the active registry, authorized reviewers and exact catalogue.
This file never adds to any of them. -/
namespace Hanbali.CheckedReview

open Usul.IDA.Judgment

structure Row where
  request : Request
  reviewer : Nat
  status : EvidenceStatus
  deriving DecidableEq

structure Context where
  registry : Registry
  reviewers : List Nat
  version : Nat
  question : Nat
  scope : Hanbali.Scope
  catalogue : List Row

def inventory (ctx : Context) (rows : List Row) : FiniteCoverageReceipt Row Nat :=
  ⟨ctx.version, ctx.catalogue, rows, [], []⟩

def live (ctx : Context) (r : Row) : Bool :=
  match validate ctx.registry r.request with
  | .accepted _ => true
  | .rejected _ => false

def eligible (ctx : Context) (r : Row) : Bool :=
  decide (r.request.record.questionCode = ctx.question ∧
          r.request.record.scope = ctx.scope ∧
          r.reviewer ∈ ctx.reviewers ∧ r.status = .attested) && live ctx r

def Ready (ctx : Context) (rows : List Row) : Prop :=
  verifyCoverage (inventory ctx rows) = .certified ∧ rows ≠ [] ∧
  (rows.map fun r => r.request.entryId).Nodup ∧ rows.all (eligible ctx) = true

instance (ctx : Context) (rows : List Row) : Decidable (Ready ctx rows) := by
  unfold Ready
  infer_instance

def candidate (r : Row) : Candidate Nat :=
  ⟨r.request.record.answerCode, r.request.record.provenance.source, r.status⟩

/-- Compare encoded answers only for the same question and scope.
    None is refusal; a downstream conflict is not a selection. -/
def review (ctx : Context) (rows : List Row) : Option (Hanbali.Outcome Nat) :=
  if Ready ctx rows then some (resolveCandidates (rows.map candidate)) else none

theorem ready_of_result {ctx : Context} {rows : List Row} {out : Hanbali.Outcome Nat}
    (h : review ctx rows = some out) : Ready ctx rows := by
  unfold review at h
  split at h
  · assumption
  · contradiction

theorem exact_catalogue {ctx : Context} {rows : List Row} {out : Hanbali.Outcome Nat}
    (h : review ctx rows = some out) :
    ctx.version ≠ 0 ∧ ctx.catalogue = rows ∧ rows ≠ [] := by
  have hr := ready_of_result h
  have hv := (verifyCoverage_certified_iff _).mp hr.1
  exact ⟨hv.1, hv.2.2.2.2.2.1, hr.2.1⟩

theorem row_sound {ctx : Context} {rows : List Row} {out : Hanbali.Outcome Nat}
    (h : review ctx rows = some out) (r : Row) (hm : r ∈ rows) :
    (r.request.record.questionCode = ctx.question ∧ r.request.record.scope = ctx.scope ∧
     r.reviewer ∈ ctx.reviewers ∧ r.status = .attested) ∧
    r.request.snapshot = ctx.registry.snapshot ∧
    ∃ entry, matchingEntries ctx.registry r.request.entryId = [entry] ∧
      entry.status = .admitted ∧ entry.record = r.request.record := by
  have he := List.all_eq_true.mp (ready_of_result h).2.2.2 r hm
  unfold eligible at he
  obtain ⟨hs, hl⟩ := Bool.and_eq_true_iff.mp he
  unfold live at hl
  cases hv : validate ctx.registry r.request with
  | rejected reason => simp [hv] at hl
  | accepted receipt =>
    exact ⟨of_decide_eq_true hs, (accepted_snapshot hv).2, accepted_unique_admitted hv⟩

theorem removed_reviewer {ctx : Context} {rows : List Row} (r : Row)
    (hm : r ∈ rows) (hr : r.reviewer ∉ ctx.reviewers) : review ctx rows = none := by
  cases h : review ctx rows with
  | none => rfl
  | some out => exact False.elim (hr (row_sound h r hm).1.2.2.1)

theorem stale_snapshot {ctx : Context} {rows : List Row} (r : Row)
    (hm : r ∈ rows) (hs : r.request.snapshot ≠ ctx.registry.snapshot) :
    review ctx rows = none := by
  cases h : review ctx rows with
  | none => rfl
  | some out => exact False.elim (hs (row_sound h r hm).2.1)

#print axioms ready_of_result
#print axioms exact_catalogue
#print axioms row_sound
#print axioms removed_reviewer
#print axioms stale_snapshot

/- Only the upstream synthetic fixtures are used below. -/
def sample : Row := ⟨syntheticRequest 0, 7, .attested⟩
def base : Context :=
  ⟨syntheticRegistry 0 .admitted, [7], 1, 0, (syntheticBaseline 0).scope, [sample]⟩

def forged : Row :=
  let raw := sample.request.record
  let src := { raw.provenance.source with passageHash := List.replicate 32 1 }
  let changed := { raw with provenance := { raw.provenance with source := src } }
  { sample with request := { sample.request with record := changed } }

#guard decide (review base [sample] = some (.selected 16 [candidate sample]))
#guard decide (review base [] = none)
#guard decide (review { base with version := 0 } [sample] = none)
#guard decide (review { base with catalogue := [sample, sample] } [sample, sample] = none)
#guard decide (review { base with question := 1 } [sample] = none)
#guard decide (review { base with catalogue := [forged] } [forged] = none)
#guard decide (review { base with registry := ⟨1, []⟩ } [sample] = none)
#guard decide (review { base with registry :=
    ⟨1, [syntheticEntry 0 .admitted, syntheticEntry 0 .admitted]⟩ } [sample] = none)

-- Exhaust the product of five independent switches; bit zero changes
-- the current snapshot, not the original request.
def trial (i : Nat) : Bool :=
  let row := { sample with status := if i.testBit 4 then .contested else .attested }
  let entry := syntheticEntry 0 (if i.testBit 1 then .revoked else .admitted)
  let ctx := { base with
    registry := ⟨if i.testBit 0 then 2 else 1, [entry]⟩
    reviewers := if i.testBit 2 then [] else [7]
    scope := { base.scope with profileVersion := if i.testBit 3 then 2 else 1 }
    catalogue := [row] }
  (review ctx [row]).isSome

#eval (List.range 32).filter trial

end Hanbali.CheckedReview
