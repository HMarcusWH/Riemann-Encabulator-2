module

public import PortableContactCheck

/-! Piecewise Bernstein certificates over exact rational coefficients.
Each leaf carries positive-cone weights with the binomial and interval
normalization already absorbed. Direct multiplication checks the polynomial
identity, so no change of basis or root-finding procedure is trusted. -/

@[expose] public section

namespace Encabulator.PortableFilter

variable {m n : ℕ}

namespace Bernstein

abbrev Coeff := List ℚ

def plus : Coeff → Coeff → Coeff
  | [], q => q
  | p, [] => p
  | a :: p, b :: q => (a+b) :: plus p q

def scale (a : ℚ) (p : Coeff) := p.map (a * ·)

def times : Coeff → Coeff → Coeff
  | [], _ => []
  | a :: p, q => plus (scale a q) (0 :: times p q)

def power (p : Coeff) : ℕ → Coeff
  | 0 => [1]
  | k+1 => times p (power p k)

def cheb : ℕ → Coeff × Coeff
  | 0 => ([1], [0,1])
  | k+1 => let p := cheb k; (p.2, plus (0 :: scale 2 p.2) (scale (-1) p.1))

def expand : Coeff → ℕ → Coeff
  | [], _ => []
  | a :: p, j => plus (scale a (cheb j).1) (expand p (j+1))

/-- The basis term indexed by i in degree d is (x-l)^i (r-x)^(d-i). -/
def basis (l r : ℚ) : Coeff → Coeff
  | [] => []
  | a :: p => plus (scale a (power [r,-1] p.length)) (times (basis l r p) [-l,1])

inductive Tree where
  | leaf (weights : Coeff)
  | split (left right : Tree)

def covers (p : Coeff) (l r : ℚ) : Tree → Bool
  | .leaf w => w.all (fun a => decide (0 ≤ a)) && decide (p = basis l r w)
  | .split u v => covers p l ((l+r)/2) u && covers p ((l+r)/2) r v

structure Certificate where
  left : ℕ
  right : ℕ
  square : Coeff
  residual : Coeff
  tree : Tree

def product (c : Certificate) :=
  times (times (power [1,1] c.left) (power [1,-1] c.right))
    (times (power c.square 2) c.residual)

def check (a : Vec (n+1)) (c : Certificate) : Bool :=
  decide (expand (List.ofFn a) 0 = product c) && covers c.residual (-1) 1 c.tree

noncomputable section

def eval (x : ℝ) : Coeff → ℝ
  | [] => 0
  | a :: p => a + x * eval x p

private theorem eval_plus (x : ℝ) (p q : Coeff) :
    eval x (plus p q) = eval x p + eval x q := by
  induction p generalizing q with
  | nil => simp [eval, plus]
  | cons a p ih =>
    cases q with
    | nil => simp [eval, plus]
    | cons b q =>
      simp only [plus, eval, Rat.cast_add, ih]
      ring

private theorem eval_scale (x : ℝ) (a : ℚ) (p : Coeff) :
    eval x (scale a p) = a * eval x p := by
  unfold scale
  induction p with
  | nil => simp [eval]
  | cons b p ih =>
    simp only [List.map_cons, eval, Rat.cast_mul, ih]
    ring

private theorem eval_times (x : ℝ) (p q : Coeff) :
    eval x (times p q) = eval x p * eval x q := by
  induction p with
  | nil => simp [times, eval]
  | cons a p ih =>
    simp only [times, eval_plus, eval_scale, eval, Rat.cast_zero, ih]
    ring

