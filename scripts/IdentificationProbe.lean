import TaymiyyanLogic

namespace Hanbali.TaymiyyanLogic.Bounded
open Usul.IDA Usul.Cat Usul.Schema Usul.Qiyas

inductive Act where
  | firstCase | twinCase | lastCase
  deriving DecidableEq
inductive Feature where
  | seenA | seenB | unreachable
  deriving DecidableEq

def feature : Act → Feature
  | .firstCase | .twinCase => .seenA
  | .lastCase => .seenB

def carrier : List Act := [.firstCase, .twinCase, .lastCase]

theorem carrier_complete (a : Act) : a ∈ carrier := by cases a <;> decide

structure Observation where
  key : Derivation.ScopeKey
  row : Particular Act Bool

def known (rows : List Observation) : Known Act Bool := observed (rows.map Observation.row)

def Covered (rows : List Observation) : Prop :=
  ∀ a ∈ carrier, ∃ p ∈ known rows, feature p.1 = feature a

instance (rows : List Observation) : Decidable (Covered rows) := by
  unfold Covered
  infer_instance

inductive Result where
  | withheld | conflict | identified | underdetermined
  deriving DecidableEq

/-- Assessment only, for a nominated feature and finite Boolean answer space.
Identification is over existing cases, not arbitrary feature functions. -/
def check (key : Derivation.ScopeKey) (c : Hanbali.Coverage)
    (rows : List Observation) : Result :=
  if rows.all (fun r => decide (r.key = key)) then
    match reviewedFactorCheck c feature (rows.map Observation.row) with
    | none => .withheld
    | some false => .conflict
    | some true => if Covered rows then .identified else .underdetermined
  else .withheld

theorem reachable_identification_iff (rows : List Observation)
    (h : FactorsOn feature (known rows)) :
    (∀ H J : Act → Bool, Factors H feature → Agrees H (known rows) →
      Factors J feature → Agrees J (known rows) → H = J) ↔ Covered rows := by
  rw [extensions_unique_iff_attested h (by decide : false ≠ true)]
  exact ⟨fun h a _ => h a, fun h a => h a (carrier_complete a)⟩

theorem unseen_two_extensions (rows : List Observation) (h : FactorsOn feature (known rows))
    (a : Act) (miss : ∀ p ∈ known rows, feature p.1 ≠ feature a) :
    ∃ H J : Act → Bool, Factors H feature ∧ Agrees H (known rows) ∧
      Factors J feature ∧ Agrees J (known rows) ∧ H a ≠ J a := by
  obtain ⟨H, hH, hHa, hf⟩ := unattested_assignment h (fun _ => false)
  obtain ⟨J, hJ, hJa, ht⟩ := unattested_assignment h (fun _ => true)
  refine ⟨H, J, hH, hHa, hJ, hJa, ?_⟩
  rw [hf a miss, ht a miss]
  decide

theorem identified_checks_source_scope {key : Derivation.ScopeKey} {c : Hanbali.Coverage}
    {rows : List Observation} (h : check key c rows = .identified) :
    (rows.all (fun r => decide (r.key = key)) = true) ∧
      FactorsOn feature (known rows) ∧ Covered rows := by
  by_cases hb : rows.all (fun r => decide (r.key = key)) = true
  · cases he : reviewedFactorCheck c feature (rows.map Observation.row) with
    | none => simp [check, hb, he] at h
    | some passed =>
      cases passed with
      | false => simp [check, hb, he] at h
      | true =>
        by_cases hc : Covered rows
        · exact ⟨hb, positive_sound_on_observations _ _ _ he, hc⟩
        · simp [check, hb, he, hc] at h
  · simp [check, hb] at h

#print axioms reachable_identification_iff
#print axioms unseen_two_extensions
#print axioms identified_checks_source_scope

namespace Synthetic

def key : Derivation.ScopeKey :=
  ⟨9, Judgment.encodeQuestion .taklifi, ⟨1, ⟨true, true⟩, .legacy 7 .behavior, 11, 12, 13, 1, .ada⟩⟩
def source : Judgment.SourceRef :=
  ⟨1, List.replicate 32 0, 100, 8, 12, List.replicate 32 1⟩

def obs (a : Act) (b : Bool) : Observation := ⟨key, ⟨a,b,source,.attested⟩⟩

def h0 : Feature → Bool
  | .seenA => true
  | _ => false
def h1 : Feature → Bool
  | .seenA | .seenB => true
  | .unreachable => false

-- Two explicit fitting functions on the reachable cases (no cardinality claim).
#guard decide (h0 (feature .firstCase) = true ∧ h1 (feature .firstCase) = true)
#guard decide (h0 (feature .twinCase) = true ∧ h1 (feature .twinCase) = true)
#guard decide (h0 (feature .lastCase) ≠ h1 (feature .lastCase))

def encode : Result → String
  | .identified => "identified"
  | .underdetermined => "underdetermined"
  | .conflict => "conflict"
  | .withheld => "withheld"

def results : List String :=
  let a := obs .firstCase true
  let b := obs .twinCase true
  let c := obs .lastCase false
  let foreign := { key with scope := { key.scope with profileVersion := 2 } }
  [check key .certified [a,c], check key .certified [c,b,a],
   check key .certified [a,a,c], check key .certified [a,b],
   check key .certified [a,obs .twinCase false], check key .certified [a,obs .firstCase false,c],
   check key .certified [], check key .incomplete [a,c],
   check key .certified [{ a with key := foreign },c],
   check key .certified [{ a with row := { a.row with status := .contested } },c],
   check key .certified [{ a with row := { a.row with source := { source with passageEnd := 101 } } },c],
   check key .certified [c], check key .certified [obs .firstCase false,obs .lastCase false]].map encode

#eval IO.println (String.intercalate ";" results)

end Synthetic
end Hanbali.TaymiyyanLogic.Bounded
