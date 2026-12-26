/- Appended after the pinned Synthetic fixture. No new evidence records. -/
namespace Hanbali.LegalInference

/-- Two successful scoped decisions agree on the identifier even when the
rank witnesses, row enumeration and edge enumeration differ. Not a claim
that either scope is historically complete or that either decision succeeds. -/
theorem scoped_unique_agreement {i j : Input} {a b : Nat}
    (ids : i.ids.Perm j.ids) (edges : i.pairs.Perm j.pairs)
    (hi : decidePriority i = .uniqueMaximal a)
    (hj : decidePriority j = .uniqueMaximal b) : a = b := by
  obtain ⟨_, _, _, _, _, _, mi⟩ := unique_requires_checked_carrier hi
  obtain ⟨_, _, _, _, _, _, mj⟩ := unique_requires_checked_carrier hj
  have same : relation i.pairs = relation j.pairs := by
    funext x y
    by_cases h : (x,y) ∈ i.pairs
    · have h' := edges.mem_iff.mp h
      simp [relation, h, h']
    · have h' : (x,y) ∉ j.pairs := fun he => h (edges.mem_iff.mpr he)
      simp [relation, h, h']
  rw [same] at mi
  have ma := (unique_maximal_perm ids _ _).mp mi
  rw [mj] at ma
  exact (List.cons.inj ma.symm).1

#print axioms scoped_unique_agreement

namespace Probe
open Synthetic

def encode : Decision → String
  | .uniqueMaximal a => "u:" ++ toString a
  | .incomparableMaxima xs => "i:" ++ String.intercalate "," (xs.map toString)
  | .empty => "empty"
  | .cyclic => "cycle"
  | .malformed => "malformed"
  | .outOfScope => "scope"
  | .incomplete => "incomplete"
  | .withheld => "withheld"

def orders : List (List Nat) :=
  [[2,7,9], [2,9,7], [7,2,9], [7,9,2], [9,2,7], [9,7,2]]

def casesFor (ids : List Nat) : List Input :=
  let full := [edge 7 2, edge 2 9, edge 7 9]
  let rows := ids.map fun a => row a (if a = 7 then 0 else if a = 2 then 1 else 2)
  let i : Input := ⟨key, 1, [2,7,9], rows, full, coverageFor [2,7,9] full, scopeReceipt⟩
  [i, withEdges i full.reverse,
   { i with rows := rows.map fun r => { r with rank := 3 * r.rank + 4 } },
   withEdges i [edge 7 9, edge 2 9],
   withEdges i [],
   withEdges i [edge 7 2, edge 2 9],
   withEdges i [edge 7 2, edge 2 9, edge 9 7],
   { i with rows := rows.filter fun r => r.id != 9 },
   { i with rows := rows ++ [row 9 2] },
   { i with coverage := { i.coverage with replayedExceptions := [(7,2),(2,9)] } },
   { i with rows := rows.map fun r => if r.id = 9 then { r with guard := .unknown } else r },
   { i with edges := [{edge 7 2 with status := .contested}, edge 2 9, edge 7 9] },
   { i with edges := [edge 7 2, edge 2 9, {edge 7 9 with policyVersion := 2}] },
   { i with rows := rows.map fun r => { r with rank := 0 } }]

#eval IO.println (String.intercalate ";" ((orders.flatMap casesFor).map fun i =>
  encode (decidePriority i)))

end Probe
end Hanbali.LegalInference
