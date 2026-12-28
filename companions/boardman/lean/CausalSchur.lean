import IntegralCoordinates

/-!
Causal integral Schur elimination on a completed ray.

The prefix topology makes every strictly delayed linear perturbation
topologically nilpotent. We construct its inverse from coherent finite
solutions, then exhibit the filtered contraction of the actual two-term
differential. No choice of a uniform truncation depth is needed. The
example at the end witnesses failure on an uncompleted direct sum.
-/

namespace RE2.Compression.CausalSchur
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates

variable {X Y Z U : Type} [Group X] [Group Y] [Group Z] [Group U]

/-- Additive notation in Boardman's subtraction-only group interface. -/
def plus (x y : X) := x - (0 - y)

theorem plus_zero (x : X) : plus x 0 = x := by
  unfold plus
  rw [Group.sub0,Group.sub0]

theorem zero_plus (x : X) : plus 0 x = x := Group.swap _ _

theorem plus_sub (x y z t : X) : plus (x-y) (z-t) = plus x z - plus y t := by
  unfold plus
  rw [Group.exch x (0-z) y (0-t), Group.exch 0 z 0 t, Group.sub0]

theorem map_plus {f : X → Y} (hf : Linear f) (x y : X) :
    f (plus x y) = plus (f x) (f y) := by
  unfold plus
  rw [hf.2,hf.2,hf.1]

theorem cancel (x y : X) : plus x y - y = x := by
  unfold plus
  conv => lhs; rhs; rw [← Group.sub0 y]
  rw [Group.exch, Group.sub0, Group.exch, Group.sub0, (Group.diff y y).mpr rfl, Group.sub0]

theorem move (x y z : X) : x - y = z ↔ x = plus z y := by
  constructor
  · intro h
    unfold plus
    rw [← h, Group.exch, (Group.diff y y).mpr rfl,Group.sub0,Group.sub0]
  · rintro rfl
    exact cancel _ _

theorem minus_common (x y z : X) : (x-y)-(x-z) = z-y := by
  have e : (0:X) - (y-z) = z-y := by
    conv => lhs; lhs; rw [← (Group.diff z z).mpr rfl]
    rw [Group.exch, (Group.diff z z).mpr rfl,Group.sub0]
  rw [Group.exch, (Group.diff x x).mpr rfl,e]

class Flag (X : Type) [Group X] where
  level : Int → Subgroup X
  mono : ∀ {s t x}, s ≤ t → (level t).mem x → (level s).mem x

def Before (s : Int) (x : Nat → X) : Prop := ∀ n : Nat, n < s → x n = 0

instance : Flag (Nat → X) where
  level s := ⟨Before s, fun _ _ => rfl, by
    intro x y hx hy n hn
    exact (Group.diff _ _).mpr ((hx n hn).trans (hy n hn).symm)⟩
  mono := by
    intro s t x h hx n hn
    exact hx n (by omega)

def At [Flag X] (s : Int) (x : X) := (Flag.level s).mem x

theorem at_zero [Flag X] (s : Int) : At s (0 : X) := (Flag.level s).closed.1

theorem at_sub [Flag X] {s : Int} {x y : X} (hx : At s x) (hy : At s y) :
    At s (x-y) := (Flag.level s).closed.2 hx hy

theorem at_plus [Flag X] {s : Int} {x y : X} (hx : At s x) (hy : At s y) :
    At s (plus x y) := at_sub hx (at_sub (at_zero _) hy)

instance [Flag X] [Flag Y] : Flag (Pair X Y) where
  level s := ⟨fun x => At s x.a ∧ At s x.b, ⟨at_zero _,at_zero _⟩,
    fun hx hy => ⟨at_sub hx.1 hy.1,at_sub hx.2 hy.2⟩⟩
  mono h hx := ⟨Flag.mono h hx.1,Flag.mono h hx.2⟩

/-- Filtered linear operators can be composed before taking any quotient. -/
structure Op (X Y : Type) [Group X] [Group Y] [Flag X] [Flag Y] where
  f : X → Y
  linear : Linear f
  filtered : ∀ {s x}, At s x → At s (f x)

namespace Op
variable [Flag X] [Flag Y] [Flag Z]

