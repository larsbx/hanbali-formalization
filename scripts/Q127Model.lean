import HanbaliQawaid
import Usul.Readings.Mubashara

open Hanbali.Qawaid Usul.Readings.Mubashara

structure Q127Row where
  recordId : String
  annotationDigest : String
  arising : Bool
  udwan : Bool
  alternatives : List (Daman × String)

-- Retain both the conditional reading and all attributed alternatives.
-- No branch turns a conditional Daman into an admitted judgment.
def q127Key : MaximKey :=
  ⟨"src:openiti-rajab-shamela21730/v01:p284#q127",
   "b599ebdb37efc8383295c189569188b6026b33ef", 1⟩

def q127Inventory : Catalogue := ⟨q127Key, 1, []⟩

theorem q127_no_catalogue (r : Replay) :
    evaluate q127Inventory r = .pending := by
  apply unready_pending
  intro h
  exact h.2.2.2.2.2.1 rfl

def q127Trace (row : Q127Row) : Daman × List (Daman × String) × Applicability :=
  (damanOn row.arising row.udwan, row.alternatives,
   evaluate q127Inventory ⟨q127Key, 1, [], .unknown⟩)

theorem q127_keep_positions (row : Q127Row) :
    (q127Trace row).2.1 = row.alternatives := rfl

#print axioms q127_no_catalogue
#print axioms q127_keep_positions
