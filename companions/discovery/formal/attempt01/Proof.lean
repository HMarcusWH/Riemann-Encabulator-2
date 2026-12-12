module
public import Mathlib.LinearAlgebra.Basis.VectorSpace
public import Mathlib.LinearAlgebra.Isomorphisms

@[expose] public section
namespace EncabulatorDiscovery

universe u v w z a b
variable {K : Type u} [Field K]
variable {V : Type v} {U : Type w} {W : Type z} {Y : Type a} {S : Type b}
variable [AddCommGroup V] [Module K V] [AddCommGroup U] [Module K U]
variable [AddCommGroup W] [Module K W] [AddCommGroup Y] [Module K Y]
variable [AddCommGroup S] [Module K S]

def FibreConstant (D : V →ₗ[K] U) (C : V →ₗ[K] W) : Prop :=
  ∀ x y, D x = D y → C x = C y

/-- Kernel inclusion exactly characterizes validity of a linear decoder on the full domain. -/
def FibreCriterion (D : V →ₗ[K] U) (C : V →ₗ[K] W) : Prop :=
  (FibreConstant D C ↔ LinearMap.ker D ≤ LinearMap.ker C) ∧
  (FibreConstant D C ↔ ∃ L : U →ₗ[K] W, C = L.comp D)

/-- Execute the transition indexed by the first label, then execute the suffix. -/
def evolve {I : Type*} (A : I → V →ₗ[K] V) : List I → V → V
  | [], x => x
  | i :: is, x => evolve A is (A i x)

def Intertwines {I : Type*} (D : V →ₗ[K] U) (A : I → V →ₗ[K] V)
    (R : I → U →ₗ[K] U) : Prop :=
  ∀ i, D.comp (A i) = (R i).comp D

/-- Local checks transport the readout for every finite list, including the empty list. -/
def WordSound {I : Type*} (D : V →ₗ[K] U) (A : I → V →ₗ[K] V)
    (R : I → U →ₗ[K] U) (C : V →ₗ[K] W) (L : U →ₗ[K] W) : Prop :=
  Intertwines D A R → C = L.comp D →
  ∀ is x, C (evolve A is x) = L (evolve R is (D x))

/-- Two independently checked reductions can be composed at their common interface. -/
def ComposeSound {I : Type*} (D : V →ₗ[K] U) (E : U →ₗ[K] Y)
    (A : I → V →ₗ[K] V) (R : I → U →ₗ[K] U) (B : I → Y →ₗ[K] Y) : Prop :=
  Intertwines D A R → Intertwines E R B → Intertwines (E.comp D) A B

/-- A word-output reconstruction check guarantees exactly the right equivalence relation
    and makes every other sound reduction at least as informative. -/
def MinimalReduction {I J : Type*} (D : V →ₗ[K] U) (A : I → V →ₗ[K] V)
    (R : I → U →ₗ[K] U) (C : V →ₗ[K] W) (L : U →ₗ[K] W)
    (ws : J → List I) (reconstruct : (J → W) → U) : Prop :=
  Intertwines D A R → C = L.comp D →
  (∀ x, reconstruct (fun j => C (evolve A (ws j) x)) = D x) →
  (∀ x y, D x = D y ↔ ∀ is, C (evolve A is x) = C (evolve A is y)) ∧
  (∀ (E : V →ₗ[K] Y) (B : I → Y →ₗ[K] Y) (M : Y →ₗ[K] W),
    Intertwines E A B → C = M.comp E → ∃ F : Y →ₗ[K] U, D = F.comp E)

/-- Exact original-coordinate witness rules for a scalar target on a feasible fibre. -/
def EvidenceSound (A : V →ₗ[K] S) (C : V →ₗ[K] K) (obs : S) (x : V) : Prop :=
  A x = obs →
  ((∀ dual : S →ₗ[K] K, C = dual.comp A → ∀ y, A y = obs → C y = dual obs) ∧
   (∀ z, A z = 0 → C z ≠ 0 → A (x + z) = obs ∧ C (x + z) ≠ C x))

/-- An exact dual inconsistency certificate excludes every original-coordinate solution. -/
def InconsistencySound (A : V →ₗ[K] S) (obs : S) (dual : S →ₗ[K] K) : Prop :=
  dual.comp A = 0 → dual obs ≠ 0 → ¬ ∃ x, A x = obs

end EncabulatorDiscovery

namespace EncabulatorDiscovery

universe u v w z a b
variable {K : Type u} [Field K]
variable {V : Type v} {U : Type w} {W : Type z} {Y : Type a} {S : Type b}
variable [AddCommGroup V] [Module K V] [AddCommGroup U] [Module K U]
variable [AddCommGroup W] [Module K W] [AddCommGroup Y] [Module K Y]
variable [AddCommGroup S] [Module K S]

