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
