import Boardman

/-!
Scalar layers of a quotient image, using Boardman's subtractive abelian groups.

Mathematical source: HMarcusWH/zeta-23-lean, commit
c60de92bdcee566dcf9436fc26fecb2dc8ed09ad, Zeta23/Step4Compression/Common/
QuotientImageFiltration.lean and TruncatedImageFiltration.lean.
The proofs below use quotient representatives and additive maps only. For
a module, multiplication by a scalar on each side commutes with the map.
No division, choice of complement, or valuation is used.
-/
namespace RE2.Boardman.QuotientLayers
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]

/-- Membership in the image, retaining an actual preimage witness. -/
def image {S : Type u} {T : Type v} (P : S → Prop) (f : S → T) (y : T) : Prop :=
  ∃ x, P x ∧ f x = y

structure Subgroup (X : Type u) [Group X] where
  mem : X → Prop
  closed : Closed mem

private theorem selfSub (x : X) : x - x = 0 := (Group.diff x x).mpr rfl

namespace Subgroup

/-- In a subtractive group, differences of members give the subgroup sum. -/
def join (P Q : Subgroup X) : Subgroup X where
  mem x := ∃ a b, P.mem a ∧ Q.mem b ∧ a - b = x
  closed := by
    refine ⟨⟨0,0,P.closed.1,Q.closed.1,selfSub _⟩, ?_⟩
    rintro _ _ ⟨a,b,ha,hb,rfl⟩ ⟨c,d,hc,hd,rfl⟩
    exact ⟨a-c,b-d,P.closed.2 ha hc,Q.closed.2 hb hd,Group.exch a c b d⟩

def map (P : Subgroup X) (f : X → Y) (hf : Linear f) : Subgroup Y where
  mem := image P.mem f
  closed := by
    refine ⟨⟨0,P.closed.1,hf.1⟩,?_⟩
    rintro _ _ ⟨x,hx,rfl⟩ ⟨y,hy,rfl⟩
    exact ⟨x-y,P.closed.2 hx hy,hf.2 _ _⟩

def ker (f : X → Y) (hf : Linear f) : Subgroup X where
  mem x := f x = 0
  closed := by
    refine ⟨hf.1, ?_⟩
    intro x y hx hy
    rw [hf.2, hx, hy, selfSub]

def setoid (P : Subgroup X) : Setoid X where
  r x y := P.mem (x-y)
  iseqv := by
    have rev : ∀ {x y}, P.mem (x-y) → P.mem (y-x) := by
      intro x y h
      have e := Group.exch y y x y
      rw [selfSub, Group.sub0] at e
      rw [← e]
      exact P.closed.2 P.closed.1 h
    refine ⟨fun x => by rw [selfSub]; exact P.closed.1, rev, ?_⟩
    intro x y z xy yz
    have h := P.closed.2 xy (rev yz)
    rwa [Group.exch, selfSub, Group.sub0] at h

def Mod (P : Subgroup X) := Quotient P.setoid

def cls (P : Subgroup X) (x : X) : P.Mod := Quotient.mk P.setoid x

theorem cls_eq (P : Subgroup X) (x y : X) : P.cls x = P.cls y ↔ P.mem (x-y) :=
  ⟨Quotient.exact, @Quotient.sound _ P.setoid x y⟩

private def minus (P : Subgroup X) (x y : P.Mod) : P.Mod :=
  Quotient.liftOn₂ x y (fun a b => P.cls (a-b)) (by
    intro a b c d hac hbd
    apply (P.cls_eq _ _).mpr
    rw [Group.exch]
    exact P.closed.2 hac hbd)

