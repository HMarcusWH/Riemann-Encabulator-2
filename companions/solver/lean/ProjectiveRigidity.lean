/-!
Geometric and support bounds for projective configuration fillings.

This file works over any extension field K, with its base field given by
a predicate closed under field operations. The later support argument uses
a separate coefficient type. The finite orbit census and the ranks of
particular matrices are separate computations.
-/
namespace RE2.ProjectiveRigidity

open Lean.Grind

section Geometry
variable {K : Type} [Field K]

/-- Points in homogeneous coordinates. The missing affine value means infinity. -/
abbrev Point (K : Type) := Option K

def x (p : Point K) : K := p.getD 1
def y : Point K → K
  | none => 0
  | some _ => 1

def det (p q : Point K) := x p * y q - y p * x q

theorem det_zero {p q : Point K} : det p q = 0 ↔ p = q := by
  cases p <;> cases q <;> simp [det, x, y] <;> grind

/-- A projectivity with a matrix representative and nonzero homogeneous
rescalings for the chosen representatives of its point images. -/
structure Projectivity (K : Type) [Field K] where
  act : Point K → Point K
  a : K
  b : K
  c : K
  d : K
  regular : a*d - b*c ≠ 0
  scale : Point K → K
  nonzero : ∀ p, scale p ≠ 0
  top : ∀ p, a*x p + b*y p = scale p * x (act p)
  bottom : ∀ p, c*x p + d*y p = scale p * y (act p)

def Projectivity.delta (g : Projectivity K) := g.a*g.d - g.b*g.c

theorem scaled_det (g : Projectivity K) (p q : Point K) :
    g.scale p * g.scale q * det (g.act p) (g.act q) = g.delta * det p q := by
  calc
    _ = (g.scale p * x (g.act p)) * (g.scale q * y (g.act q)) -
        (g.scale p * y (g.act p)) * (g.scale q * x (g.act q)) := by
      unfold det
      grind
    _ = _ := by
      rw [← g.top, ← g.top, ← g.bottom, ← g.bottom]
      unfold Projectivity.delta det
      grind

theorem injective (g : Projectivity K) {p q : Point K} (h : g.act p = g.act q) : p = q := by
  have h₁ := scaled_det g p q
  have h₂ : g.delta ≠ 0 := g.regular
  have h₃ := det_zero.mpr h
  apply det_zero.mp
  grind

/-- Homogeneous numerator and denominator of the normalizing map taking
the ordered triple a,b,c to infinity, zero and one. -/
def top (a b c p : Point K) := det p b * det c a
def bottom (a b c p : Point K) := det p a * det c b

theorem separated {a b c p q : Point K}
    (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b)
    (eq : top a b c p * bottom a b c q = bottom a b c p * top a b c q) : p = q := by
  have identity : top a b c p * bottom a b c q - bottom a b c p * top a b c q =
      det p q * det b a * det c a * det c b := by
    unfold top bottom det
    grind
  have h₁ : det b a ≠ 0 := fun h => ab (det_zero.mp h).symm
  have h₂ : det c a ≠ 0 := fun h => ca (det_zero.mp h)
  have h₃ : det c b ≠ 0 := fun h => cb (det_zero.mp h)
  apply det_zero.mp
  grind

private theorem scale_pair (g : Projectivity K) (p a b c : Point K) :
    (g.scale p * g.scale a * g.scale b * g.scale c) *
      top (g.act a) (g.act b) (g.act c) (g.act p) =
      (g.delta * g.delta) * top a b c p := by
  unfold top
  calc
    _ = (g.scale p * g.scale b * det (g.act p) (g.act b)) *
        (g.scale c * g.scale a * det (g.act c) (g.act a)) := by grind
    _ = _ := by rw [scaled_det, scaled_det]; grind

private theorem compare_pairs {u v s t r w l m d e : K}
    (hl : l ≠ 0) (hm : m ≠ 0)
    (hu : l*u = d*r) (hv : l*v = d*w)
    (hs : m*s = e*r) (ht : m*t = e*w) : u*t = v*s := by
  have h : (l*m)*(u*t) = (l*m)*(v*s) := by
    calc
      _ = (l*u)*(m*t) := by grind
      _ = (l*v)*(m*s) := by rw [hu, ht, hv, hs]; grind
      _ = _ := by grind
  grind

