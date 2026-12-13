import Init

/- Unbounded mixed-schedule conservation and exclusion of three consecutive
   ones. A site index denotes the left edge of a triple. The resulting word
   differs from the centered output by a spatial shift, which leaves the
   cyclic sum unchanged. -/
namespace Ring
def gate (m l c r : Bool) := (!l) && (c || (m && r))
def b (x : Bool) : Int := if x then 1 else 0
def W (x y : Bool) : Int := b (x && !y)

theorem flux (m p l c r t : Bool) :
    W (gate m l c r) (gate p c r t) = W l c + b c - b l := by
  revert m p l c r t; decide

theorem output (m p q a c d e f : Bool) :
    (gate m a c d && gate p c d e && gate q d e f) = false := by
  revert m p q a c d e f; decide

abbrev Seq := Nat → Bool
def periodic (n : Nat) (x : Seq) := ∀ i, x (i+n) = x i
def step (m x : Seq) : Seq := fun i => gate (m i) (x i) (x (i+1)) (x (i+2))
def runs (x : Seq) : Nat → Int
| 0 => 0
| n+1 => runs x n + W (x n) (x (n+1))

theorem partial_sum (m x : Seq) (n : Nat) :
    runs (step m x) n = runs x n + b (x n) - b (x 0) := by
  induction n with
  | zero => simp [runs]
  | succ n ih =>
    simp only [runs, ih]
    have h : W (step m x n) (step m x (n+1)) =
      W (x n) (x (n+1)) + b (x (n+1)) - b (x n) :=
      flux (m n) (m (n+1)) (x n) (x (n+1)) (x (n+2)) (x (n+3))
    rw [h]
    omega

def evolve (x : Seq) : List Seq → Seq
| [] => x
| m :: ms => evolve (step m x) ms

theorem conservation (n : Nat) (ms : List Seq) (x : Seq)
    (hx : periodic n x) (hm : ∀ m ∈ ms, periodic n m) :
    runs (evolve x ms) n = runs x n := by
  induction ms generalizing x with
  | nil => rfl
  | cons m ms ih =>
    have hp : periodic n (step m x) := by
      intro i
      have h := hm m (by simp)
      unfold step
      rw [h i, hx i, show i+n+1=i+1+n by omega, hx (i+1),
        show i+n+2=i+2+n by omega, hx (i+2)]
    have hn : x n = x 0 := by simpa using hx 0
    rw [evolve, ih (step m x) hp (by intro z hz; exact hm z (by simp [hz])),
      partial_sum, hn]
    omega

#print axioms conservation
#print axioms output
end Ring

namespace Ring
/-- Any local alternative allowed at one central site must match the
    baseline except on the ambiguous input 001. The premise is the
    necessary two-edge balance, with every surrounding context allowed. -/
def compatible (l c r z : Bool) : Prop :=
  ∀ a t : Bool,
    W (gate false a l c) z + W z (gate false c r t) =
    W (gate false a l c) (gate false l c r) +
      W (gate false l c r) (gate false c r t)

instance (l c r z : Bool) : Decidable (compatible l c r z) := by
  unfold compatible
  infer_instance

theorem maximality (l c r z : Bool) : compatible l c r z ↔
    (z = gate false l c r ∨ z = gate true l c r) := by
  revert l c r z
  decide
#print axioms maximality
end Ring