private theorem eval_power (x : ℝ) (p : Coeff) (k : ℕ) :
    eval x (power p k) = eval x p ^ k := by
  induction k with
  | zero => simp [power, eval]
  | succ k ih => rw [power, eval_times, ih, pow_succ']

private theorem eval_cheb (θ : ℝ) (j : ℕ) :
    eval (Real.cos θ) (cheb j).1 = Real.cos (j * θ) ∧
    eval (Real.cos θ) (cheb j).2 = Real.cos (((j : ℝ) + 1) * θ) := by
  induction j with
  | zero => simp [cheb, eval]
  | succ j ih =>
    simp only [cheb, eval_plus, eval, eval_scale, Rat.cast_zero, Rat.cast_neg,
      Rat.cast_one, Rat.cast_ofNat, ih.1, ih.2, Nat.cast_succ]
    refine ⟨trivial, ?_⟩
    rw [show ((j : ℝ) + 1 + 1) * θ = (((j : ℝ) + 1) * θ) + θ by ring,
      show (j : ℝ) * θ = (((j : ℝ) + 1) * θ) - θ by ring, Real.cos_add, Real.cos_sub]
    ring

private theorem eval_expand (θ : ℝ) (d : ℕ) (a : Vec d) (k : ℕ) :
    eval (Real.cos θ) (expand (List.ofFn a) k) =
      ∑ j : Fin d, (a j : ℝ) * Real.cos (((k+j.val : ℕ) : ℝ) * θ) := by
  induction d generalizing k with
  | zero => simp [expand, eval]
  | succ d ih =>
    rw [List.ofFn_succ, expand, eval_plus, eval_scale, (eval_cheb θ k).1,
      ih _ (k+1), Fin.sum_univ_succ]
    simp [Nat.add_assoc, Nat.add_comm 1]

private theorem basis_nonneg (l r : ℚ) (x : ℝ) (hl : (l : ℝ) ≤ x) (hr : x ≤ (r : ℝ))
    (p : Coeff) (hp : p.all (fun a => decide (0 ≤ a)) = true) :
    0 ≤ eval x (basis l r p) := by
  induction p with
  | nil => simp [basis, eval]
  | cons a p ih =>
    rw [List.all_cons, Bool.and_eq_true, decide_eq_true_eq] at hp
    rw [basis, eval_plus, eval_scale, eval_power, eval_times]
    refine add_nonneg (mul_nonneg (by exact_mod_cast hp.1) (pow_nonneg ?_ _))
      (mul_nonneg (ih hp.2) ?_)
    · simp [eval]; linarith
    · simp [eval]; linarith

private theorem covers_sound (p : Coeff) (l r : ℚ) (x : ℝ) (hl : (l : ℝ) ≤ x)
    (hr : x ≤ (r : ℝ)) (t : Tree) (h : covers p l r t = true) : 0 ≤ eval x p := by
  induction t generalizing l r with
  | leaf w =>
    rw [covers, Bool.and_eq_true, decide_eq_true_eq] at h
    rw [h.2]
    exact basis_nonneg l r x hl hr w h.1
  | split u v ih jh =>
    rw [covers, Bool.and_eq_true] at h
    rcases le_total x (((l+r)/2 : ℚ) : ℝ) with hle | hge
    · exact ih _ _ hl hle h.1
    · exact jh _ _ hge hr h.2

theorem check_sound (a : Vec (n+1)) (c : Certificate) (h : check a c = true)
    (θ : ℝ) : 0 ≤ circle a θ := by
  rw [check, Bool.and_eq_true, decide_eq_true_eq] at h
  have bounds := abs_le.mp (Real.abs_cos_le_one θ)
  have heval : circle a θ = eval (Real.cos θ) (expand (List.ofFn a) 0) := by
    rw [eval_expand]
    simp [circle]
  rw [heval, h.1, product, eval_times, eval_times, eval_times, eval_power,
    eval_power, eval_power]
  refine mul_nonneg (mul_nonneg (pow_nonneg ?_ _) (pow_nonneg ?_ _))
    (mul_nonneg (sq_nonneg _) ?_)
  · simp [eval]; linarith [bounds.1]
  · simp [eval]; linarith [bounds.2]
  · exact covers_sound _ _ _ _ (by simpa using bounds.1) (by simpa using bounds.2) _ h.2

end
end Bernstein

def checkBounds (A : Rows m n) (signs : List ℚ) (s lo hi : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (price : ℚ → ℚ) (atoms : ℚ → Atoms) (c : Bernstein.Certificate) : Bool :=
  decide (s ∈ signs ∧ a 0 = 1 ∧ 0 ≤ lo ∧ lo ≤ hi ∧ cost A s a = hi) &&
    Bernstein.check a c && dualCheck A signs lo box price atoms

/-- Both ends of the interval. Equality is permitted but never inferred by rounding. -/
theorem checkBounds_sound (A : Rows m n) (signs : List ℚ) (s lo hi : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (price : ℚ → ℚ) (atoms : ℚ → Atoms) (c : Bernstein.Certificate)
    (h : checkBounds A signs s lo hi a box price atoms c = true) :
    s ∈ signs ∧ feasible (fun j => (a j : ℝ)) ∧
    realCost A s (fun j => (a j : ℝ)) = (hi : ℝ) ∧
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, feasible b → (lo : ℝ) ≤ realCost A t b := by
  obtain ⟨first, duals⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨data, pos⟩ := Bool.and_eq_true_iff.mp first
  obtain ⟨hs, h0, _, _, hq⟩ := of_decide_eq_true data
  refine ⟨hs, ⟨by simp [h0], Bernstein.check_sound a c pos⟩, ?_,
    dual_sound A signs lo box price atoms duals⟩
  rw [← hq]
  simp [realCost, cost, Rat.cast_sum, Rat.cast_mul, Rat.cast_max]

end Encabulator.PortableFilter

#print axioms Encabulator.PortableFilter.Bernstein.check_sound
#print axioms Encabulator.PortableFilter.checkBounds_sound
