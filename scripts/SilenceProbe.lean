import HanbaliUsul

namespace Hanbali.UsulTheory.BoundedSilence

open Usul.IDA

inductive Finding where
  | silent | unresolved | explicit | conflicting
  deriving DecidableEq

structure Passage where
  id : Nat
  source : Judgment.SourceRef
  finding : Finding

structure Inventory where
  key : Derivation.ScopeKey
  coverage : CoverageReceipt
  scopeReceipt : ScopeClassificationReceipt
  passages : List Passage

/-- Receipt checks are finite and relative to the supplied inventory. They
neither authenticate narration nor assert M16 completion-history exhaustivity. -/
def Bound (request : Derivation.ScopeKey) (i : Inventory) : Prop :=
  request = i.key ∧ request.questionCode = Judgment.encodeQuestion .taklifi ∧
  verifiedDomain i.scopeReceipt = some request.scope.domain ∧
  i.passages.map Passage.id = i.coverage.declaredRules ∧
  i.passages.map Passage.source = i.scopeReceipt.sources ∧
  (i.passages.map Passage.source).Nodup ∧ assessmentCoverage i.coverage = .certified

instance (request : Derivation.ScopeKey) (i : Inventory) : Decidable (Bound request i) := by
  unfold Bound
  infer_instance

/-- An explicit report is not evaluated in this silence-only stage.
A conflict in a bound review cannot silently become a default. -/
def assessInventory (request : Derivation.ScopeKey) (i : Inventory) : Assessment :=
  if Bound request i then
    if i.passages.any (fun p => p.finding == .conflicting) then .conflict
    else if i.passages.all (fun p => p.finding == .silent) then
      assess i.coverage i.scopeReceipt .sourceSilence
    else .pending
  else .pending

theorem unbound_pending (request : Derivation.ScopeKey) (i : Inventory)
    (h : ¬ Bound request i) : assessInventory request i = .pending := by
  simp [assessInventory, h]

theorem bound_conflict (request : Derivation.ScopeKey) (i : Inventory)
    (h : Bound request i) (hc : i.passages.any (fun p => p.finding == .conflicting) = true) :
    assessInventory request i = .conflict := by
  simp [assessInventory, h, hc]

theorem candidate_requires_inventory {request : Derivation.ScopeKey} {i : Inventory} {r : Usul.Hukm}
    (h : assessInventory request i = .candidate r) :
    Bound request i ∧ (i.passages.all (fun p => p.finding == .silent) = true) ∧
      i.coverage.Valid ∧ i.scopeReceipt.Valid := by
  by_cases hb : Bound request i
  · by_cases hc : i.passages.any (fun p => p.finding == .conflicting) = true
    · simp [assessInventory, hb, hc] at h
    · by_cases ha : i.passages.all (fun p => p.finding == .silent) = true
      · have hh : assess i.coverage i.scopeReceipt .sourceSilence = .candidate r := by
          simpa [assessInventory, hb, hc, ha] using h
        exact ⟨hb, ha, candidate_requires_valid_receipts _ _ _ _ hh⟩
      · simp [assessInventory, hb, hc, ha] at h
  · simp [assessInventory, hb] at h

/-- Only a taklifi constraint; no validity payload or registry receipt. -/
def asConstraint : Assessment → Option Constraint
  | .candidate h => some (Constraint.singleton h)
  | _ => none

theorem constraint_requires_binding {request : Derivation.ScopeKey} {i : Inventory}
    {c : Constraint} (h : asConstraint (assessInventory request i) = some c) :
    Bound request i ∧ ∃ r, assessInventory request i = .candidate r ∧ c = Constraint.singleton r := by
  have fromCandidate : ∀ r, assessInventory request i = .candidate r →
      Constraint.singleton r = c → Bound request i ∧
      ∃ r, assessInventory request i = .candidate r ∧ c = Constraint.singleton r :=
    fun r hr hc => ⟨(candidate_requires_inventory hr).1, r, hr, hc.symm⟩
  cases ha : assessInventory request i with
  | pending => simp [ha, asConstraint] at h
  | conflict => simp [ha, asConstraint] at h
  | candidate r =>
    have he : Constraint.singleton r = c := by simpa [ha, asConstraint] using h
    have result := fromCandidate r ha he
    simpa only [ha] using result

#print axioms constraint_requires_binding
#print axioms unbound_pending
#print axioms bound_conflict
#print axioms candidate_requires_inventory

namespace Synthetic

def key (d : Usul.Domain) : Derivation.ScopeKey :=
  ⟨5, Judgment.encodeQuestion .taklifi, ⟨1, ⟨true, true⟩, .legacy 7 .behavior, 11, 12, 13, 1, d⟩⟩

def altSource : Judgment.SourceRef :=
  { syntheticSource with passageStart := 14, passageEnd := 18 }

def passages (f g : Finding) : List Passage := [⟨1, syntheticSource, f⟩, ⟨2, altSource, g⟩]

def fixture (d : Usul.Domain) (f g : Finding) : Inventory :=
  ⟨key d, completeCoverage, { adaScope with domain := some d, sources := [syntheticSource, altSource] },
   passages f g⟩

def findings : List Finding := [.silent, .unresolved, .explicit, .conflicting]

def encode : Assessment → String
  | .pending => "pending"
  | .conflict => "conflict"
  | .candidate .mubah => "candidate-mubah"
  | .candidate .haram => "candidate-haram"
  | .candidate _ => "unexpected"

def trace : List String :=
  let valid := ([Usul.Domain.ada, .ibada].flatMap fun d =>
    findings.flatMap fun f => findings.map fun g => assessInventory (key d) (fixture d f g))
  let i := fixture .ada .silent .silent
  let k := key .ada
  let wad := { k with questionCode := Judgment.encodeQuestion (.wadi .validity) }
  let dupe := { i with passages := [⟨1, syntheticSource, .silent⟩, ⟨2, syntheticSource, .silent⟩] }
  let dupeScope := { i.scopeReceipt with sources := [syntheticSource, syntheticSource] }
  let attacks := [
    assessInventory { k with scope := { k.scope with profileVersion := 2 } } i,
    assessInventory { k with scope := { k.scope with time := 99 } } i,
    assessInventory { k with questionId := 6 } i,
    assessInventory wad { i with key := wad },
    assessInventory k { i with scopeReceipt := { i.scopeReceipt with domain := some .ibada } },
    assessInventory k { i with passages := [] },
    assessInventory k { i with passages := [⟨1, syntheticSource, .silent⟩] },
    assessInventory k { i with coverage := { i.coverage with replayedExceptions := [] } },
    assessInventory k { dupe with scopeReceipt := dupeScope },
    assessInventory k { i with passages := [⟨1, altSource, .silent⟩, ⟨2, syntheticSource, .silent⟩] }]
  (valid ++ attacks).map encode

#eval IO.println (String.intercalate ";" trace)

end Synthetic
end Hanbali.UsulTheory.BoundedSilence