def identity (X : Type) [Group X] [Flag X] : Op X X :=
  ⟨fun x => x,⟨rfl,fun _ _ => rfl⟩,fun h => h⟩

def nil (X Y : Type) [Group X] [Group Y] [Flag X] [Flag Y] : Op X Y :=
  ⟨fun _ => 0,⟨rfl,fun _ _ => (Group.sub0 _).symm⟩,fun _ => at_zero _⟩

def comp (g : Op Y Z) (f : Op X Y) : Op X Z where
  f x := g.f (f.f x)
  linear := ⟨(congrArg g.f f.linear.1).trans g.linear.1,fun x y =>
    (congrArg g.f (f.linear.2 x y)).trans (g.linear.2 _ _)⟩
  filtered h := g.filtered (f.filtered h)

def sub (f g : Op X Y) : Op X Y where
  f x := f.f x - g.f x
  linear := by
    constructor
    · simp only [f.linear.1,g.linear.1,Group.sub0]
    · intro x y
      simp only [f.linear.2,g.linear.2]
      rw [Group.exch]
  filtered h := at_sub (f.filtered h) (g.filtered h)

def add (f g : Op X Y) : Op X Y where
  f x := plus (f.f x) (g.f x)
  linear := by
    constructor
    · simp only [f.linear.1,g.linear.1,plus_zero]
    · intro x y
      simp only [f.linear.2,g.linear.2,plus_sub]
  filtered h := at_plus (f.filtered h) (g.filtered h)

def fst (X Y : Type) [Group X] [Group Y] [Flag X] [Flag Y] : Op (Pair X Y) X :=
  ⟨Pair.a,⟨rfl,fun _ _ => rfl⟩,fun h => h.1⟩

def snd (X Y : Type) [Group X] [Group Y] [Flag X] [Flag Y] : Op (Pair X Y) Y :=
  ⟨Pair.b,⟨rfl,fun _ _ => rfl⟩,fun h => h.2⟩

def pair (f : Op X Y) (g : Op X Z) : Op X (Pair Y Z) where
  f x := ⟨f.f x,g.f x⟩
  linear := ⟨(pairEq _ _).mpr ⟨f.linear.1,g.linear.1⟩,fun x y =>
    (pairEq _ _).mpr ⟨f.linear.2 x y,g.linear.2 x y⟩⟩
  filtered h := ⟨f.filtered h,g.filtered h⟩

end Op

/-- Agreement in the first k coordinates, or equality modulo F^k. -/
def Agree (k : Nat) (x y : Nat → X) : Prop := ∀ n, n < k → x n = y n

theorem agree_iff (k : Nat) (x y : Nat → X) :
    Agree k x y ↔ At k (x - y) := by
  constructor
  · intro h n hn
    exact (Group.diff _ _).mpr (h n (by omega))
  · intro h n hn
    exact (Group.diff _ _).mp (h n (by omega))

theorem respects (a : Op (Nat → X) (Nat → Y)) {k : Nat} {x y : Nat → X}
    (h : Agree k x y) : Agree k (a.f x) (a.f y) := by
  apply (agree_iff _ _ _).mpr
  rw [← a.linear.2]
  exact a.filtered ((agree_iff _ _ _).mp h)

/-- Compatible representatives of the finite prefixes of a stream. -/
def Coherent (x : Nat → Nat → X) : Prop :=
  ∀ k m, k ≤ m → Agree k (x k) (x m)

def limit (x : Nat → Nat → X) (n : Nat) : X := x (n+1) n

omit [Group X] in
theorem limit_agrees {x : Nat → Nat → X} (hx : Coherent x) (k : Nat) :
    Agree k (limit x) (x k) :=
  fun n hn => hx (n+1) k hn n (Nat.lt_succ_self _)

omit [Group X] in
theorem separated {x y : Nat → X} (h : ∀ k, Agree k x y) : x = y :=
  funext fun n => h (n+1) n (Nat.lt_succ_self _)

omit [Group X] in
theorem complete {x : Nat → Nat → X} (hx : Coherent x) :
    ∃ z, (∀ k, Agree k z (x k)) ∧ ∀ y, (∀ k, Agree k y (x k)) → y = z :=
  ⟨limit x, limit_agrees hx, fun _ h => separated fun k n hn =>
    (h k n hn).trans (limit_agrees hx k n hn).symm⟩