theorem same_coordinate (g h : Projectivity K) (a b c p : Point K) :
    top (g.act a) (g.act b) (g.act c) (g.act p) *
      bottom (h.act a) (h.act b) (h.act c) (h.act p) =
    bottom (g.act a) (g.act b) (g.act c) (g.act p) *
      top (h.act a) (h.act b) (h.act c) (h.act p) := by
  have other (k : Projectivity K) :
      k.scale p * k.scale a * k.scale b * k.scale c *
        bottom (k.act a) (k.act b) (k.act c) (k.act p) =
        k.delta * k.delta * bottom a b c p := by
    have e : k.scale p * k.scale a * k.scale b = k.scale p * k.scale b * k.scale a := by grind
    rw [e]
    exact scale_pair k p b a c
  have nz (k : Projectivity K) : k.scale p * k.scale a * k.scale b * k.scale c ≠ 0 := by
    grind [Projectivity.nonzero]
  exact compare_pairs (nz g) (nz h) (scale_pair g p a b c) (other g)
    (scale_pair h p a b c) (other h)

theorem determined_by_triple (g h : Projectivity K) {a b c : Point K}
    (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b)
    (A : g.act a = h.act a) (B : g.act b = h.act b) (C : g.act c = h.act c) :
    g.act = h.act := by
  funext p
  have e := same_coordinate g h a b c p
  rw [A, B, C] at e
  exact separated (fun u => ab (injective h u)) (fun u => ca (injective h u))
    (fun u => cb (injective h u)) e

/-- F is represented by its image in K. -/
structure Base (K : Type) [Field K] where
  has : K → Prop
  zero : has 0
  one : has 1
  sub : ∀ {u v}, has u → has v → has (u - v)
  mul : ∀ {u v}, has u → has v → has (u * v)
  div : ∀ {u v}, has u → has v → v ≠ 0 → has (u / v)

def rational (F : Base K) (p : Point K) := F.has (x p) ∧ F.has (y p)

theorem rational_det {F : Base K} {p q : Point K}
    (hp : rational F p) (hq : rational F q) : F.has (det p q) :=
  F.sub (F.mul hp.1 hq.2) (F.mul hp.2 hq.1)

private theorem affine_recovery (F : Base K) {a b : Point K} {r s t : K}
    (ha : rational F a) (hb : rational F b) (hr : F.has r) (hs : F.has s)
    (ht : r * det (some t) a = s * det (some t) b)
    (hn : r * det none a ≠ s * det none b) : F.has t := by
  let d := r * y a - s * y b
  let n := r * x a - s * x b
  have hd : d ≠ 0 := by
    change r * (1 * y a - 0 * x a) ≠ s * (1 * y b - 0 * x b) at hn
    unfold d
    grind
  have e : t = n / d := by
    have mul : t * d = n := by
      change r * (t * y a - 1 * x a) = s * (t * y b - 1 * x b) at ht
      unfold d n
      grind
    have e : n / d * d = n := Field.div_mul_cancel hd
    grind
  rw [e]
  exact F.div (F.sub (F.mul hr ha.1) (F.mul hs hb.1))
    (F.sub (F.mul hr ha.2) (F.mul hs hb.2)) hd