instance (P : Subgroup X) : Group P.Mod where
  zero := P.cls 0
  sub := P.minus
  diff := by
    intro a b
    refine Quotient.inductionOn₂ a b ?_
    intro x y
    change P.cls (x-y) = P.cls 0 ↔ P.cls x = P.cls y
    rw [cls_eq, Group.sub0, cls_eq]
  sub0 := by
    intro a
    refine Quotient.inductionOn a ?_
    intro x
    exact congrArg P.cls (Group.sub0 x)
  swap := by
    intro a b
    refine Quotient.inductionOn₂ a b ?_
    intro x y
    exact congrArg P.cls (Group.swap x y)
  exch := by
    intro a b c d
    refine Quotient.inductionOn₂ a b ?_
    intro x y
    refine Quotient.inductionOn₂ c d ?_
    intro z t
    exact congrArg P.cls (Group.exch x y z t)

theorem cls_zero (P : Subgroup X) (x : X) : P.cls x = 0 ↔ P.mem x := by
  change P.cls x = P.cls 0 ↔ _
  rw [P.cls_eq, Group.sub0]

theorem cls_linear (P : Subgroup X) : Linear P.cls := ⟨rfl, fun _ _ => rfl⟩

end Subgroup

/-- A scalar action on the two groups with its commuting square.
The two scalars below need only commute across f, independently. -/
structure Multiplier (f : X → Y) where
  src : X → X
  dst : Y → Y
  srcLinear : Linear src
  dstLinear : Linear dst
  commutes : ∀ x, f (src x) = dst (f x)

def range {S : Type u} {T : Type v} (f : S → T) (y : T) : Prop := ∃ x, f x = y

/-- Descend an additive map through a pair of quotient relations. -/
def descend (P : Subgroup X) (Q : Subgroup Y) (f : X → Y) (hf : Linear f)
    (h : ∀ x, P.mem x → Q.mem (f x)) : P.Mod → Q.Mod :=
  Quotient.lift (fun x => Q.cls (f x)) (by
    intro x y he
    apply (Q.cls_eq _ _).mpr
    rw [← hf.2]
    exact h _ he)

theorem descend_linear (P : Subgroup X) (Q : Subgroup Y) (f : X → Y) (hf : Linear f)
    (h : ∀ x, P.mem x → Q.mem (f x)) : Linear (descend P Q f hf h) := by
  refine ⟨congrArg Q.cls hf.1, ?_⟩
  intro a b
  refine Quotient.inductionOn₂ a b ?_
  intro x y
  exact congrArg Q.cls (hf.2 x y)

/-- Quotienting by K, the whole kernel and b(A) leaves precisely the
extra kernel coming from the inverse image of T. Images are taken in
ambient quotients, so no containment of K or ker f in A is needed. -/
theorem quotient_image_filtration
    (A K : Subgroup X) (N : Subgroup Y) (f : X → Y) (hf : Linear f)
    (hK : ∀ x, K.mem x → N.mem (f x)) (a b : Multiplier f) :
    let L := (K.join (Subgroup.ker f hf)).join (A.map b.src b.srcLinear)
    let T := N.join ((A.map f hf).map b.dst b.dstLinear)
    ∃ g : L.Mod → T.Mod, Linear g ∧
      (∀ x, g (L.cls x) = T.cls (f x)) ∧
      (fun z => g z = 0) = image (fun x => T.mem (f x)) L.cls ∧
      range g = image (range f) T.cls ∧
      image (image (image A.mem a.src) L.cls) g =
        image (image (image A.mem f) a.dst) T.cls := by
  intro L T
  have compat : ∀ x, L.mem x → T.mem (f x) := by
    rintro _ ⟨_,_,⟨u,v,hu,hv,rfl⟩,⟨w,hw,rfl⟩,rfl⟩
    change f v = 0 at hv
    rw [hf.2, hf.2, hv, Group.sub0, b.commutes]
    exact ⟨_,_,hK u hu,⟨f w,⟨w,hw,rfl⟩,rfl⟩,rfl⟩
  let g := descend L T f hf compat
  have onRep : ∀ x, g (L.cls x) = T.cls (f x) := fun _ => rfl
  refine ⟨g, descend_linear _ _ _ _ _, onRep, ?_, ?_, ?_⟩
  · funext z
    apply propext
    constructor
    · refine Quotient.inductionOn z ?_
      intro x hx
      exact ⟨x,(T.cls_zero _).mp hx,rfl⟩
    · rintro ⟨x,hx,rfl⟩
      exact (T.cls_zero _).mpr hx
  · funext z
    apply propext
    constructor
    · rintro ⟨x,rfl⟩
      refine Quotient.inductionOn x ?_
      intro u
      exact ⟨f u,⟨u,rfl⟩,rfl⟩
    · rintro ⟨_,⟨x,rfl⟩,rfl⟩
      exact ⟨L.cls x,rfl⟩
  · funext z
    apply propext
    constructor
    · rintro ⟨_,⟨_,⟨x,hx,rfl⟩,rfl⟩,rfl⟩
      exact ⟨_,⟨_,⟨x,hx,rfl⟩,rfl⟩,congrArg T.cls (a.commutes x).symm⟩
    · rintro ⟨_,⟨_,⟨x,hx,rfl⟩,rfl⟩,rfl⟩
      exact ⟨_,⟨_,⟨x,hx,rfl⟩,rfl⟩,congrArg T.cls (a.commutes x)⟩

