/- Append to the pinned CorpusBoundProof and synthetic controls, not a standalone import.
   A replayed receipt must match a separately frozen record. Editorial status
   is a conditional input, never a grant of registry authority. -/
namespace Hanbali.CorpusBound.Q127

def projectPinned (l : WitnessLock) (expected observed : Receipt)
    (status : EvidenceStatus) (bs : List Binding) : Option SourceRef :=
  if status = .attested ∧ observed = expected then
    project l expected.anchor observed bs
  else none

theorem pinned_iff (l : WitnessLock) (e r : Receipt) (s : EvidenceStatus)
    (bs : List Binding) (ref : SourceRef) :
    projectPinned l e r s bs = some ref ↔
      s = .attested ∧ r = e ∧ project l e.anchor e bs = some ref := by
  by_cases h : s = .attested
  · by_cases he : r = e
    · subst r
      simp [projectPinned, h]
    · simp [projectPinned, he]
  · simp [projectPinned, h]

theorem pinned_sound {l : WitnessLock} {e r : Receipt} {s : EvidenceStatus}
    {bs : List Binding} {ref : SourceRef} (h : projectPinned l e r s bs = some ref) :
    r = e ∧ ref.WellFormed ∧
    ref.sourceHash = l.sourceHash ∧ ref.sourceBytes = l.sourceBytes ∧
    ref.passageStart = e.passageStart ∧ ref.passageEnd = e.passageEnd ∧
    ref.passageHash = e.rawPassageHash := by
  obtain ⟨_, he, hp⟩ := (pinned_iff l e r s bs ref).mp h
  exact ⟨he, project_wellFormed hp, project_exact_interval hp⟩

theorem unreviewed_withheld (l : WitnessLock) (e r : Receipt) (bs : List Binding) :
    projectPinned l e r .unreviewed bs = none := by
  simp [projectPinned]

theorem no_substitution (l : WitnessLock) (e r : Receipt)
    (s : EvidenceStatus) (bs : List Binding) (h : r ≠ e) :
    projectPinned l e r s bs = none := by
  simp [projectPinned, h]

#print axioms pinned_iff
#print axioms pinned_sound
#print axioms unreviewed_withheld
#print axioms no_substitution

section
open Synthetic
#guard decide (projectPinned l r r .attested [b] = some (formRef r b))
#guard decide (projectPinned l r r .contested [b] = none)
#guard decide (projectPinned l r r .rejected [b] = none)
#guard decide (projectPinned l r r .unreviewed [b] = none)
-- Same shape and still in bounds: the original Valid check alone is insufficient.
#guard decide (Valid l a {r with passageStart := 2})
#guard decide (projectPinned l r {r with passageStart := 2} .attested [b] = none)
#guard decide (projectPinned l r {r with passageEnd := 6} .attested [b] = none)
#guard decide (projectPinned l r {r with rawPassageHash := List.replicate 32 99}
  .attested [b] = none)
end

end Hanbali.CorpusBound.Q127