def Strict (a : Op (Nat → X) (Nat → Y)) : Prop :=
  ∀ {s x}, At s x → At (s+1) (a.f x)

theorem improves {a : Op (Nat → X) (Nat → Y)} (ha : Strict a)
    {k : Nat} {x y : Nat → X} (h : Agree k x y) :
    Agree (k+1) (a.f x) (a.f y) := by
  apply (agree_iff _ _ _).mpr
  rw [← a.linear.2, Int.natCast_add, Int.natCast_one]
  exact ha ((agree_iff _ _ _).mp h)

/-- Geometric corrections at precision k. -/
def iterate (l : Op (Nat → X) (Nat → X)) : Nat → Op (Nat → X) (Nat → X)
  | 0 => Op.nil _ _
  | n+1 => (Op.identity _).add (l.comp (iterate l n))

theorem iterate_step (l : Op (Nat → X) (Nat → X)) (k : Nat) (y : Nat → X) (n : Nat) :
    (iterate l (k+1)).f y n = plus (y n) (l.f ((iterate l k).f y) n) := rfl

theorem compatible {l : Op (Nat → X) (Nat → X)} (hl : Strict l) (y : Nat → X) :
    Coherent (fun k => (iterate l k).f y) := by
  intro k
  induction k with
  | zero => intro m h n hn; omega
  | succ k ih =>
    intro m h n hn
    cases m with
    | zero => omega
    | succ m =>
      simp only [iterate_step]
      exact congrArg (plus (y n)) (improves hl (ih m (by omega)) n hn)

/-- No infinite addition. Coordinate n of the inverse uses n+1 iterates. -/
def series (l : Op (Nat → X) (Nat → X)) : Op (Nat → X) (Nat → X) where
  f y := limit fun k => (iterate l k).f y
  linear := ⟨funext fun n => congrFun (iterate l (n+1)).linear.1 n,fun x y =>
    funext fun n => congrFun ((iterate l (n+1)).linear.2 x y) n⟩
  filtered hx n hn := (iterate l (n+1)).filtered hx n hn

theorem at_precision {l : Op (Nat → X) (Nat → X)} (hl : Strict l)
    (k : Nat) (y : Nat → X) : Agree k ((series l).f y) ((iterate l k).f y) :=
  limit_agrees (compatible hl y) k

theorem series_right {l : Op (Nat → X) (Nat → X)} (hl : Strict l)
    (y : Nat → X) : (series l).f y - l.f ((series l).f y) = y := by
  apply (move _ _ _).mpr
  funext n
  exact congrArg (plus (y n)) (improves hl (at_precision hl n y) n (Nat.lt_succ_self n)).symm

/-- Even a solution only known modulo F^k is unique there. -/
theorem prefix_unique {l : Op (Nat → X) (Nat → X)} (hl : Strict l)
    (k : Nat) (x y : Nat → X) (h : Agree k (x-l.f x) (y-l.f y)) :
    Agree k x y := by
  induction k with
  | zero => intro n hn; omega
  | succ k ih =>
    intro n hn
    have e := improves hl (ih fun i hi => h i (by omega)) n hn
    have g : x n - l.f x n = y n - l.f y n := h n hn
    rw [e] at g
    apply (Group.diff _ _).mp
    rw [equalDiff g, (Group.diff _ _).mpr rfl]

theorem series_left {l : Op (Nat → X) (Nat → X)} (hl : Strict l)
    (x : Nat → X) : (series l).f (x - l.f x) = x := by
  apply separated
  intro k
  apply prefix_unique hl k
  rw [series_right hl]
  exact fun _ _ => rfl

theorem solve_prefix {l : Op (Nat → X) (Nat → X)} (hl : Strict l)
    (k : Nat) (x y : Nat → X) :
    Agree k (x - l.f x) y ↔ Agree k x ((iterate l k).f y) := by
  have E := at_precision hl k y
  constructor
  · intro h
    have q : Agree k x ((series l).f y) :=
      prefix_unique hl k _ _ (by rw [series_right hl]; exact h)
    exact fun n hn => (q n hn).trans (E n hn)
  · intro h
    have q : Agree k x ((series l).f y) := fun n hn => (h n hn).trans (E n hn).symm
    intro n hn
    have e : x n - l.f x n = (series l).f y n - l.f ((series l).f y) n := by
      rw [q n hn,respects l q n hn]
    exact e.trans
      (congrFun (series_right hl y) n)

