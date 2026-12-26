-- Synthetic conditional probes only. Appended to the checked domain module
-- for the coordinator-kernel replay; imported normally in the domain build.
namespace Hanbali.Faraid.CoordinatorProbe

def baseCase : Proposal :=
  ⟨⟨27, 3, 2, 5, .satisfied, .satisfied⟩,
   [⟨31, 1, .satisfied, 2⟩, ⟨11, 2, .satisfied, 3⟩], 5⟩

def encode : Option (List (Nat × Nat) × Nat) → String
  | none => "none"
  | some (rows, d) =>
    toString d ++ ":" ++ String.intercalate "," (rows.map fun row =>
      toString row.1 ++ "=" ++ toString row.2)

def probe (p : Proposal) : String := encode (selectedPreview .certified (.selected p []))

def results : List String :=
  let p := baseCase
  [probe p,
   probe { p with claims := p.claims.reverse },
   probe { p with estate := { p.estate with liabilities := 4 } },
   probe { p with estate := { p.estate with gross := 10 } },
   probe { p with estate := { p.estate with gross := -1 } },
   probe { p with estate := { p.estate with title := .unknown } },
   probe { p with estate := { p.estate with deductions := .blocked } },
   probe { p with denominator := 4 },
   probe { p with denominator := 6 },
   probe { p with claims := [⟨31, 1, .satisfied, 2⟩, ⟨31, 2, .satisfied, 3⟩] },
   probe { p with claims := [⟨31, 1, .satisfied, 2⟩, ⟨11, 2, .unknown, 3⟩] },
   probe { p with claims := [⟨31, 1, .satisfied, 2⟩, ⟨11, 2, .blocked, 3⟩] },
   probe { p with claims := [⟨31, 0, .satisfied, 5⟩] },
   probe { p with claims := [⟨31, 1, .satisfied, 5⟩, ⟨11, 2, .satisfied, 0⟩] },
   encode (selectedPreview .incomplete (.selected p [])),
   encode (selectedPreview .certified (.conflict [])),
   encode (selectedPreview .certified (.unresolved []))]

#eval IO.println (String.intercalate ";" results)

end Hanbali.Faraid.CoordinatorProbe