/-- Repeated application, with the zeroth power acting as the identity. -/
def power (p : X → X) : Nat → X → X
  | 0, x => x
  | n+1, x => p (power p n x)

theorem power_linear (p : X → X) (hp : Linear p) (n : Nat) :
    Linear (power p n) := by
  induction n with
  | zero => exact ⟨rfl, fun _ _ => rfl⟩
  | succ n ih =>
    constructor
    · rw [power, ih.1, hp.1]
    · intro x y
      rw [power, ih.2, hp.2]
      rfl

omit [Group X] in
theorem power_add (p : X → X) (m n : Nat) (x : X) :
    power p (m+n) x = power p m (power p n x) := by
  induction m with
  | zero => rw [Nat.zero_add]; rfl
  | succ m ih => rw [Nat.succ_add, power, ih]; rfl

/-- Supply successive layers to quotient_image_filtration using one multiplier. -/
def Multiplier.pow {f : X → Y} (p : Multiplier f) (n : Nat) : Multiplier f where
  src := power p.src n
  dst := power p.dst n
  srcLinear := power_linear _ p.srcLinear n
  dstLinear := power_linear _ p.dstLinear n
  commutes := by
    intro x
    induction n with
    | zero => rfl
    | succ n ih => rw [power, p.commutes, ih]; rfl

/-- B + p^a(A), without a direct sum hypothesis. -/
def truncated (A B : Subgroup X) (p : X → X) (hp : Linear p) (a : Nat) : Subgroup X :=
  B.join (A.map (power p a) (power_linear p hp a))

/-- The extra j-a powers move the whole truncated image into the jth
layer. Stability of B, automatic for scalar multiplication on a submodule,
is explicit here because p can be any additive endomorphism. -/
theorem pow_sub_smul_mem_truncated_image
    (A B : Subgroup X) (p : X → X) (hp : Linear p)
    (stable : ∀ x, B.mem x → B.mem (p x))
    {a j : Nat} (ha : a ≤ j) (x : X) (hx : (truncated A B p hp a).mem x) :
    (truncated A B p hp j).mem (power p (j-a) x) := by
  obtain ⟨u,_,hu,⟨w,hw,rfl⟩,rfl⟩ := hx
  have keep : ∀ n, B.mem (power p n u) := by
    intro n
    induction n with
    | zero => exact hu
    | succ n ih => exact stable _ ih
  rw [(power_linear p hp (j-a)).2, ← power_add, Nat.sub_add_cancel ha]
  exact ⟨_,_, keep _, ⟨w,hw,rfl⟩,rfl⟩

end RE2.Boardman.QuotientLayers