/-- One additive coefficient. For integer matrices these are the
rectangular row maps acting within a single coefficient. -/
structure Coeff (X Y : Type) [Group X] [Group Y] where
  f : X → Y
  linear : Linear f

def point (a : Coeff X Y) : Op (Nat → X) (Nat → Y) where
  f x n := a.f (x n)
  linear := ⟨funext fun _ => a.linear.1,fun x y =>
    funext fun n => a.linear.2 (x n) (y n)⟩
  filtered := by
    intro s x hx n hn
    exact (congrArg a.f (hx n hn)).trans a.linear.1

def shift (x : Nat → X) : Nat → X
  | 0 => 0
  | n+1 => x n

def delay (X : Type) [Group X] : Op (Nat → X) (Nat → X) where
  f := shift
  linear := by
    constructor
    · funext n
      cases n <;> rfl
    · intro x y
      funext n
      cases n with
      | zero => exact (Group.sub0 _).symm
      | succ _ => rfl
  filtered := by
    intro s x hx n hn
    cases n with
    | zero => rfl
    | succ n => exact hx n (by omega)

theorem delay_strict : Strict (delay X) := by
  intro s x hx n hn
  cases n with
  | zero => rfl
  | succ n => exact hx n (by omega)

/-- Coefficients in order of increasing lag, with zero padding to the left. -/
def word : List (Coeff X Y) → Op (Nat → X) (Nat → Y)
  | [] => Op.nil _ _
  | a :: tail => (point a).add ((delay _).comp (word tail))

theorem word_head (a : Coeff X Y) (tail : List (Coeff X Y)) (x : Nat → X) :
    (word (a :: tail)).f x 0 = a.f (x 0) := plus_zero _

theorem word_step (a : Coeff X Y) (tail : List (Coeff X Y)) (x : Nat → X) (n : Nat) :
    (word (a :: tail)).f x (n+1) =
      plus (a.f (x (n+1))) ((word tail).f x n) := rfl

/-- A pivot includes the actual filtered inverse on the chosen group. -/
structure Pivot (X : Type) [Group X] [Flag X] where
  a : Op X X
  u : Op X X
  left : ∀ x, u.f (a.f x) = x
  right : ∀ y, a.f (u.f y) = y

/-- Normalize A₀ + z A₁ + ... to A₀ (1-L). -/
def correction (u : Coeff X X) (tail : List (Coeff X X)) :
    Op (Nat → X) (Nat → X) :=
  (Op.nil _ _).sub ((point u).comp ((delay _).comp (word tail)))

theorem correction_strict (u : Coeff X X) (tail : List (Coeff X X)) :
    Strict (correction u tail) :=
  fun hx => at_sub (at_zero _) ((point u).filtered (delay_strict ((word tail).filtered hx)))

/-- The diagonal inverse needs to be integral, even when it comes from a
basis change. The off-diagonal part needs no invertibility assumption. -/
structure UnitCoeff (X : Type) [Group X] where
  a : Coeff X X
  u : Coeff X X
  left : ∀ x, u.f (a.f x) = x
  right : ∀ y, a.f (u.f y) = y

theorem normalize (a : UnitCoeff X) (tail : List (Coeff X X)) (x : Nat → X) :
    (point a.u).f ((word (a.a :: tail)).f x) = x - (correction a.u tail).f x := by
  change (point a.u).f (plus ((point a.a).f x) ((delay _).f ((word tail).f x))) = _
  rw [map_plus (point a.u).linear, show (point a.u).f ((point a.a).f x) = x from
    funext fun n => a.left (x n)]
  rfl

