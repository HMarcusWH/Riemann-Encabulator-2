import Init

namespace Stability
def gate (l c r : Bool) := !l && (c || r)
def traffic (l c r : Bool) := (l && !c) || (c && r)
theorem coding (a b c d : Bool)
    (h : a && b && c = false) (k : b && c && d = false) :
    (gate a b c == gate b c d) = traffic (a == b) (b == c) (c == d) := by
  revert a b c d
  decide

theorem budget (d g t : Int)
    (hd : -90*t ≤ d ∧ d ≤ 90*t)
    (link : -3*(40*t) ≤ 2*(d-g) ∧ 2*(d-g) ≤ 3*(40*t)) :
    -150*t ≤ g ∧ g ≤ 150*t := by omega

theorem cuts (long short g t : Int)
    (h : -1350*t ≤ long ∧ long ≤ 1350*t)
    (k : -600*t ≤ short ∧ short ≤ 600*t)
    (link : long - short = g) : -1950*t ≤ g ∧ g ≤ 1950*t := by omega

-- Units scaled by any positive integer D divisible by four.
theorem obstruction (u v D t : Int)
    (zero : -t ≤ u ∧ u ≤ t)
    (alt : -2*t ≤ 2*u+v-D ∧ 2*u+v-D ≤ 2*t)
    (critical : -4*t ≤ 4*u+v-2*D ∧ 4*u+v-2*D ≤ 4*t) :
    D ≤ 8*t := by omega
#print axioms coding
#print axioms budget
#print axioms cuts
#print axioms obstruction
end Stability
