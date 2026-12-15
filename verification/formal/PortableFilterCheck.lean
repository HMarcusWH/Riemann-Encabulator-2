module

public import Mathlib.Algebra.BigOperators.Fin
public import Mathlib.Algebra.Order.BigOperators.Ring.Finset
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Inverse
public import Mathlib.Data.Rat.BigOperators
public import Mathlib.Data.Rat.Cast.Order
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Positivity
public import Mathlib.Tactic.Ring

/-!
The flat dual subcase of the positive-real filter rule. Each shifted Toeplitz
matrix is a nonnegative multiple of the identity. In this case the box bound
applies even to normalized competitors with a negative boundary value.
-/

@[expose] public section

namespace Encabulator.PortableFilter

variable {m n : ℕ}

abbrev Vec (n : ℕ) := Fin n → ℚ
abbrev Rows (m n : ℕ) := Fin m → Vec (n+1)

/-- The two consecutive Chebyshev values Tⱼ(x), Tⱼ₊₁(x). -/
def pair (x : ℚ) : ℕ → ℚ × ℚ
  | 0 => (1, x)
  | j+1 => let p := pair x j; (p.2, 2 * x * p.2 - p.1)

def atPoint (a : Vec (n+1)) (x : ℚ) : ℚ :=
  ∑ j, a j * (pair x j.val).1

def slope (a : Vec (n+1)) : ℚ := ∑ j, |a j| * (j.val : ℚ)^2

/-- Try the midpoint bound before splitting. Exhausting the depth refuses the certificate. -/
def cover (a : Vec (n+1)) (l r : ℚ) : ℕ → Bool
  | 0 => decide (slope a * ((r-l)/2) ≤ atPoint a ((l+r)/2))
  | k+1 => decide (slope a * ((r-l)/2) ≤ atPoint a ((l+r)/2)) ||
      (cover a l ((l+r)/2) k && cover a ((l+r)/2) r k)

def boundaryCheck (a : Vec (n+1)) : Option ℕ → Bool
  | none => decide ((∑ j : Fin n, |a j.succ|) ≤ 1)
  | some d => cover a (-1) 1 d

def cost (A : Rows m n) (s : ℚ) (a : Vec (n+1)) : ℚ :=
  ∑ i, max 0 (s * ∑ j, A i j * a j)

def moment (A : Rows m n) (s : ℚ) (w : Vec m) (j : Fin (n+1)) : ℚ :=
  ∑ i, w i * (s * A i j)

def flat (A : Rows m n) (s q : ℚ) (w : Vec m) : Bool :=
  decide ((∀ i, 0 ≤ w i ∧ w i ≤ 1) ∧ q ≤ moment A s w 0 ∧
    ∀ j : Fin n, moment A s w j.succ = 0)