def invert (a : UnitCoeff X) (tail : List (Coeff X X)) : Pivot (Nat → X) where
  a := word (a.a :: tail)
  u := (series (correction a.u tail)).comp (point a.u)
  left := by
    intro x
    change (series _).f ((point _).f ((word _).f x)) = x
    rw [normalize,series_left (correction_strict _ _)]
  right := by
    intro y
    have e : ∀ x, (point a.a).f ((point a.u).f x) = x := fun x => funext fun n => a.right (x n)
    have h := normalize a tail ((series (correction a.u tail)).f ((point a.u).f y))
    rw [series_right (correction_strict _ _)] at h
    exact (e _).symm.trans ((congrArg (point a.a).f h).trans (e _))

/-- The finite solves are the unique reductions of the global inverse modulo each F^k. -/
theorem inverse_prefix (a : UnitCoeff X) (tail : List (Coeff X X))
    (k : Nat) (x y : Nat → X) :
    Agree k ((word (a.a :: tail)).f x) y ↔
      Agree k x ((iterate (correction a.u tail) k).f ((point a.u).f y)) := by
  rw [← solve_prefix (correction_strict _ _), ← normalize a tail x]
  constructor
  · exact respects _
  · intro h n hn
    exact (a.right _).symm.trans ((congrArg a.a.f (h n hn)).trans (a.right _))

theorem cancel_first (x y z : X) : plus x y - plus x z = y-z := by
  rw [← plus_sub, (Group.diff x x).mpr rfl, zero_plus]

theorem minus_plus (x y : X) : plus (0-x) y = y-x := by
  unfold plus
  rw [minus_common]

variable [Flag X] [Flag Y] [Flag Z]

/-- Totalize a two-term complex, retaining its domain and range coordinates. -/
def twoTerm (d : Op X Y) : FilteredComplex (Pair X Y) where
  d x := ⟨0,d.f x.a⟩
  F := Flag.level
  linear := ⟨(pairEq _ _).mpr ⟨rfl,d.linear.1⟩,fun x y =>
    (pairEq _ _).mpr ⟨(Group.sub0 _).symm,d.linear.2 x.a y.a⟩⟩
  square _ := (pairEq _ _).mpr ⟨rfl,d.linear.1⟩
  mono h hx := Flag.mono h hx
  filtered hx := ⟨at_zero _,d.filtered hx.1⟩

namespace Blocks

variable (A : Pivot X) (B : Op Y X) (C : Op X Z) (F : Op Y Z)

def differential : Op (Pair X Y) (Pair X Z) :=
  ((A.a.comp (Op.fst _ _)).add (B.comp (Op.snd _ _))).pair
    ((C.comp (Op.fst _ _)).add (F.comp (Op.snd _ _)))

def schur : Op Y Z := F.sub (C.comp (A.u.comp B))

def source := twoTerm (differential A B C F)
def reduced := twoTerm (schur A B C F)

def project : Op (Pair (Pair X Y) (Pair X Z)) (Pair Y Z) :=
  ((Op.snd _ _).comp (Op.fst _ _)).pair
    (((Op.snd _ _).sub (C.comp (A.u.comp (Op.fst _ _)))).comp (Op.snd _ _))

def lift : Op (Pair Y Z) (Pair (Pair X Y) (Pair X Z)) :=
  ((((Op.nil _ _).sub (A.u.comp B)).pair (Op.identity _)).comp (Op.fst _ _)).pair
    ((Op.nil _ _).pair (Op.snd _ _))

def homotopy (A : Pivot X) (Y Z : Type) [Group Y] [Group Z] [Flag Y] [Flag Z] :
    Op (Pair (Pair X Y) (Pair X Z)) (Pair (Pair X Y) (Pair X Z)) :=
  (((A.u.comp (Op.fst _ _)).comp (Op.snd _ _)).pair (Op.nil _ _)).pair (Op.nil _ _)

theorem top (x : X) (y : Y) :
    A.u.f (plus (A.a.f x) (B.f y)) = plus x (A.u.f (B.f y)) := by
  rw [map_plus A.u.linear, A.left]

theorem projection :
    ∀ q, (project A C).f ((source A B C F).d q) =
      (reduced A B C F).d ((project A C).f q) := by
  rintro ⟨⟨x,y⟩,_⟩
  apply (pairEq _ _).mpr
  refine ⟨rfl, ?_⟩
  change plus (C.f x) (F.f y) - C.f (A.u.f (plus (A.a.f x) (B.f y))) =
    F.f y - C.f (A.u.f (B.f y))
  rw [top, map_plus C.linear, cancel_first]

