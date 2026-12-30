import HanbaliLegalInference
import Usul.Reconcile

namespace Hanbali.Tahrir.Provisional
open Usul.IDA
open Hanbali.LegalInference

inductive ReadingKind where
  | riwaya | wajh
  deriving DecidableEq

structure Attribution where
  key : Derivation.ScopeKey
  holder : Nat
  position : Nat
  edition : Nat
  reading : ReadingKind
  label : Usul.Reconcile.Grade
  passage : Judgment.SourceRef
  status : Hanbali.EvidenceStatus

structure Precedence where
  key : Derivation.ScopeKey
  policy : Nat
  pair : Nat × Nat
  passage : Judgment.SourceRef
  status : Hanbali.EvidenceStatus

structure Input where
  key : Derivation.ScopeKey
  policy : Nat
  roster : List Nat
  ranks : Nat → Nat
  edges : List Precedence
  coverage : Hanbali.Coverage

def AttributionBound (i : Input) (r : Attribution) : Prop :=
  r.key = i.key ∧ r.position ∈ i.roster ∧ r.holder ≠ 0 ∧ r.edition ≠ 0 ∧
  r.passage.WellFormed ∧ r.status = .attested

instance (i : Input) (r : Attribution) : Decidable (AttributionBound i r) := by
  unfold AttributionBound
  infer_instance

def PrecedenceBound (i : Input) (e : Precedence) : Prop :=
  e.key = i.key ∧ e.policy = i.policy ∧ e.passage.WellFormed ∧ e.status = .attested

instance (i : Input) (e : Precedence) : Decidable (PrecedenceBound i e) := by
  unfold PrecedenceBound
  infer_instance

/-- The roster and precedence witnesses are supplied, not inferred from
attribution grades or counts. Coverage is an explicit fixture assumption. -/
def Ready (i : Input) (rows : List Attribution) : Prop :=
  i.coverage = .certified ∧ i.policy ≠ 0 ∧ i.roster ≠ [] ∧
  (∀ row ∈ rows, AttributionBound i row) ∧
  (∀ pos ∈ i.roster, (rows.any fun row => row.position == pos) = true) ∧
  ∀ edge ∈ i.edges, PrecedenceBound i edge

instance (i : Input) (rows : List Attribution) : Decidable (Ready i rows) := by
  unfold Ready
  infer_instance

def compare (i : Input) (rows : List Attribution) : Decision :=
  if Ready i rows then graphDecision i.roster (i.edges.map Precedence.pair) i.ranks
  else .withheld

theorem copied_row_invariant (i : Input) (row : Attribution) (rows : List Attribution) :
    compare i (row :: row :: rows) = compare i (row :: rows) := by
  have mem (r : Attribution) : r ∈ row :: row :: rows ↔ r ∈ row :: rows := by
    simp only [List.mem_cons, ← or_assoc, or_self]
  have any (p : Attribution → Bool) :
      (row :: row :: rows).any p = (row :: rows).any p := by
    cases hp : p row <;> simp [List.any_cons, hp]
  simp only [compare, Ready, mem, any]

theorem unique_requires_bound_inputs {i : Input} {rows : List Attribution} {pos : Nat}
    (h : compare i rows = .uniqueMaximal pos) : Ready i rows := by
  by_cases hr : Ready i rows
  · exact hr
  · simp [compare, hr] at h

theorem bound_comparison {i : Input} {rows : List Attribution} (h : Ready i rows) :
    compare i rows = graphDecision i.roster (i.edges.map Precedence.pair) i.ranks := by
  simp [compare, h]

#print axioms copied_row_invariant
#print axioms unique_requires_bound_inputs
#print axioms bound_comparison

namespace Synthetic

def key : Derivation.ScopeKey :=
  ⟨9, Judgment.encodeQuestion .taklifi, ⟨1, ⟨true, true⟩, .legacy 7 .behavior, 11, 12, 13, 1, .ada⟩⟩
def source : Judgment.SourceRef :=
  ⟨1, List.replicate 32 0, 100, 8, 12, List.replicate 32 1⟩
def rowA : Attribution := ⟨key, 1, 31, 1, .riwaya, .nass, source, .attested⟩
def rowB : Attribution := ⟨key, 2, 32, 2, .wajh, .tashih, source, .attested⟩
def edge : Precedence := ⟨key, 2, (31,32), source, .attested⟩
def seed : Input := ⟨key, 2, [31,32], (fun a => if a = 31 then 0 else 1), [edge], .certified⟩

def encode : Decision → String
  | .uniqueMaximal a => "u:" ++ toString a
  | .incomparableMaxima xs => "i:" ++ String.intercalate "," (xs.map toString)
  | .cyclic => "cycle"
  | .malformed => "malformed"
  | .withheld => "withheld"
  | _ => "unexpected"

def results : List String :=
  let rows := [rowA,rowB]
  let wrongIssue := { key with questionId := 10 }
  let wrongProfile := { key with scope := { key.scope with profileVersion := 2 } }
  [compare seed rows,
   compare seed [rowA,rowA,rowB],
   compare seed [{ rowA with passage := { source with sourceId := 2 } },rowA,rowB],
   compare { seed with roster := [32,31] } [rowB,rowA],
   compare seed [{ rowA with label := .tashih },rowB],
   compare { seed with edges := [] } rows,
   compare { seed with edges := [edge,{ edge with pair := (32,31) }] } rows,
   compare { seed with edges := [edge,edge] } rows,
   compare { seed with edges := [{ edge with status := .unreviewed }] } rows,
   compare { seed with edges := [{ edge with policy := 3 }] } rows,
   compare { seed with edges := [{ edge with key := wrongProfile }] } rows,
   compare seed [{ rowA with key := wrongIssue },rowB],
   compare seed [{ rowA with key := wrongProfile },rowB],
   compare seed [rowA],
   compare seed [{ rowA with status := .contested },rowB],
   compare seed [{ rowA with edition := 0 },rowB],
   compare seed [{ rowA with passage := { source with passageEnd := 101 } },rowB],
   compare { seed with coverage := .incomplete } rows,
   compare { seed with edges := [{ edge with pair := (32,31) }] } rows,
   compare { seed with edges := [] } [{ rowA with label := .tashih },rowB]].map encode

#eval IO.println (String.intercalate ";" results)

end Synthetic
end Hanbali.Tahrir.Provisional