theorem fibre_criterion (D : V →ₗ[K] U) (C : V →ₗ[K] W) : FibreCriterion D C := by
  have kernel : FibreConstant D C ↔ LinearMap.ker D ≤ LinearMap.ker C := by
    constructor
    · intro h z hz
      change C z = 0
      change D z = 0 at hz
      simpa only [map_zero] using h z 0 (hz.trans (map_zero D).symm)
    · intro h x y heq
      have hz : x - y ∈ LinearMap.ker D := by
        change D (x - y) = 0
        rw [map_sub, heq, sub_self]
      have hv := h hz
      change C (x - y) = 0 at hv
      rwa [map_sub, sub_eq_zero] at hv
  refine ⟨kernel, ?_⟩
  constructor
  · intro h
    let cQuot := (LinearMap.ker D).liftQ C (kernel.mp h)
    let r := cQuot.comp D.quotKerEquivRange.symm.toLinearMap
    obtain ⟨f, hf⟩ := r.exists_extend
    refine ⟨f, ?_⟩
    ext x
    have hx := LinearMap.congr_fun hf ⟨D x, LinearMap.mem_range_self D x⟩
    change f (D x) = cQuot (D.quotKerEquivRange.symm ⟨D x, LinearMap.mem_range_self D x⟩) at hx
    rw [LinearMap.quotKerEquivRange_symm_apply_image] at hx
    exact hx.symm
  · rintro ⟨L, h⟩ x y hxy
    rw [h]
    simpa only [LinearMap.comp_apply] using congrArg L hxy

theorem word_sound {I : Type*} (D : V →ₗ[K] U) (A : I → V →ₗ[K] V)
    (R : I → U →ₗ[K] U) (C : V →ₗ[K] W) (L : U →ₗ[K] W) : WordSound D A R C L := by
  intro ha hc
  have transport : ∀ is x, D (evolve A is x) = evolve R is (D x) := by
    intro is
    induction is with
    | nil => intro x; rfl
    | cons i is ih =>
      intro x
      simp only [evolve]
      rw [ih]
      exact congrArg (evolve R is) (LinearMap.congr_fun (ha i) x)
  intro is x
  rw [hc, LinearMap.comp_apply, transport]

theorem compose_sound {I : Type*} (D : V →ₗ[K] U) (E : U →ₗ[K] Y)
    (A : I → V →ₗ[K] V) (R : I → U →ₗ[K] U) (B : I → Y →ₗ[K] Y) :
    ComposeSound D E A R B := by
  intro hD hE i
  ext x
  exact (congrArg E (LinearMap.congr_fun (hD i) x)).trans
    (LinearMap.congr_fun (hE i) (D x))

theorem minimal_reduction {I J : Type*} (D : V →ₗ[K] U) (A : I → V →ₗ[K] V)
    (R : I → U →ₗ[K] U) (C : V →ₗ[K] W) (L : U →ₗ[K] W)
    (ws : J → List I) (reconstruct : (J → W) → U) :
    MinimalReduction (Y := Y) D A R C L ws reconstruct := by
  intro hd hc hf
  have allWords := word_sound D A R C L hd hc
  have eqFibre (x y : V) :
      D x = D y ↔ ∀ is, C (evolve A is x) = C (evolve A is y) := by
    constructor
    · intro h is
      rw [allWords is x, allWords is y, h]
    · intro h
      rw [← hf x, ← hf y]
      exact congrArg reconstruct (funext fun j => h (ws j))
  refine ⟨eqFibre, ?_⟩
  intro E B M he hm
  have eh := word_sound E A B C M he hm
  apply (fibre_criterion E D).2.mp
  intro x y heq
  apply (eqFibre x y).mpr
  intro is
  rw [eh is x, eh is y, heq]

theorem evidence_sound (A : V →ₗ[K] S) (C : V →ₗ[K] K) (obs : S) (x : V) :
    EvidenceSound A C obs x := by
  intro hx
  constructor
  · intro dual h y hy
    rw [h, LinearMap.comp_apply, hy]
  · intro z hz hcz
    constructor
    · rw [map_add, hx, hz, add_zero]
    · rw [map_add]
      intro heq
      apply hcz
      exact add_left_cancel (heq.trans (add_zero (C x)).symm)

theorem inconsistency_sound (A : V →ₗ[K] S) (obs : S) (dual : S →ₗ[K] K) :
    InconsistencySound A obs dual := by
  intro hd hn ⟨x, hx⟩
  have z := LinearMap.congr_fun hd x
  apply hn
  simpa only [LinearMap.comp_apply, hx, LinearMap.zero_apply] using z

#print axioms fibre_criterion
#print axioms word_sound
#print axioms compose_sound
#print axioms minimal_reduction
#print axioms evidence_sound
#print axioms inconsistency_sound
end EncabulatorDiscovery