theorem inclusion :
    ∀ q, (lift A B).f ((reduced A B C F).d q) =
      (source A B C F).d ((lift A B).f q) := by
  rintro ⟨y,_⟩
  apply (pairEq _ _).mpr
  constructor
  · apply (pairEq _ _).mpr
    refine ⟨?_,rfl⟩
    change 0 - A.u.f (B.f 0) = 0
    rw [B.linear.1,A.u.linear.1,Group.sub0]
  · apply (pairEq _ _).mpr
    constructor
    · change 0 = plus (A.a.f (0 - A.u.f (B.f y))) (B.f y)
      rw [A.a.linear.2,A.a.linear.1,A.right,minus_plus,(Group.diff _ _).mpr rfl]
    · change F.f y - C.f (A.u.f (B.f y)) = plus (C.f (0 - A.u.f (B.f y))) (F.f y)
      rw [C.linear.2,C.linear.1,minus_plus]

theorem split :
    ∀ q : Pair Y Z, (project A C).f ((lift A B).f q) = q := by
  rintro ⟨y,z⟩
  refine (pairEq _ _).mpr ⟨rfl,?_⟩
  change z - C.f (A.u.f 0) = z
  rw [A.u.linear.1,C.linear.1,Group.sub0]

theorem deformation (q : Pair (Pair X Y) (Pair X Z)) :
    q - (lift A B).f ((project A C).f q) =
      plus ((source A B C F).d ((homotopy A Y Z).f q))
        ((homotopy A Y Z).f ((source A B C F).d q)) := by
  obtain ⟨⟨x,y⟩,⟨u,v⟩⟩ := q
  refine (pairEq _ _).mpr ⟨?_,?_⟩
  · change Pair.mk (x - (0 - A.u.f (B.f y))) (y-y) =
      plus (0 : Pair X Y) ⟨A.u.f (plus (A.a.f x) (B.f y)),0⟩
    rw [zero_plus,top,(Group.diff y y).mpr rfl]
    rfl
  · change Pair.mk (u-0) (v - (v-C.f (A.u.f u))) =
      plus (Pair.mk (plus (A.a.f (A.u.f u)) (B.f 0)) (plus (C.f (A.u.f u)) (F.f 0))) 0
    rw [plus_zero,A.right,B.linear.1,F.linear.1,plus_zero,plus_zero,Group.sub0,Group.swap]

/-- Exact, filtered elimination on the completed objects themselves. -/
def contract : FilteredContraction (source A B C F) (reduced A B C F) where
  p := ⟨(project A C).f,(project A C).linear,(project A C).filtered,projection A B C F⟩
  i := ⟨(lift A B).f,(lift A B).linear,(lift A B).filtered,inclusion A B C F⟩
  h := (homotopy A Y Z).f
  linear := (homotopy A Y Z).linear
  filtered := (homotopy A Y Z).filtered
  split := split A B C
  homotopy := deformation A B C F

theorem side (x : Pair (Pair X Y) (Pair X Z)) (y : Pair Y Z) :
    (homotopy A Y Z).f ((homotopy A Y Z).f x) = 0 ∧
    (homotopy A Y Z).f ((lift A B).f y) = 0 ∧
    (project A C).f ((homotopy A Y Z).f x) = 0 := by
  have e : Pair.mk (Pair.mk (A.u.f 0) (0:Y)) (0:Pair X Z) = 0 := by
    rw [A.u.linear.1]; rfl
  refine ⟨e,e,?_⟩
  change Pair.mk (0:Y) (0 - C.f (A.u.f 0)) = 0
  rw [A.u.linear.1,C.linear.1,Group.sub0]
  rfl

/-- The receiving target still needs its own convergence hypotheses. -/
def transport : CoupleIso (source A B C F).couple (reduced A B C F).couple :=
  (contract A B C F).iso

theorem receive {T : Type} [Group T] (G : (reduced A B C F).couple.Target T)
    (cond : (reduced A B C F).couple.Conditional G)
    (re : (reduced A B C F).couple.REZero)
    (w : (reduced A B C F).couple.WZero) :
    (source A B C F).couple.Strong ((reduced A B C F).couple.Filtration G) :=
  (transport A B C F).symm.transferStrong G cond re w