/-- Two sublines are inverse images of the base line in charts g and h.
If three distinct points lie on both sublines, so does every point of the first. -/
theorem subline_transfer {F : Base K} {g h : Projectivity K} {a b c p : Point K}
    (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b)
    (ga : rational F (g.act a)) (gb : rational F (g.act b)) (gc : rational F (g.act c))
    (ha : rational F (h.act a)) (hb : rational F (h.act b)) (hc : rational F (h.act c))
    (gp : rational F (g.act p)) : rational F (h.act p) := by
  let u := top (g.act a) (g.act b) (g.act c) (g.act p)
  let v := bottom (g.act a) (g.act b) (g.act c) (g.act p)
  let r := u * det (h.act c) (h.act b)
  let s := v * det (h.act c) (h.act a)
  have hr : F.has r :=
    F.mul (F.mul (rational_det gp gb) (rational_det gc ga)) (rational_det hc hb)
  have hs : F.has s :=
    F.mul (F.mul (rational_det gp ga) (rational_det gc gb)) (rational_det hc ha)
  have eq (z : Point K) : r * det z (h.act a) = s * det z (h.act b) ↔
      u * bottom (h.act a) (h.act b) (h.act c) z =
      v * top (h.act a) (h.act b) (h.act c) z := by
    unfold r s top bottom
    grind
  have e := (eq _).mpr (same_coordinate g h a b c p)
  cases hp : h.act p with
  | none => exact ⟨F.one, F.zero⟩
  | some t =>
    rw [hp] at e
    have unique (z : Point K) (e' : r * det z (h.act a) = s * det z (h.act b)) :
        z = some t := by
      have ux : u ≠ 0 ∨ v ≠ 0 := by
        by_cases pb : p = b
        · right
          have e₁ : det (g.act p) (g.act a) ≠ 0 :=
            fun d => ab ((injective g (det_zero.mp d)).symm.trans pb)
          have e₂ : det (g.act c) (g.act b) ≠ 0 := fun d => cb (injective g (det_zero.mp d))
          unfold v bottom
          grind
        · left
          have e₁ : det (g.act p) (g.act b) ≠ 0 := fun d => pb (injective g (det_zero.mp d))
          have e₂ : det (g.act c) (g.act a) ≠ 0 := fun d => ca (injective g (det_zero.mp d))
          unfold u top
          grind
      apply separated (a := h.act a) (b := h.act b) (c := h.act c)
        (fun d => ab (injective h d)) (fun d => ca (injective h d)) (fun d => cb (injective h d))
      have e₁ := (eq z).mp e'
      have e₂ := (eq _).mp e
      grind
    exact ⟨affine_recovery F ha hb hr hs e (fun e' => nomatch unique none e'), F.one⟩

def identityChart (K : Type) [Field K] : Projectivity K where
  act p := p
  a := 1
  b := 0
  c := 0
  d := 1
  regular := by grind
  scale _ := 1
  nonzero _ := by grind
  top _ := by grind
  bottom _ := by grind

/-- Rationalizing one ordered triple makes the entire base point action
rational, including both directions of membership. -/
theorem preserves_base {F : Base K} {g : Projectivity K} {a b c : Point K}
    (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b)
    (ha : rational F a) (hb : rational F b) (hc : rational F c)
    (ga : rational F (g.act a)) (gb : rational F (g.act b)) (gc : rational F (g.act c))
    (p : Point K) : rational F (g.act p) ↔ rational F p :=
  ⟨subline_transfer (h := identityChart K) ab ca cb ga gb gc ha hb hc,
   subline_transfer (g := identityChart K) ab ca cb ha hb hc ga gb gc⟩

def DefinedOver (F : Base K) (g : Projectivity K) :=
  ∃ m : K, m ≠ 0 ∧ F.has (m*g.a) ∧ F.has (m*g.b) ∧ F.has (m*g.c) ∧ F.has (m*g.d)

/-- Recover the four matrix entries up to scalar from the images U,V,W
of infinity, zero and one. The second column has relative scale
det(U,W) / det(W,V). -/
theorem matrix_descent {F : Base K} {g : Projectivity K}
    (preserves : ∀ p, rational F p → rational F (g.act p)) : DefinedOver F g := by
  let U := g.act none
  let V := g.act (some 0)
  let W := g.act (some 1)
  have hu : rational F U := preserves _ ⟨F.one, F.zero⟩
  have hv : rational F V := preserves _ ⟨F.zero, F.one⟩
  have hw : rational F W := preserves _ ⟨F.one, F.one⟩
  let m := (g.scale none)⁻¹
  have hm : m * g.scale none = 1 := Field.inv_mul_cancel (g.nonzero _)
  have nz : det W V ≠ 0 := by
    intro e
    have bad : (1:K) = 0 := Option.some.inj (injective g (det_zero.mp e))
    exact Field.zero_ne_one bad.symm
  have ratio : m * g.scale (some 0) = det U W / det W V := by
    have e₁ : g.scale none * g.scale (some 1) * det U W = g.delta := by
      unfold U W
      rw [scaled_det]
      change _ * (1 * 1 - 0 * 1) = _
      grind
    have e₂ : g.scale (some 1) * g.scale (some 0) * det W V = g.delta := by
      unfold W V
      rw [scaled_det]
      change _ * (1 * 1 - 1 * 0) = _
      grind
    have e₃ : det U W / det W V * det W V = det U W := Field.div_mul_cancel nz
    have := g.nonzero (some 1)
    grind
  have hr : F.has (m * g.scale (some 0)) := ratio.symm ▸
    F.div (rational_det hu hw) (rational_det hw hv) nz
  have a : g.a*1 + g.b*0 = g.scale none * x U := g.top none
  have c : g.c*1 + g.d*0 = g.scale none * y U := g.bottom none
  have b : g.a*0 + g.b*1 = g.scale (some 0) * x V := g.top (some 0)
  have d : g.c*0 + g.d*1 = g.scale (some 0) * y V := g.bottom (some 0)
  refine ⟨m,by grind,?_,?_,?_,?_⟩
  · rw [show m*g.a = x U by grind]
    exact hu.1
  · rw [show m*g.b = (m*g.scale (some 0))*x V by grind]
    exact F.mul hr hv.1
  · rw [show m*g.c = y U by grind]
    exact hu.2
  · rw [show m*g.d = (m*g.scale (some 0))*y V by grind]
    exact F.mul hr hv.2

/-- An orbit equivalence between rational tuples with at least three
distinct points has a rational matrix representative. This applies to
permuted tuples and hence to stabilizers as well. -/
theorem orbit_descent {F : Base K} {g : Projectivity K} {a b c : Point K}
    (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b)
    (ha : rational F a) (hb : rational F b) (hc : rational F c)
    (ga : rational F (g.act a)) (gb : rational F (g.act b)) (gc : rational F (g.act c)) :
    DefinedOver F g :=
  matrix_descent (fun p => (preserves_base ab ca cb ha hb hc ga gb gc p).mpr)

private theorem scalar_action {g : Projectivity K} (a : g.a = g.d)
    (b : g.b = 0) (c : g.c = 0) : g.act = id := by
  funext p
  apply det_zero.mp
  change x (g.act p) * y p - y (g.act p) * x p = 0
  have := g.top p
  have := g.bottom p
  have := g.nonzero p
  grind

private theorem fixed_equation {g : Projectivity K} {t : K}
    (fixed : g.act (some t) = some t) : (g.c*t + g.d - g.a)*t = g.b := by
  have e := g.top (some t)
  have f := g.bottom (some t)
  rw [fixed] at e f
  change g.a*t + g.b*1 = g.scale (some t)*t at e
  change g.c*t + g.d*1 = g.scale (some t)*1 at f
  grind

/-- A nonidentity base projectivity with a base fixed point cannot fix a
foreign point. Handle infinity separately. For two distinct finite roots
the sum is (a-d)/c. No separability or characteristic hypothesis is needed. -/
theorem fixed_point_descent {F : Base K} {g : Projectivity K}
    (base : DefinedOver F g) (nontrivial : g.act ≠ id)
    {p q : Point K} (hp : rational F p) (fp : g.act p = p) (fq : g.act q = q) :
    rational F q := by
  obtain ⟨m,hm,ha,hb,hc,hd⟩ := base
  cases q with
  | none => exact ⟨F.one,F.zero⟩
  | some t =>
    refine ⟨?_,F.one⟩
    change F.has t
    have et := fixed_equation fq
    by_cases zero : g.c = 0
    · have diff : m*g.d - m*g.a ≠ 0 := by
        intro e
        apply nontrivial
        exact scalar_action (by grind) (by grind) zero
      have mul : m*g.b / (m*g.d - m*g.a) * (m*g.d - m*g.a) = m*g.b :=
        Field.div_mul_cancel diff
      rw [show t = m*g.b / (m*g.d - m*g.a) by grind]
      exact F.div hb (F.sub hd ha) diff
    · cases p with
      | none =>
        have e := g.bottom none
        rw [fp] at e
        change g.c*1 + g.d*0 = g.scale none * 0 at e
        grind
      | some u =>
        have eu := fixed_equation fp
        have hu : F.has u := hp.1
        by_cases same : t = u
        · exact same.symm ▸ hu
        · have e : (t-u)*(g.c*(t+u)+g.d-g.a) = 0 := by grind
          have linear : g.c*(t+u)+g.d-g.a = 0 := by grind
          have nz : m*g.c ≠ 0 := by grind
          have mul : (m*g.a - m*g.d)/(m*g.c) * (m*g.c) = m*g.a - m*g.d :=
            Field.div_mul_cancel nz
          rw [show t = (m*g.a - m*g.d)/(m*g.c) - u by grind]
          exact F.sub (F.div (F.sub ha hd) hc nz) hu

/-- The deletion arguments concern distinct points, regardless of orientation. -/
structure Configuration (K : Type) (n : Nat) where
  pt : Fin n → Point K
  distinct : ∀ {i j}, pt i = pt j → i = j

variable {n : Nat}

def OnBase (F : Base K) (Y : Configuration K n) (skipList : List (Fin n)) :=
  ∃ g : Projectivity K, ∀ i, i ∉ skipList → rational F (g.act (Y.pt i))

private theorem complement (skipList : List (Fin n)) :
    ∃ ys : List (Fin n), ys.Nodup ∧ n ≤ ys.length + skipList.length ∧
      ∀ i ∈ ys, i ∉ skipList := by
  induction skipList with
  | nil => exact ⟨List.finRange n, List.nodup_finRange _, by simp, by simp⟩
  | cons a xs ih =>
    obtain ⟨ys, unique, bound, outside⟩ := ih
    refine ⟨ys.erase a, unique.erase a, ?_, ?_⟩
    · simp only [List.length_cons]
      by_cases h : a ∈ ys
      · rw [List.length_erase_of_mem h]; omega
      · rw [List.erase_of_not_mem h]; omega
    · intro i hi
      have ne : i ≠ a := fun e => unique.not_mem_erase (e ▸ hi)
      simp [ne, outside i (List.erase_subset hi)]

private theorem three_outside {skipList : List (Fin n)} (many : skipList.length + 3 ≤ n) :
    ∃ i j k, i ≠ j ∧ k ≠ i ∧ k ≠ j ∧ i ∉ skipList ∧ j ∉ skipList ∧ k ∉ skipList := by
  obtain ⟨ys, unique, bound, outside⟩ := complement skipList
  match ys with
  | [] | [_] | [_,_] => simp at bound; omega
  | i :: j :: k :: _ =>
    refine ⟨i,j,k,?_,?_,?_,outside i (by simp),outside j (by simp),outside k (by simp)⟩
    all_goals simp only [List.nodup_cons, List.mem_cons] at unique; grind

/-- If two subsets contain a common triple, their union is on the same
subline. The list S contains all the discarded positions. -/
private theorem join {F : Base K} {Y : Configuration K n}
    {s t : List (Fin n)} (hs : OnBase F Y s) (ht : OnBase F Y t)
    (S u : List (Fin n)) (many : S.length + 3 ≤ n)
    (left : s ⊆ S) (right : t ⊆ S)
    (meet : ∀ i, i ∈ s → i ∈ t → i ∈ u) : OnBase F Y u := by
  obtain ⟨g,G⟩ := hs
  obtain ⟨h,H⟩ := ht
  obtain ⟨i,j,k,ij,ki,kj,hi,hj,hk⟩ := three_outside many
  refine ⟨h, ?_⟩
  intro m hm
  by_cases e : m ∈ t
  · exact subline_transfer
      (fun a => ij (Y.distinct a)) (fun a => ki (Y.distinct a)) (fun a => kj (Y.distinct a))
      (G i (fun x => hi (left x))) (G j (fun x => hj (left x))) (G k (fun x => hk (left x)))
      (H i (fun x => hi (right x))) (H j (fun x => hj (right x))) (H k (fun x => hk (right x)))
      (G m (fun x => hm (meet m x e)))
  · exact H m e

/-- Applies also to the four-point blocks in a foreign pentad. -/
theorem one_base_face {F : Base K} {Y : Configuration K n}
    (size : 5 ≤ n) (foreign : ¬ OnBase F Y []) {i j : Fin n}
    (hi : OnBase F Y [i]) (hj : OnBase F Y [j]) : i = j := by
  by_cases eq : i = j
  · exact eq
  · apply False.elim
    apply foreign
    refine join hi hj [i,j] [] size ?_ ?_ ?_
    all_goals simp [List.subset_def] <;> grind

/-- Encode four-point blocks by the two deleted positions, in increasing order. -/
abbrev Pair := Fin 6 × Fin 6

def holes (p : Pair) : List (Fin 6) := [p.1, p.2]

def Block (F : Base K) (Y : Configuration K 6) (p : Pair) :=
  p.1 < p.2 ∧ OnBase F Y (holes p)

theorem disjoint_holes {F : Base K} {Y : Configuration K 6}
    (noFace : ∀ i, ¬ OnBase F Y [i]) {p q : Pair}
    (hp : Block F Y p) (hq : Block F Y q)
    {i : Fin 6} (pi : i ∈ holes p) (qi : i ∈ holes q) : p = q := by
  by_cases eq : p = q
  · exact eq
  · obtain ⟨lt,pbase⟩ := hp
    obtain ⟨lt',qbase⟩ := hq
    apply False.elim
    apply noFace i
    refine join pbase qbase [i, if i = p.1 then p.2 else p.1,
      if i = q.1 then q.2 else q.1] [i] (by simp) ?_ ?_ ?_
    all_goals
      simp only [List.subset_def, holes, List.mem_cons, List.not_mem_nil] at *
      grind

/-- Every block lies in exactly two geometric faces. Under the no-face
hypothesis these incidence pairs are disjoint, before taking coinvariants. -/
theorem three_block_ceiling {F : Base K} {Y : Configuration K 6}
    (noFace : ∀ i, ¬ OnBase F Y [i]) (blocks : List Pair)
    (distinct : blocks.Nodup) (valid : ∀ p ∈ blocks, Block F Y p) :
    blocks.length ≤ 3 := by
  have count : (blocks.flatMap holes).length = 2 * blocks.length := by
    induction blocks with
    | nil => rfl
    | cons p ps ih =>
      rw [List.flatMap_cons, List.length_append, ih (List.nodup_cons.mp distinct).2
        (fun q h => valid q (by simp [h]))]
      simp [holes]; omega
  have unique : (blocks.flatMap holes).Nodup := by
    induction blocks with
    | nil => simp
    | cons p ps ih =>
      obtain ⟨fresh,rest⟩ := List.nodup_cons.mp distinct
      have hp := valid p (by simp)
      rw [List.flatMap_cons, List.nodup_append]
      have smaller : ∀ q ∈ ps, Block F Y q := fun q h => valid q (by simp [h])
      refine ⟨by simp [holes, Fin.ne_of_lt hp.1], ih rest smaller ?_, ?_⟩
      · simp [holes] at count ⊢
        omega
      · intro i pi j hj eq
        obtain ⟨q,hq,qj⟩ := List.mem_flatMap.mp hj
        have pq := disjoint_holes noFace hp (smaller q hq) pi (eq.symm ▸ qj)
        exact fresh (pq.symm ▸ hq)
  have bound := unique.length_le_of_subset (l₂ := List.finRange 6)
    (fun {_} _ => List.mem_finRange _)
  rw [List.length_finRange, count] at bound
  omega
end Geometry

section Projection
variable {K R I E J : Type} [Field K] [Field R]

/-- A row vector, indexed either by base or by extension orbits.
Every column includes its scalar coefficient. -/
abbrev Vec (I R : Type) := I → R

def plus (a b : Vec I R) : Vec I R := fun i => a i + b i

def total : List (Vec I R) → Vec I R
  | [] => fun _ => 0
  | v :: vs => plus v (total vs)

private theorem zero_left (r : R) : 0 + r = r := by grind

theorem total_append (xs ys : List (Vec I R)) :
    total (xs ++ ys) = plus (total xs) (total ys) := by
  induction xs with
  | nil =>
    funext i
    exact (zero_left _).symm
  | cons x xs ih =>
    rw [List.cons_append, total, ih, total]
    funext i
    exact (Semiring.add_assoc _ _ _).symm

private theorem term_of_nonzero {A : Type} (f : A → Vec I R)
    (xs : List A) (i : I) (h : total (xs.map f) i ≠ 0) : ∃ a ∈ xs, f a i ≠ 0 := by
  induction xs with
  | nil => exact False.elim (h rfl)
  | cons a xs ih =>
    by_cases ha : f a i = 0
    · simp [total, plus, ha, zero_left] at h
      obtain ⟨b,hb,hi⟩ := ih h
      exact ⟨b,by simp [hb],hi⟩
    · exact ⟨a,by simp,ha⟩

/-- Zero or a scalar multiple of a single coordinate vector. -/
def UnitColumn (v : Vec I R) := ∀ i j, v i ≠ 0 → v j ≠ 0 → i = j

def Sparse (v : Vec I R) (n : Nat) :=
  ∃ rows : List I, rows.length ≤ n ∧ ∀ i, v i ≠ 0 → i ∈ rows

/-- D is the dictionary of allowed weighted base boundaries. -/
def Augment (D : Vec I R → Prop) (v : Vec I R) := D v ∨ UnitColumn v

def Fills (D : Vec I R → Prop) (z : Vec I R) (n : Nat) :=
  ∃ xs : List (Vec I R), xs.length ≤ n ∧ (∀ x ∈ xs, D x) ∧ total xs = z

def project (baseRow : I → E) (x : Vec E R) : Vec I R := fun i => x (baseRow i)

theorem project_total (baseRow : I → E) (xs : List (Vec E R)) :
    project baseRow (total xs) = total (xs.map (project baseRow)) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rw [List.map_cons, total, total, ← ih]
    rfl

/-- A weighted boundary records each signed face before combining repeated
orbits. A face killed by its stabilizer may be the zero vector. -/
structure Column (K E R : Type) where
  config : Configuration K 6
  face : Fin 6 → Vec E R

def boundary (c : Column K E R) := total ((List.finRange 6).map c.face)

/-- Interface to the orbit computation. Each face has at most one orbit
row. A face contributing to a base row lies on a base subline. A whole
base tuple contributes a member of the unaugmented dictionary. -/
structure Valid (F : Base K) (baseRow : I → E) (D : Vec I R → Prop)
    (c : Column K E R) : Prop where
  row : ∀ j, UnitColumn (project baseRow (c.face j))
  trace : ∀ j i, c.face j (baseRow i) ≠ 0 → OnBase F c.config [j]
  old : OnBase F c.config [] → D (project baseRow (boundary c))

theorem foreign_projection {F : Base K} {baseRow : I → E} {D : Vec I R → Prop}
    {c : Column K E R} (hc : Valid F baseRow D c) (foreign : ¬ OnBase F c.config []) :
    UnitColumn (project baseRow (boundary c)) := by
  intro i j hi hj
  obtain ⟨u,_,hu⟩ := term_of_nonzero c.face (List.finRange 6) (baseRow i) hi
  obtain ⟨v,_,hv⟩ := term_of_nonzero c.face (List.finRange 6) (baseRow j) hj
  have e := one_base_face (by decide : 5 ≤ 6) foreign (hc.trace u i hu) (hc.trace v j hv)
  subst v
  exact hc.row u i j hu hv

/-- Any extension filling projects to at most as many weighted columns
from the augmented dictionary [D | I]. -/
theorem projection {F : Base K} {baseRow : I → E} {D : Vec I R → Prop}
    (xs : List (Column K E R)) (valid : ∀ c ∈ xs, Valid F baseRow D c) :
    Fills (Augment D) (project baseRow (total (xs.map boundary))) xs.length := by
  refine ⟨(xs.map boundary).map (project baseRow), by simp, ?_, (project_total _ _).symm⟩
  intro y hy
  obtain ⟨x,hx,rfl⟩ := List.mem_map.mp hy
  obtain ⟨c,hc,rfl⟩ := List.mem_map.mp hx
  by_cases old : OnBase F c.config []
  · exact Or.inl ((valid c hc).old old)
  · exact Or.inr (foreign_projection (valid c hc) old)

theorem support_transfer {F : Base K} {baseRow : I → E} {D : Vec I R → Prop}
    {z : Vec I R} {n : Nat} (exclude : ¬ Fills (Augment D) z n)
    (xs : List (Column K E R)) (valid : ∀ c ∈ xs, Valid F baseRow D c)
    (target : project baseRow (total (xs.map boundary)) = z) : n < xs.length := by
  obtain ⟨ys,size,ok,eq⟩ := projection xs valid
  by_cases h : xs.length ≤ n
  · exact False.elim (exclude ⟨ys, Nat.le_trans size h, ok, eq.trans target⟩)
  · omega

private theorem sparse_total (xs : List (Vec I R))
    (units : ∀ x ∈ xs, UnitColumn x) : Sparse (total xs) xs.length := by
  induction xs with
  | nil => exact ⟨[], Nat.le_refl _, fun _ h => False.elim (h rfl)⟩
  | cons x xs ih =>
    obtain ⟨rows, size, covered⟩ := ih (fun y h => units y (by simp [h]))
    have tail (i : I) (h : total (x::xs) i ≠ 0) (hx : x i = 0) : i ∈ rows := by
      exact covered i (by simpa [total, plus, hx, zero_left] using h)
    by_cases nz : ∃ j, x j ≠ 0
    · obtain ⟨j,hj⟩ := nz
      refine ⟨j :: rows, Nat.succ_le_succ size, ?_⟩
      intro i hi
      by_cases hx : x i = 0
      · exact List.mem_cons.mpr (Or.inr (tail i hi hx))
      · exact List.mem_cons.mpr (Or.inl (units x (by simp) i j hx hj))
    · exact ⟨rows,Nat.le.step size,fun i hi =>
        tail i hi (by by_cases h : x i = 0; exact h; exact False.elim (nz ⟨i,h⟩))⟩

private theorem split_columns {D : Vec I R → Prop} (xs : List (Vec I R))
    (ok : ∀ x ∈ xs, Augment D x) :
    ∃ ys zs : List (Vec I R), ys.length + zs.length = xs.length ∧
      (∀ y ∈ ys, D y) ∧ (∀ z ∈ zs, UnitColumn z) ∧
      plus (total ys) (total zs) = total xs := by
  induction xs with
  | nil =>
    refine ⟨[],[],rfl,by simp,by simp,?_⟩
    funext i
    exact zero_left _
  | cons x xs ih =>
    obtain ⟨ys,zs,size,old,units,e⟩ := ih (fun y h => ok y (by simp [h]))
    rw [total, ← e]
    rcases ok x (by simp) with d | u
    · refine ⟨x::ys,zs,by simp; omega,?_,units,?_⟩
      · intro y hy
        rcases List.mem_cons.mp hy with rfl | h
        · exact d
        · exact old y h
      · funext i
        exact Semiring.add_assoc _ _ _
    · refine ⟨ys,x::zs,by simp; omega,old,?_,?_⟩
      · intro z hz
        rcases List.mem_cons.mp hz with rfl | h
        · exact u
        · exact units z h
      · funext i
        simp only [total, plus]
        grind

/-- The properties of d₅ used for the residual. In particular every admitted
base boundary is a cycle. -/
structure CycleTest (D : Vec I R → Prop) (J : Type) where
  d : Vec I R → Vec J R
  additive : ∀ a b, d (plus a b) = plus (d a) (d b)
  kills : ∀ x, D x → ∀ i, d x i = 0

variable {D : Vec I R → Prop}

def Cycle (T : CycleTest D J) (z : Vec I R) := ∀ i, T.d z i = 0

private theorem residual_cycle (T : CycleTest D J) (ys : List (Vec I R))
    (ok : ∀ y ∈ ys, D y) (v : Vec I R) (cyc : Cycle T (plus (total ys) v)) : Cycle T v := by
  induction ys with
  | nil =>
    have e : plus (total []) v = v := by funext i; exact zero_left _
    rwa [e] at cyc
  | cons y ys ih =>
    apply ih (fun a h => ok a (by simp [h]))
    intro i
    have e : plus (total (y::ys)) v = plus y (plus (total ys) v) := by
      funext j
      exact Semiring.add_assoc _ _ _
    have h := cyc i
    rw [e, T.additive] at h
    simpa [plus, T.kills y (ok y (by simp)), zero_left] using h

/-- A strict improvement produces a nonzero residual cycle with at most k
occupied coordinates, which cannot be filled with k base columns. -/
theorem collapse_criterion (T : CycleTest D J) {z : Vec I R} {n : Nat}
    (cyc : Cycle T z) (short : Fills (Augment D) z n) (strict : ¬ Fills D z n) :
    ∃ k ≤ n, ∃ v, Cycle T v ∧ v ≠ (fun _ => 0) ∧ Sparse v k ∧ ¬ Fills D v k := by
  obtain ⟨xs,size,ok,rfl⟩ := short
  obtain ⟨ys,zs,count,old,units,e⟩ := split_columns xs ok
  have residual : Cycle T (total zs) := residual_cycle T ys old _ (e.symm ▸ cyc)
  have impossible : ¬ Fills D (total zs) zs.length := by
    rintro ⟨us,bound,admit,eq⟩
    apply strict
    refine ⟨ys ++ us, by rw [List.length_append]; omega, ?_, ?_⟩
    · intro a ha
      rcases List.mem_append.mp ha with h | h
      · exact old a h
      · exact admit a h
    · rw [total_append, eq, e]
  have nz : total zs ≠ (fun _ => 0) := fun h =>
    impossible ⟨[], Nat.zero_le _, by simp, h.symm⟩
  exact ⟨zs.length, by omega, total zs, residual, nz, sparse_total _ units, impossible⟩

/-- A sparse-cycle bound suffices to remove all projected foreign terms.
Only cycles up to the proposed filling budget have to be considered. -/
theorem rigidity (T : CycleTest D J) {z : Vec I R} {n : Nat}
    (replace : ∀ k ≤ n, ∀ v, Cycle T v → v ≠ (fun _ => 0) → Sparse v k → Fills D v k)
    (cyc : Cycle T z) (short : Fills (Augment D) z n) : Fills D z n := by
  by_cases h : Fills D z n
  · exact h
  · obtain ⟨k,size,v,hv,nz,sp,bad⟩ := collapse_criterion T cyc short h
    exact False.elim (bad (replace k size v hv nz sp))

/-- The rank shortcut requires an actual filling bound for all cycles.
It cannot follow from a kernel dimension alone without exactness. -/
theorem rank_criterion (T : CycleTest D J) {r : Nat}
    (fill : ∀ v, Cycle T v → Fills D v r)
    (minimum : ∀ k v, Cycle T v → v ≠ (fun _ => 0) → Sparse v k → r ≤ k)
    {z : Vec I R} {n : Nat} (cyc : Cycle T z) (short : Fills (Augment D) z n) :
    Fills D z n := by
  refine rigidity T ?_ cyc short
  intro k _ v hv nz sp
  obtain ⟨xs,size,ok,eq⟩ := fill v hv
  exact ⟨xs, Nat.le_trans size (minimum k v hv nz sp), ok, eq⟩
end Projection

#print axioms det_zero
#print axioms scaled_det
#print axioms injective
#print axioms separated
#print axioms same_coordinate
#print axioms determined_by_triple
#print axioms rational_det
#print axioms subline_transfer
#print axioms preserves_base
#print axioms matrix_descent
#print axioms orbit_descent
#print axioms fixed_point_descent
#print axioms one_base_face
#print axioms disjoint_holes
#print axioms three_block_ceiling
#print axioms total_append
#print axioms project_total
#print axioms foreign_projection
#print axioms projection
#print axioms support_transfer
#print axioms collapse_criterion
#print axioms rigidity
#print axioms rank_criterion

end RE2.ProjectiveRigidity
