import HanbaliHadithIlal

namespace Hanbali.HadithIlal.WitnessBinding

/-- Names are descriptive labels, not keys. The finite IDs in the fixtures
are synthetic; no bridge to historical people is claimed. -/
structure Narrator where
  id : Nat
  display : String
  deriving DecidableEq

structure ReportKey where
  id : Nat
  passage : Hanbali.SourceRef
  deriving DecidableEq

structure Claim where
  report : ReportKey
  fromId : Nat
  toId : Nat
  link : _root_.Hadith.Link
  deriving DecidableEq

structure Edge where
  claim : Claim
  witnessed : Claim
  proofSource : Hanbali.SourceRef
  status : Hanbali.EvidenceStatus

def Edge.Bound (e : Edge) : Prop :=
  e.claim = e.witnessed ∧ e.status = .attested ∧ e.proofSource.WellFormed

instance (e : Edge) : Decidable e.Bound := by
  unfold Edge.Bound
  infer_instance

def Edge.pair (e : Edge) : Nat × Nat := (e.claim.fromId, e.claim.toId)

def pathPairs (ids : List Nat) : List (Nat × Nat) := ids.zip (ids.drop 1)

structure Route where
  key : ReportKey
  path : List Narrator
  edges : List Edge
  defect : _root_.Hadith.ClassicalCriteria.Finding

def Ready (r : Route) : Prop :=
  r.key.passage.WellFormed ∧ r.edges.isEmpty = false ∧ (r.path.map Narrator.id).Nodup ∧
  r.edges.map Edge.pair = pathPairs (r.path.map Narrator.id) ∧
  (∀ e ∈ r.edges, e.claim.report = r.key ∧ e.Bound) ∧ r.defect = .established

instance (r : Route) : Decidable (Ready r) := by
  unfold Ready
  infer_instance

/-- Only a conditional upstream chain score. The defect field records a
supplied finding of freedom from a disqualifying defect, not a proof of it. -/
def score (p : _root_.Hadith.Policy) (coverage : Hanbali.Coverage) (r : Route) :
    Option _root_.Hadith.Verdict :=
  if Ready r then
    reviewedChainScore p coverage (r.edges.map fun e => ⟨e.claim.link, e.proofSource, e.status⟩)
  else none

theorem score_requires_binding {p : _root_.Hadith.Policy} {c : Hanbali.Coverage}
    {r : Route} {v : _root_.Hadith.Verdict} (h : score p c r = some v) : Ready r := by
  by_cases hr : Ready r
  · exact hr
  · simp [score, hr] at h

theorem score_binds_each_edge {p : _root_.Hadith.Policy} {c : Hanbali.Coverage}
    {r : Route} {v : _root_.Hadith.Verdict} (h : score p c r = some v)
    (e : Edge) (he : e ∈ r.edges) : e.claim.report = r.key ∧ e.Bound :=
  (score_requires_binding h).2.2.2.2.1 e he

theorem unresolved_defect_withheld (p : _root_.Hadith.Policy) (c : Hanbali.Coverage)
    (r : Route) (h : r.defect = .unresolved) : score p c r = none := by
  have hr : ¬ Ready r := fun ready => by
    have hd := ready.2.2.2.2.2
    rw [h] at hd
    contradiction
  simp [score, hr]

/-- In this fixture convention the first narrator labels a pivot. Upstream
supports deduplicates the pivot IDs; it does not prove witness independence. -/
def pivotScore (r : Route) : Option _root_.Hadith.Tariq := do
  let n ← r.path.head?
  let v ← score .ibnHajar .certified r
  pure ⟨v, n.id⟩

#print axioms score_requires_binding
#print axioms score_binds_each_edge
#print axioms unresolved_defect_withheld

namespace Synthetic

def src : Hanbali.SourceRef :=
  ⟨1, List.replicate 32 0, 100, 8, 12, List.replicate 32 1⟩
def otherPassage : Hanbali.SourceRef := { src with passageEnd := 14 }
def key : ReportKey := ⟨15, src⟩

def witness (a b : Nat) : Edge :=
  let claim : Claim := ⟨key, a, b, { rawi := .thiqa }⟩
  ⟨claim, claim, src, .attested⟩

def a : Narrator := ⟨1, "SameName"⟩
def b : Narrator := ⟨2, "SameName"⟩
def c : Narrator := ⟨3, "B"⟩
def d : Narrator := ⟨4, "C"⟩
def ab : Edge := witness 1 2
def bc : Edge := witness 2 3

def good : Route := ⟨key, [a,b,c], [ab,bc], .established⟩

def request (r : Route) : String :=
  if (score .ibnHajar .certified r).isSome then "scored" else "withheld"

def pivotCount (routes : List Route) : String :=
  toString (_root_.Hadith.supports (routes.filterMap pivotScore)).length

def variants : List String :=
  [request good,
   request { good with path := [b,a,c] },
   request { good with path := [a,a,c] },
   request { good with edges := [{ ab with witnessed := { ab.witnessed with toId := 3 } },bc] },
   request { good with edges := [{ ab with status := .contested },bc] },
   request { good with edges := [ab,{ bc with status := .unreviewed }] },
   request { good with edges := [] },
   request { good with key := { key with passage := otherPassage } },
   request { good with key := { key with id := 16 } },
   request { good with edges := [bc,ab] },
   request { good with edges := [ab] },
   request { good with defect := .unresolved },
   request { good with defect := .refuted },
   request { good with edges := [{ ab with proofSource := { src with passageEnd := 101 } },bc] },
   request { good with edges := [{ ab with claim := { ab.claim with link := { ab.claim.link with muttasil := false } } },bc] }]

def second : Route := ⟨key, [a,d,c], [witness 1 4,witness 4 3], .established⟩
def distinct : Route := ⟨key, [d,c], [witness 4 3], .established⟩

#eval IO.println (String.intercalate ";" (variants ++
  [pivotCount [good, second], pivotCount [good, distinct],
   pivotCount [good, { distinct with defect := .unresolved }]]))

end Synthetic
end Hanbali.HadithIlal.WitnessBinding