end Blocks

namespace Bands
variable {P S T : Type} [Group P] [Group S] [Group T]
  (a : UnitCoeff P) (tail : List (Coeff P P))
  (b : List (Coeff S P)) (c : List (Coeff P T)) (f : List (Coeff S T))

/-- A finite lag list for each block, with arbitrary additive coefficients.
Empty lists give zero blocks. The pivot leading coefficient carries both
inverse laws. There are no restrictions on signs or on noncommuting lags. -/
def contract : FilteredContraction
    (Blocks.source (invert a tail) (word b) (word c) (word f))
    (Blocks.reduced (invert a tail) (word b) (word c) (word f)) :=
  Blocks.contract _ _ _ _

def transport : CoupleIso
    (Blocks.source (invert a tail) (word b) (word c) (word f)).couple
    (Blocks.reduced (invert a tail) (word b) (word c) (word f)).couple :=
  (contract a tail b c f).iso

/-- The selected complement has a compatible finite evaluation at every
precision, even when its impulse response has unbounded support. -/
theorem finite_schur (k : Nat) (x : Nat → S) :
    Agree k ((Blocks.schur (invert a tail) (word b) (word c) (word f)).f x)
      ((word f).f x - (word c).f ((iterate (correction a.u tail) k).f
        ((point a.u).f ((word b).f x)))) := by
  intro n hn
  have h := at_precision (correction_strict a.u tail) k ((point a.u).f ((word b).f x))
  exact congrArg (fun z => (word f).f x n - z) (respects (word c) h n hn)

end Bands

namespace ShiftExample

def one : Coeff Int Int := ⟨fun x => x,⟨rfl,fun _ _ => rfl⟩⟩

def minus : Coeff Int Int := ⟨fun x => 0-x,⟨rfl,by intro x y; dsimp; omega⟩⟩

def lead : UnitCoeff Int := ⟨one,one,fun _ => rfl,fun _ => rfl⟩

/-- Pivot 1-z. -/
def pivot := invert lead [minus]

def impulse (n : Nat) : Int := if n = 0 then 1 else 0

def ones (_ : Nat) : Int := 1

theorem single (a : Coeff Int Int) (x : Nat → Int) (n : Nat) :
    (word [a]).f x n = a.f (x n) := by
  cases n with
  | zero => exact word_head _ _ _
  | succ n => rw [word_step]; exact plus_zero _

theorem impulse_image : pivot.a.f ones = impulse := by
  funext n
  change (word [one,minus]).f ones n = impulse n
  cases n with
  | zero => exact word_head _ _ _
  | succ n =>
    rw [word_step,single]
    rfl

theorem infinite_inverse : pivot.u.f impulse = ones :=
  (congrArg pivot.u.f impulse_image).symm.trans (pivot.left _)

/-- The pivot maps finite support to finite support but is not onto there. -/
theorem no_sum_inverse :
    (∃ N, ∀ n : Nat, N ≤ n → impulse n = 0) ∧
    ¬ ∃ x, (∃ N, ∀ n : Nat, N ≤ n → x n = 0) ∧ pivot.a.f x = impulse := by
  refine ⟨⟨1,fun n h => ite_eq_right (by omega)⟩,?_⟩
  rintro ⟨x,⟨n,h⟩,e⟩
  have hx := (pivot.left x).symm.trans ((congrArg pivot.u.f e).trans infinite_inverse)
  have zero := h n (Nat.le_refl n)
  rw [hx] at zero
  exact (by decide : (1:Int) ≠ 0) zero

/-- For B=C=1 and F=0, even the residual has infinite impulse response. -/
theorem infinite_schur (n : Nat) :
    (Blocks.schur pivot (word [one]) (word [one]) (Op.nil _ _)).f impulse n = -1 := by
  change 0 - (word [one]).f (pivot.u.f ((word [one]).f impulse)) n = -1
  rw [single,show (word [one]).f impulse = impulse from funext (single _ _),infinite_inverse]
  rfl

end ShiftExample

end RE2.Compression.CausalSchur