/-- The sign list is supplied with the problem. Omitted sparse weights expand to zero. -/
def check (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (boundary : Option ℕ) : Bool :=
  decide (s ∈ signs ∧ a 0 = 1 ∧ cost A s a = q) &&
    boundaryCheck a boundary &&
    signs.all (fun t => decide (t = -1 ∨ t = 1) && flat A t q (box t))

noncomputable section

def realCost (A : Rows m n) (s : ℚ) (b : Fin (n+1) → ℝ) : ℝ :=
  ∑ i, max 0 ((s : ℝ) * ∑ j, (A i j : ℝ) * b j)

def circle (a : Vec (n+1)) (θ : ℝ) : ℝ :=
  ∑ j, (a j : ℝ) * Real.cos (j.val * θ)

private theorem pair_cos (x : ℚ) (θ : ℝ) (hx : Real.cos θ = (x : ℝ)) (j : ℕ) :
    ((pair x j).1 : ℝ) = Real.cos (j * θ) ∧
      ((pair x j).2 : ℝ) = Real.cos (((j : ℝ) + 1) * θ) := by
  induction j with
  | zero => simp [pair, hx]
  | succ j ih =>
    simp only [pair, Rat.cast_sub, Rat.cast_mul, Rat.cast_ofNat, ih.1, ih.2, Nat.cast_succ]
    refine ⟨trivial, ?_⟩
    rw [← hx, show ((j : ℝ) + 1 + 1) * θ = (((j : ℝ) + 1) * θ) + θ by ring,
      show (j : ℝ) * θ = (((j : ℝ) + 1) * θ) - θ by ring, Real.cos_add, Real.cos_sub]
    ring

private theorem abs_sin_mul (j : ℕ) (x : ℝ) :
    |Real.sin (j * x)| ≤ j * |Real.sin x| := by
  induction j with
  | zero => simp
  | succ j ih =>
    rw [Nat.cast_succ, add_mul, one_mul, Real.sin_add, add_mul, one_mul]
    refine (abs_add_le _ _).trans (add_le_add ?_ ?_)
    · rw [abs_mul]
      exact (mul_le_of_le_one_right (abs_nonneg _) (Real.abs_cos_le_one x)).trans ih
    · rw [abs_mul]
      exact mul_le_of_le_one_left (abs_nonneg _) (Real.abs_cos_le_one _)

private theorem abs_cos_sub (j : ℕ) (θ φ : ℝ) :
    |Real.cos (j * θ) - Real.cos (j * φ)| ≤
      (j : ℝ)^2 * |Real.cos θ - Real.cos φ| := by
  rw [Real.cos_sub_cos, Real.cos_sub_cos, abs_mul, abs_mul, abs_mul, abs_mul,
    show ((j : ℝ) * θ + j * φ) / 2 = j * ((θ + φ) / 2) by ring,
    show ((j : ℝ) * θ - j * φ) / 2 = j * ((θ - φ) / 2) by ring]
  refine (mul_le_mul
    (mul_le_mul_of_nonneg_left (abs_sin_mul j _) (abs_nonneg (-2 : ℝ)))
    (abs_sin_mul j _) (abs_nonneg _) (by positivity)).trans ?_
  exact le_of_eq (by ring)

private theorem variation (a : Vec (n+1)) (θ φ : ℝ) :
    |circle a φ - circle a θ| ≤ (slope a : ℝ) * |Real.cos φ - Real.cos θ| := by
  unfold circle slope
  rw [← Finset.sum_sub_distrib, Rat.cast_sum, Finset.sum_mul]
  apply (Finset.abs_sum_le_sum_abs _ _).trans
  refine Finset.sum_le_sum fun j _ => ?_
  rw [← mul_sub, abs_mul, Rat.cast_mul, Rat.cast_pow, Rat.cast_natCast, Rat.cast_abs, mul_assoc]
  exact mul_le_mul_of_nonneg_left (abs_cos_sub j.val φ θ) (abs_nonneg _)

private theorem midpoint (a : Vec (n+1)) (l r : ℚ) (θ : ℝ)
    (hl' : -1 ≤ (l : ℝ)) (hr' : (r : ℝ) ≤ 1)
    (hl : (l : ℝ) ≤ Real.cos θ) (hr : Real.cos θ ≤ (r : ℝ))
    (h : slope a * ((r-l)/2) ≤ atPoint a ((l+r)/2)) : 0 ≤ circle a θ := by
  let c := (l+r)/2
  -- In the recursive cover both endpoints stay on the cosine range.
  let φ := Real.arccos (c : ℝ)
  have hc : (c : ℝ) = ((l : ℝ)+r)/2 := by simp [c]
  have hcos : Real.cos φ = (c : ℝ) := Real.cos_arccos (by linarith) (by linarith)
  have heval : circle a φ = (atPoint a c : ℝ) := by
    simp only [circle, atPoint, Rat.cast_sum, Rat.cast_mul, (pair_cos c φ hcos _).1]
  have hnear : |Real.cos φ - Real.cos θ| ≤ (((r-l)/2 : ℚ) : ℝ) := by
    rw [hcos, hc, Rat.cast_div, Rat.cast_sub, Rat.cast_ofNat]
    exact abs_le.mpr ⟨by linarith, by linarith⟩
  have hs : 0 ≤ slope a := Finset.sum_nonneg fun j _ => mul_nonneg (abs_nonneg _) (sq_nonneg _)
  have hb : (slope a : ℝ) * (((r-l)/2 : ℚ) : ℝ) ≤ (atPoint a c : ℝ) := by
    rw [← Rat.cast_mul]
    exact_mod_cast h
  have hle := (variation a θ φ).trans (mul_le_mul_of_nonneg_left hnear
    (show (0 : ℝ) ≤ (slope a : ℝ) by exact_mod_cast hs))
  linarith [(le_abs_self _).trans (hle.trans hb)]

private theorem cover_sound (a : Vec (n+1)) (θ : ℝ) (l r : ℚ) (k : ℕ)
    (hl' : -1 ≤ (l : ℝ)) (hr' : (r : ℝ) ≤ 1) (hl : (l : ℝ) ≤ Real.cos θ)
    (hr : Real.cos θ ≤ (r : ℝ)) (h : cover a l r k = true) : 0 ≤ circle a θ := by
  induction k generalizing l r with
  | zero =>
    rw [cover] at h
    exact midpoint a l r θ hl' hr' hl hr (of_decide_eq_true h)
  | succ k ih =>
    rw [cover, Bool.or_eq_true, Bool.and_eq_true] at h
    rcases h with doneHere | ⟨left, right⟩
    · exact midpoint a l r θ hl' hr' hl hr (of_decide_eq_true doneHere)
    · have hmid : (((l+r)/2 : ℚ) : ℝ) = ((l : ℝ) + r)/2 := by simp
      rcases le_total (Real.cos θ) (((l+r)/2 : ℚ) : ℝ) with hle | hge
      · exact ih _ _ hl' (by linarith) hl hle left
      · exact ih _ _ (by linarith) hr' hge hr right

theorem boundary_sound (a : Vec (n+1)) (mode : Option ℕ)
    (h0 : a 0 = 1) (h : boundaryCheck a mode = true) (θ : ℝ) : 0 ≤ circle a θ := by
  cases mode with
  | some d =>
    have bounds := abs_le.mp (Real.abs_cos_le_one θ)
    exact cover_sound a θ (-1) 1 d (by simp) (by simp)
      (by simpa using bounds.1) (by simpa using bounds.2) h
  | none =>
    rw [boundaryCheck] at h
    have norm : (∑ j : Fin n, |(a j.succ : ℝ)|) ≤ 1 := by exact_mod_cast of_decide_eq_true h
    have tail : |∑ j : Fin n, (a j.succ : ℝ) * Real.cos (j.succ.val * θ)| ≤ 1 := by
      refine (Finset.abs_sum_le_sum_abs _ _).trans ((Finset.sum_le_sum fun j _ => ?_).trans norm)
      rw [abs_mul]
      exact mul_le_of_le_one_right (abs_nonneg _) (Real.abs_cos_le_one _)
    rw [circle, Fin.sum_univ_succ]
    simp only [h0, Rat.cast_one, Fin.val_zero, Nat.cast_zero, zero_mul, Real.cos_zero, one_mul]
    linarith [(abs_le.mp tail).1]

private theorem hinge (w x : ℝ) (hw : 0 ≤ w) (hw' : w ≤ 1) : w * x ≤ max 0 x := by
  rcases le_total x 0 with hx | hx
  · exact (mul_nonpos_of_nonneg_of_nonpos hw hx).trans (le_max_left _ _)
  · exact (mul_le_of_le_one_left hx hw').trans (le_max_right _ _)

/-- Flat moments make the lower bound independent of all free coordinates.
In particular several hinge arguments may vanish simultaneously. -/
theorem flat_sound (A : Rows m n) (s q : ℚ) (w : Vec m) (h : flat A s q w = true)
    (b : Fin (n+1) → ℝ) (hb : b 0 = 1) : (q : ℝ) ≤ realCost A s b := by
  obtain ⟨bounds, constant, tail⟩ := of_decide_eq_true h
  have pairing : (∑ j, (moment A s w j : ℝ) * b j) =
      ∑ i, (w i : ℝ) * (s * ∑ j, (A i j : ℝ) * b j) := by
    simp only [moment, Rat.cast_sum, Rat.cast_mul, Finset.sum_mul, Finset.mul_sum, mul_assoc]
    exact Finset.sum_comm
  calc
    (q : ℝ) ≤ (moment A s w 0 : ℝ) := by exact_mod_cast constant
    _ = ∑ j, (moment A s w j : ℝ) * b j := by rw [Fin.sum_univ_succ]; simp [tail, hb]
    _ ≤ realCost A s b := by
      rw [pairing]
      exact Finset.sum_le_sum fun i _ =>
        hinge _ _ (by exact_mod_cast (bounds i).1) (by exact_mod_cast (bounds i).2)

/-- A rational feasible point attains the stated value, and no normalized real
vector for any allowed sign can improve the value, in any finite dimension. -/
theorem check_sound (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (boundary : Option ℕ) (h : check A signs s q a box boundary = true) :
    s ∈ signs ∧ a 0 = 1 ∧ (∀ θ : ℝ, 0 ≤ circle a θ) ∧
    realCost A s (fun j => (a j : ℝ)) = (q : ℝ) ∧
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, b 0 = 1 → (q : ℝ) ≤ realCost A t b := by
  obtain ⟨first, duals⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨data, pos⟩ := Bool.and_eq_true_iff.mp first
  obtain ⟨hs, h0, hq⟩ := of_decide_eq_true data
  refine ⟨hs, h0, boundary_sound a boundary h0 pos, ?_, ?_⟩
  · rw [← hq]
    simp [realCost, cost, Rat.cast_sum, Rat.cast_mul, Rat.cast_max]
  · intro t ht
    obtain ⟨admissible, bound⟩ := Bool.and_eq_true_iff.mp (List.all_eq_true.mp duals t ht)
    exact ⟨of_decide_eq_true admissible, flat_sound A t q (box t) bound⟩

end
end Encabulator.PortableFilter

#print axioms Encabulator.PortableFilter.boundary_sound
#print axioms Encabulator.PortableFilter.flat_sound
#print axioms Encabulator.PortableFilter.check_sound
