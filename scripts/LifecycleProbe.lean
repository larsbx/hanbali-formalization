import HanbaliMuamalat
import Usul.Agency

namespace Hanbali.Muamalat.Lifecycle
open Usul.IDA

inductive Kind where
  | sale | gift
  deriving DecidableEq

/-- The selected synthetic mandate is for one occurrence at one full IDA
inquiry. Epoch is local to this model, not an authenticated clock. -/
structure Key where
  inquiry : Derivation.ScopeKey
  occurrence : Nat
  kind : Kind
  deriving DecidableEq

inductive Signal where
  | affirmed | absent | disputed | unknown
  deriving DecidableEq

structure Evidence where
  key : Key
  epoch : Nat
  signal : Signal

def Current (key : Key) (epoch : Nat) (e : Evidence) : Prop :=
  e.key = key ∧ e.epoch = epoch ∧ e.signal = .affirmed

instance (key : Key) (epoch : Nat) (e : Evidence) : Decidable (Current key epoch e) := by
  unfold Current
  infer_instance

structure Input where
  key : Key
  epoch : Nat
  buyer : Evidence
  seller : Evidence
  mandate : Evidence
  agency : Usul.Agency.Config
  historyKey : Key
  historyEpoch : Nat
  history : List Usul.Agency.Event
  consumed : List Nat
  coverage : Coverage
  checks : Screening

def jointStep (i : Input) : Option Usul.Agency.State :=
  if i.historyKey = i.key ∧ i.historyEpoch = i.epoch then
    Usul.Agency.replay i.agency Usul.Agency.initial (i.history ++ [.executeJoint])
  else none

/-- The history must support an enabled joint execution at this point.
Completeness and soundness of the supplied history are separate assumptions. -/
def Ready (i : Input) : Prop :=
  i.key.kind = .sale ∧ i.key.occurrence ∉ i.consumed ∧ Current i.key i.epoch i.buyer ∧
  Current i.key i.epoch i.seller ∧ Current i.key i.epoch i.mandate ∧
  (jointStep i).isSome = true

instance (i : Input) : Decidable (Ready i) := by
  unfold Ready
  infer_instance

def preview (i : Input) : ScreeningResult :=
  if Ready i then screenExchange i.coverage i.checks ⟨true, true⟩
  else .unresolved

theorem clear_requires_ready {i : Input} (h : preview i = .candidateClear) :
    Ready i := by
  by_cases hr : Ready i
  · exact hr
  · simp [preview, hr] at h

theorem mismatch_or_stale_withheld (i : Input)
    (h : ¬ Current i.key i.epoch i.buyer ∨ ¬ Current i.key i.epoch i.seller ∨
         ¬ Current i.key i.epoch i.mandate) :
    preview i ≠ .candidateClear := by
  intro hc
  have ready := clear_requires_ready hc
  rcases h with h | h | h
  · exact h ready.2.2.1
  · exact h ready.2.2.2.1
  · exact h ready.2.2.2.2.1

theorem consumed_withheld (i : Input) (h : i.key.occurrence ∈ i.consumed) :
    preview i ≠ .candidateClear := by
  intro hc
  exact (clear_requires_ready hc).2.1 h

theorem clear_has_joint_history {i : Input} (h : preview i = .candidateClear) :
    i.historyKey = i.key ∧ i.historyEpoch = i.epoch ∧
    ∃ s, Usul.Agency.Run i.agency Usul.Agency.initial (i.history ++ [.executeJoint]) s := by
  have step := (clear_requires_ready h).2.2.2.2.2
  by_cases hb : i.historyKey = i.key ∧ i.historyEpoch = i.epoch
  · cases he : Usul.Agency.replay i.agency Usul.Agency.initial (i.history ++ [.executeJoint]) with
    | none => simp [jointStep, hb, he] at step
    | some s => exact ⟨hb.1, hb.2, s, (Usul.Agency.replay_eq_some_iff _).mp he⟩
  · simp [jointStep, hb] at step

#print axioms clear_requires_ready
#print axioms mismatch_or_stale_withheld
#print axioms consumed_withheld
#print axioms clear_has_joint_history

namespace Synthetic
open Usul.Agency (Event Profile)

def key : Key :=
  ⟨⟨5, Judgment.encodeQuestion (.wadi .validity),
    ⟨1, ⟨true, true⟩, .legacy 7 .behavior, 11, 12, 13, 1, .ada⟩⟩, 15, .sale⟩

def stamp : Evidence := ⟨key, 2, .affirmed⟩

def start (p : Profile) : Input :=
  ⟨key, 2, stamp, stamp, stamp, ⟨p, false⟩, key, 2, [.appoint], [], .certified,
   ⟨.satisfied, .satisfied, .satisfied, .satisfied⟩⟩

def histories : List (List Event) :=
  [[.appoint], [], [.appoint, .revoke], [.appoint, .revoke, .notifyA],
   [.appoint, .revoke, .notifyB], [.appoint, .withdrawA],
   [.appoint, .executeJoint], [.appoint, .executeJointOutsideScope],
   [.appoint, .stutter], [.notifyA, .appoint]]

def historiesFor (profile : Profile) : List ScreeningResult :=
  histories.map fun h => preview { start profile with history := h }

def adversarial : List ScreeningResult :=
  let i := start .immediate
  let other := { key with occurrence := 16 }
  let gift := { key with kind := .gift }
  let giftStamp := { stamp with key := gift }
  let giftInput := { i with key := gift }
  let giftInput := { giftInput with buyer := giftStamp }
  let giftInput := { giftInput with seller := giftStamp }
  let giftInput := { giftInput with historyKey := gift }
  let foreign := { key with inquiry := { key.inquiry with scope :=
     { key.inquiry.scope with profileVersion := 2 } } }
  [preview { i with buyer := { stamp with signal := .absent } },
   preview { i with seller := { stamp with signal := .disputed } },
   preview { i with mandate := { stamp with signal := .unknown } },
   preview { i with mandate := { stamp with signal := .absent } },
   preview { i with mandate := { stamp with signal := .disputed } },
   preview { i with buyer := { stamp with key := gift } },
   preview { i with seller := { stamp with key := other } },
   preview { i with mandate := { stamp with key := foreign } },
   preview { i with mandate := { stamp with epoch := 1 } },
   preview { i with buyer := { stamp with epoch := 1 } },
   preview { i with consumed := [key.occurrence] },
   preview { i with consumed := [other.occurrence] },
   preview { giftInput with mandate := giftStamp },
   preview { i with historyKey := other },
   preview { i with historyEpoch := 1 },
   preview { i with coverage := .incomplete },
   preview { i with checks := { i.checks with gharar := .unknown } },
   preview { i with checks := { i.checks with coercion := .blocked } }]

def encode : ScreeningResult → String
  | .candidateClear => "candidate-clear"
  | .unresolved => "unresolved"
  | .defectFound => "screen-defect"

#eval IO.println (String.intercalate ";" ((historiesFor .immediate ++
  historiesFor .onKnowledge ++ adversarial).map encode))

end Synthetic
end Hanbali.Muamalat.Lifecycle
