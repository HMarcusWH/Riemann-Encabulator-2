import CA
namespace Stability
open Lean.Grind
set_option maxHeartbeats 1000000
def slope (a : Bool) : Int := if a then 1 else -1
def height (x : Word) : Nat → Int
| 0 => 0
| i+1 => height x i + slope (D x i)
theorem increment (a b : Bool) :
    slope (a == b) = 1 - 4*(bit (a && !b) : Int) + 2*(bit a : Int) - 2*(bit b : Int) := by
  revert a b; decide
theorem height_formula (x : Word) (n : Nat) :
    height x n = (n:Int) - 4*(S x n : Int) + 2*(bit (x 0) : Int) - 2*(bit (x n) : Int) := by
  induction n with
  | zero => unfold S H; rw [height,sum]; omega
  | succ i ih =>
    have e : slope (D x i) = 1 - 4*(W (shift x i) : Int) + 2*(bit (x i) : Int) - 2*(bit (x (i+1)) : Int) :=
      increment (x i) (x (i+1))
    unfold S H at *
    rw [height,sum]; omega
theorem periodic_height {x : Word} {n : Nat} (hp : period x n) (hc : 4*S x n=n) :
    period (height x) n := by
  intro i
  induction i with
  | zero =>
    rw [Nat.zero_add,height_formula x n,height]
    have p : x n=x 0 := by simpa using hp 0
    rw [p]; omega
  | succ i ih =>
    rw [Nat.succ_add,height,height,ih]
    unfold D; rw [hp,show i+n+1=i+1+n by omega,hp]

def envelope (h : Nat → Int) : Nat → Nat → Int
| 0, i => h i
| t+1,i => max (envelope h t i) (envelope h t (i+2))
def evolve (x : Word) : Nat → Word
| 0 => x
| t+1 => B (evolve x t)

theorem height_step (h : Nat → Int) (x : Word) (hc : clean x)
    (hs : ∀ i, h (i+1) = h i + slope (D x i)) (i : Nat) :
    max (h (i+1)) (h (i+3)) = max (h i) (h (i+2)) + slope (D (B x) i) := by
  have e : ∀ a b c : Bool,
      max (slope a) (slope a + slope b + slope c) =
      max 0 (slope a + slope b) + slope (T a b c) := by decide
  rw [traffic hc,hs (i+2),hs (i+1),hs i]
  have f := e (D x i) (D x (i+1)) (D x (i+2))
  omega

theorem env_slope {x : Word} (hc : clean x) (t i : Nat) :
    envelope (height x) t (i+1) = envelope (height x) t i + slope (D (evolve x t) i) := by
  induction t generalizing i with
  | zero => rfl
  | succ t ih =>
    have clean_t : clean (evolve x t) := by
      cases t with
      | zero => exact hc
      | succ t => exact clean_B _
    exact height_step (envelope (height x) t) (evolve x t) clean_t ih i
theorem env_le (h : Nat → Int) (t i : Nat) (b : Int) :
    envelope h t i ≤ b ↔ ∀ j, j ≤ t → h (i+2*j) ≤ b := by
  induction t generalizing i with
  | zero => simp [envelope]
  | succ t ih =>
    rw [envelope,Int.max_le,ih,ih]
    constructor
    · rintro ⟨a,c⟩ j hj
      cases j with
      | zero => exact a 0 (by omega)
      | succ j => rw [show i+2*(j+1)=i+2+2*j by omega]; exact c j (by omega)
    · intro a; constructor
      · intro j hj; exact a j (by omega)
      · intro j hj; rw [show i+2+2*j=i+2*(j+1) by omega]; exact a (j+1) (by omega)

theorem flat {h : Nat → Int} {t : Nat} (hp : period h (2*(t+1))) (i : Nat) :
    envelope h t (i+2) = envelope h t i := by
  apply Int.le_antisymm
  · rw [env_le]
    have q := (env_le h t i _).mp (Int.le_refl _)
    intro j hj
    by_cases hj' : j=t
    · rw [hj',show i+2+2*t=i+2*(t+1) by omega,hp]; exact q 0 (by omega)
    · rw [show i+2+2*j=i+2*(j+1) by omega]; exact q (j+1) (by omega)
  · rw [env_le]
    have q := (env_le h t (i+2) _).mp (Int.le_refl _)
    intro j hj
    cases j with
    | zero =>
      have e := q t (by omega)
      rw [show i+2+2*t=i+2*(t+1) by omega,hp] at e; exact e
    | succ j => rw [show i+2*(j+1)=i+2+2*j by omega]; exact q j (by omega)

def ordered (x : Word) := ∀ i, x (i+2)= !x i

theorem relax {x : Word} {t : Nat} (hp : period x (2*(t+1))) (hk : 4*S x (2*(t+1))=2*(t+1)) :
    ordered (evolve (B x) t) := by
  have f := flat (periodic_height (per_B hp) (by rw [S_B hp,hk]))
  intro i
  have q := env_slope (clean_B x) t i
  have r := env_slope (clean_B x) t (i+1)
  have a := f i
  rw [show i+1+1=i+2 by omega] at r
  have b : slope (D (evolve (B x) t) i) + slope (D (evolve (B x) t) (i+1)) = 0 := by omega
  have e : ∀ a b c : Bool, slope (a==b) + slope (b==c) = 0 → c= !a := by decide
  exact e _ (evolve (B x) t (i+1)) _ b

theorem phase {x y : Word} (a : ordered x) (b : ordered y) :
    ∃ j, shift x j = y := by
  have find : ∀ a b c d : Bool, (a=c ∧ b=d) ∨ (b=c ∧ (!a)=d) ∨
      ((!a)=c ∧ (!b)=d) ∨ ((!b)=c ∧ a=d) := by decide
  have seed : ∃ j, x j = y 0 ∧ x (j+1) = y 1 := by
    have p : x 2= !x 0 := a 0
    have q : x 3= !x 1 := a 1
    have r : x 4=x 0 := by rw [a 2,p,Bool.not_not]
    rcases find (x 0) (x 1) (y 0) (y 1) with h|h|h|h
    · exact ⟨0,h⟩
    · exact ⟨1,h.1,p.trans h.2⟩
    · exact ⟨2,p.trans h.1,q.trans h.2⟩
    · exact ⟨3,q.trans h.1,r.trans h.2⟩
  obtain ⟨j,h0,h1⟩ := seed
  refine ⟨j,?_⟩
  funext i; unfold shift
  have f : ∀ k, x (j+k) = y k ∧ x (j+(k+1)) = y (k+1) := by
    intro k
    induction k with
    | zero => exact ⟨h0,h1⟩
    | succ k ih =>
      refine ⟨ih.2,?_⟩
      rw [show j+(k+1+1)=j+k+2 by omega,a,b k,ih.1]
  exact (f i).1
#print axioms relax
end Stability
