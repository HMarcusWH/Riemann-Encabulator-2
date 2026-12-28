import CausalSupport

/-!
A finite functional graph scatters each basis vector to one strictly later
level. The product map is defined by a finite sum at each output coordinate.
All convergence statements below are for the tail filtration on the declared
levels. In particular a pair of states can encode a paired bilateral ray.
-/
namespace RE2.Compression.WeightedShift
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates
open RE2.Compression.CausalSchur RE2.Compression.CausalTarget
open RE2.Compression.CausalSupport RE2.Compression.Slots

structure Graph (r : Nat) where
  next : Fin r → Fin r
  q : Fin r → Nat
  d : Fin r → Nat
  mult : ∀ i, 0 < q i
  delay : ∀ i, 0 < d i

abbrev State (r : Nat) := Fin r → Int
abbrev Stream (r : Nat) := Nat → State r

variable {r : Nat}

def level (g : Graph r) (i : Fin r) (n : Nat) := n * g.q i + g.d i
def origin (g : Graph r) (i : Fin r) (k : Nat) := (k - g.d i) / g.q i

theorem raises (g : Graph r) (i : Fin r) (n : Nat) : n < level g i n := by
  have := Nat.le_mul_of_pos_right n (g.mult i)
  have := g.delay i
  unfold level
  omega

theorem recover (g : Graph r) (i : Fin r) (n : Nat) :
    origin g i (level g i n) = n := by
  unfold origin level
  rw [Nat.add_sub_cancel, Nat.mul_div_cancel _ (g.mult i)]

def total (f : Fin r → Int) : List (Fin r) → Int
  | [] => 0
  | i :: l => f i + total f l

theorem total_zero (l : List (Fin r)) (f : Fin r → Int) (h : ∀ i ∈ l, f i = 0) :
    total f l = 0 := by
  induction l with
  | nil => rfl
  | cons i l ih =>
    rw [total,h i (by simp),ih (fun j hj => h j (by simp [hj])),Int.add_zero]

theorem total_sub (f a b : Fin r → Int) (h : ∀ i, f i = a i - b i)
    (l : List (Fin r)) : total f l = total a l - total b l := by
  induction l with
  | nil => rfl
  | cons i l ih => simp only [total,h,ih]; omega

theorem total_one (l : List (Fin r)) (f : Fin r → Int) (s : Fin r)
    (hs : s ∈ l) (nd : l.Nodup) (h : ∀ i, i ≠ s → f i = 0) :
    total f l = f s := by
  induction l with
  | nil => contradiction
  | cons i l ih =>
    rw [List.nodup_cons] at nd
    rw [total]
    by_cases e : i = s
    · subst i
      rw [total_zero l f (by rintro j hj; exact h j (by rintro rfl; exact nd.1 hj)), Int.add_zero]
    · rw [h i e,Int.zero_add]
      exact ih ((List.mem_cons.mp hs).resolve_left (Ne.symm e)) nd.2

def contribution (g : Graph r) (w : State r) (x : Stream r) (k : Nat) (j i : Fin r) :=
  if level g i (origin g i k) = k ∧ g.next i = j then w i * x (origin g i k) i else 0

def scatter (g : Graph r) (w : State r) (x : Stream r) (k : Nat) (j : Fin r) :=
  total (contribution g w x k j) (List.finRange r)

theorem predecessor {g : Graph r} {w : State r} {x : Stream r} {k : Nat} {j : Fin r}
    (h : scatter g w x k j ≠ 0) :
    ∃ i n, level g i n = k ∧ g.next i = j ∧ w i ≠ 0 ∧ x n i ≠ 0 := by
  apply Classical.byContradiction
  intro no
  apply h
  apply total_zero
  intro i _
  unfold contribution
  split
  next e =>
    by_cases a : w i = 0
    · rw [a,Int.zero_mul]
    by_cases b : x (origin g i k) i = 0
    · rw [b,Int.mul_zero]
    exact (no ⟨i,_,e.1,e.2,a,b⟩).elim
  next => rfl

theorem progress (g : Graph r) (w : State r) {s : Int} {x : Stream r}
    (hx : At s x) : At (s+1) (scatter g w x) := by
  intro k hk
  funext j
  apply Classical.byContradiction
  intro h
  obtain ⟨i,n,e,_,_,nz⟩ := predecessor h
  have := raises g i n
  exact nz (congrFun (hx n (by omega)) i)

def shiftOp (g : Graph r) (w : State r) : Op (Stream r) (Stream r) where
  f := scatter g w
  linear := by
    constructor
    · funext k j
      apply total_zero
      intro i _
      unfold contribution
      split
      · exact Int.mul_zero _
      · rfl
    · intro x y
      funext k j
      apply total_sub
      intro i
      unfold contribution
      split
      · exact Int.mul_sub _ _ _
      · rfl
  filtered hx := Flag.mono (by omega) (progress g w hx)

theorem strict (g : Graph r) (w : State r) : Strict (shiftOp g w) :=
  fun hx => progress g w hx

def productA (g : Graph r) (w : State r) := (Op.identity _).sub (shiftOp g w)

def productPivot (g : Graph r) (w : State r) : Pivot (Stream r) where
  a := productA g w
  u := series (shiftOp g w)
  left := series_left (strict g w)
  right := series_right (strict g w)


/-- The nonzero path condition is universal in the starting state. -/
def Live (g : Graph r) (w : State r) (i : Fin r) (k : Nat) :=
  ∀ j, j < k → w (power g.next j i) ≠ 0

def Cut (g : Graph r) (w : State r) :=
  ∀ i k, 0 < k → power g.next k i = i → ¬ Live g w i k

def killed (g : Graph r) (w : State r) (i : Fin r) : Nat → Prop
  | 0 => False
  | k+1 => w i = 0 ∨ killed g w (g.next i) k

theorem live_step (g : Graph r) (w : State r) (i : Fin r) (k : Nat) :
    Live g w i (k+1) ↔ w i ≠ 0 ∧ Live g w (g.next i) k := by
  constructor
  · intro h
    refine ⟨h 0 (by omega),fun j hj => ?_⟩
    have e := h (j+1) (by omega)
    rw [power_add] at e
    exact e
  · rintro ⟨a,b⟩ j hj
    cases j with
    | zero => exact a
    | succ j =>
      rw [power_add]
      exact b j (by omega)

theorem kills (g : Graph r) (w : State r) (i : Fin r) (k : Nat) :
    killed g w i k ↔ ¬ Live g w i k := by
  induction k generalizing i with
  | zero =>
    exact ⟨False.elim,fun h => h (fun j hj => by omega)⟩
  | succ k ih => rw [killed,ih,live_step]; exact by grind

theorem forever {g : Graph r} {w : State r} {i : Fin r} {k : Nat}
    (pos : 0 < k) (cycle : power g.next k i = i) (live : Live g w i k) (j : Nat) :
    w (power g.next j i) ≠ 0 := by
  induction j using Nat.strongRecOn with
  | ind j ih =>
    by_cases h : j < k
    · exact live j h
    have e : power g.next j i = power g.next (j-k) i := by
      conv => lhs; arg 2; rw [show j = j-k+k by omega]
      rw [power_add,cycle]
    rw [e]
    exact ih _ (by omega)

/-- Erasing a visited vertex bounds the length of every live path if
there is no live cycle. The last vertex also has to be represented. -/
theorem consumes {g : Graph r} {w : State r} (cut : Cut g w) (i : Fin r)
    (k : Nat) (live : Live g w i k) (l : List (Fin r))
    (hl : ∀ j, j ≤ k → power g.next j i ∈ l) : k < l.length := by
  induction k generalizing i l with
  | zero => exact List.length_pos_of_mem (hl 0 (by omega))
  | succ k ih =>
    have step : k < (l.erase i).length := by
      apply ih _ ((live_step _ _ _ _).mp live).2
      intro j hj
      have neq : power g.next j (g.next i) ≠ i := by
        intro e
        refine cut i (j+1) (by omega) ?_ (fun u hu => live u (by omega))
        rw [power_add]
        exact e
      rw [List.mem_erase_of_ne neq]
      have m := hl (j+1) (by omega)
      rw [power_add] at m
      exact m
    have hi : i ∈ l := hl 0 (by omega)
    rw [List.length_erase_of_mem hi] at step
    omega

theorem path_test (g : Graph r) (w : State r) :
    Cut g w ↔ ∀ i, killed g w i r := by
  constructor
  · intro cut i
    apply (kills _ _ _ _).mpr
    intro live
    have u := consumes cut i r live (List.finRange r) (fun _ _ => List.mem_finRange _)
    rw [List.length_finRange] at u
    omega
  · intro h i k pos cycle live
    exact (kills g w i r).mp (h i) fun j _ => forever pos cycle live j

theorem tracePath (g : Graph r) (w : State r) (x : Stream r) (k : Nat)
    (n : Nat) (j : Fin r) (nz : power (shiftOp g w).f k x n j ≠ 0) :
    ∃ i, Live g w i k ∧ power g.next k i = j := by
  induction k generalizing n j with
  | zero => exact ⟨j, fun _ h => by omega, rfl⟩
  | succ k ih =>
    obtain ⟨u,m,_,next,live,val⟩ := predecessor (g:=g) (w:=w) (x:=power (shiftOp g w).f k x)
      (k:=n) (j:=j) nz
    obtain ⟨i,h,rfl⟩ := ih m u val
    refine ⟨i,?_,next⟩
    intro l hl
    by_cases e : l = k
    · subst l; exact live
    exact h _ (by omega)

theorem nilpotent {g : Graph r} {w : State r} (cut : Cut g w) (x : Stream r) :
    power (shiftOp g w).f r x = 0 := by
  funext n j
  apply Classical.byContradiction
  intro h
  obtain ⟨i,a,_⟩ := tracePath g w x r n j h
  exact (kills g w i r).mp ((path_test g w).mp cut i) a


variable {X : Type} [Group X]

instance : Flag (Direct X) where
  level s := ⟨fun x => At s x.val, at_zero _, fun hx hy => at_sub hx hy⟩
  mono := by
    intro s t x h hx
    exact Flag.mono (x:=x.val) h hx

theorem finiteBound (l : List (Fin r)) (f : Fin r → Nat) : ∃ m, ∀ i ∈ l, f i < m := by
  induction l with
  | nil => exact ⟨0,fun _ h => by contradiction⟩
  | cons i l ih =>
    obtain ⟨m,hm⟩ := ih
    refine ⟨max (f i+1) m,?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with e | e
    · subst j; omega
    · have := hm j e; omega

theorem finite_scatter (g : Graph r) (w : State r) {x : Stream r}
    (hx : (finite _).mem x) : (finite _).mem ((shiftOp g w).f x) := by
  obtain ⟨N,hN⟩ := hx.1
  obtain ⟨m,hm⟩ := finiteBound (List.finRange r) (fun i => level g i N)
  refine ⟨⟨m,?_⟩,fun _ _ => trivial⟩
  intro k hk
  funext j
  apply Classical.byContradiction
  intro h
  obtain ⟨i,n,e,_,_,nz⟩ := predecessor (x:=x) (g:=g) (w:=w) (k:=k) (j:=j) h
  have b : n < N := by
    apply Classical.byContradiction
    intro p
    exact nz (congrFun (hN n (by omega)) i)
  have f : level g i N < m := hm _ (List.mem_finRange i)
  have := Nat.mul_le_mul_right (g.q i) (Nat.le_of_lt b)
  unfold level at e f
  omega

def restrictFin (a : Op (Nat → X) (Nat → X))
    (h : ∀ {x}, (finite _).mem x → (finite _).mem (a.f x)) :
    Op (Direct X) (Direct X) where
  f x := ⟨a.f x.val,h x.ok⟩
  linear := ⟨Layer.Rep.ext a.linear.1,fun x y => Layer.Rep.ext (a.linear.2 x.val y.val)⟩
  filtered := by
    intro s x hx
    exact a.filtered (x:=x.val) hx

def sumR (g : Graph r) (w : State r) := restrictFin (shiftOp g w) (finite_scatter g w)
def sumA (g : Graph r) (w : State r) := (Op.identity _).sub (sumR g w)

theorem finite_iterate (g : Graph r) (w : State r) (k : Nat) {x : Stream r}
    (hx : (finite _).mem x) : (finite _).mem ((iterate (shiftOp g w) k).f x) := by
  induction k with
  | zero => exact (finite _).closed.1
  | succ k ih =>
    have cl := (finite (State r)).closed
    exact cl.2 hx (cl.2 cl.1 (finite_scatter g w ih))

theorem telescoping (l : Op (Nat → X) (Nat → X)) (k : Nat) (x : Nat → X) :
    (iterate l k).f (x-l.f x) = x - power l.f k x := by
  induction k with
  | zero => exact ((Group.diff x x).mpr rfl).symm
  | succ k ih =>
    change plus (x-l.f x) (l.f ((iterate l k).f (x-l.f x))) = x - l.f (power l.f k x)
    rw [ih, l.linear.2, plus, Group.exch, Group.swap, Group.sub0]

theorem finite_inverse {g : Graph r} {w : State r} (cut : Cut g w) {x : Stream r}
    (hx : (finite _).mem x) : (finite _).mem ((series (shiftOp g w)).f x) := by
  let l := shiftOp g w
  have e := telescoping l r ((series l).f x)
  rw [series_right (strict g w),nilpotent cut,Group.sub0] at e
  rw [show (series (shiftOp g w)).f x = (iterate (shiftOp g w) r).f x from e.symm]
  exact finite_iterate g w r hx

def sumPivot {g : Graph r} {w : State r} (cut : Cut g w) : Pivot (Direct (State r)) where
  a := sumA g w
  u := restrictFin (series (shiftOp g w)) (finite_inverse cut)
  left x := Layer.Rep.ext ((productPivot g w).left x.val)
  right x := Layer.Rep.ext ((productPivot g w).right x.val)


variable [Flag X]

/-- Ordinary H¹. The zero-kernel hypothesis in StrongToCoker accounts for H⁰. -/
def image (A : Op X X) : Subgroup X := imageM ⟨A.f,A.linear⟩

def flag (A : Op X X) (s : Int) (z : (image A).Mod) :=
  ∃ x, At s x ∧ (image A).cls x = z

def StrongToCoker (A : Op X X) : Prop :=
  (∀ x, A.f x = 0 → x = 0) ∧ (twoTerm A).couple.Strong (flag A)

theorem inj (P : Pivot X) (x : X) (e : P.a.f x = 0) : x = 0 := by
  rw [← P.left x,e,P.u.linear.1]

theorem acyclic (P : Pivot X) (s : Int) (a : Slots (twoTerm P.a).B)
    (ha : (twoTerm P.a).couple.A s a) : a = 0 := by
  obtain ⟨x,hx,cycle,rfl⟩ := ha
  have e : x.a = 0 := inj P _ (congrArg Pair.b cycle)
  apply (put_zero _ _ _).mpr
  exact ⟨⟨P.u.f x.b,0⟩,⟨P.u.filtered hx.2,at_zero _⟩,
    (pairEq _ _).mpr ⟨e.symm,P.right x.b⟩⟩

theorem pivot_strong (P : Pivot X) : StrongToCoker P.a := by
  let C := (twoTerm P.a).couple
  have trivialH (z : (image P.a).Mod) : z = 0 := by
    refine Quotient.inductionOn z ?_
    exact fun x => ((image P.a).cls_zero x).mpr ⟨P.u.f x,P.right x⟩
  have trivialF (s : Int) (z : (image P.a).Mod) : flag P.a s z :=
    ⟨0,at_zero _,(trivialH z).symm⟩
  have trivialE (s : Int) (z : Slots (twoTerm P.a).G) (hz : C.E s z) : z = 0 := by
    obtain ⟨x,hx,rfl⟩ := (C.kerK hz).mp (acyclic P _ _ (C.mapK hz))
    rw [acyclic P _ _ hx,(C.lj _).1]
  refine ⟨inj P,⟨fun s => ⟨trivialF s _,fun _ _ => trivialF s _⟩,
    fun _ _ => trivialF _ _,fun _ => ⟨0,trivialF _ _⟩,fun z _ => trivialH z,
    fun _ _ => ⟨0,fun _ => trivialF _ _⟩,?_⟩⟩
  intro s
  refine ⟨⟨fun _ z => z = 0, ?_, ?_, ?_, ?_⟩⟩
  · intro x y a b u v
    exact (Group.diff _ _).mpr (u.trans v.symm)
  · exact fun _ => ⟨fun _ => ⟨0,rfl⟩,fun _ => trivialF _ _⟩
  · intro z
    constructor
    · exact fun hz => ⟨0,trivialE s z hz.1⟩
    · rintro ⟨_,rfl⟩
      exact C.kerPermanent (C.groupE s).1 (C.lk s).1
  · rintro x _ rfl
    exact ⟨fun _ => ⟨0,(C.groupA s).1,⟨s,Int.le_refl _,(C.li _ _).1⟩,(C.lj _).1⟩,
      fun _ => trivialF _ _⟩

theorem product_strong (g : Graph r) (w : State r) : StrongToCoker (productA g w) :=
  pivot_strong (productPivot g w)


def atom (n : Nat) (i : Fin r) (a : Int) : Stream r :=
  fun k j => if k=n ∧ j=i then a else 0

def pulse (n : Nat) (i : Fin r) (a : Int) : Direct (State r) :=
  ⟨atom n i a,⟨n+1,by
    intro k hk
    funext j
    exact ite_eq_right (by intro h; omega)⟩,fun _ _ => trivial⟩

theorem atom_step (g : Graph r) (w : State r) (n : Nat) (i : Fin r) (a : Int) :
    (shiftOp g w).f (atom n i a) = atom (level g i n) (g.next i) (w i*a) := by
  funext k j
  change total (contribution g w (atom n i a) k j) _ = _
  rw [total_one _ _ i (List.mem_finRange _) (List.nodup_finRange _) (by
    intro t ht; simp [contribution,atom,ht])]
  by_cases e : k = level g i n
  · subst k
    simp [contribution,atom,recover,eq_comm]
  · have h : level g i (origin g i k) = k → origin g i k ≠ n := by
      intro q o
      rw [o] at q
      exact e q.symm
    unfold contribution
    split
    next t => simp [atom,e,h t.1]
    next => simp [atom,e]

theorem leading {g : Graph r} {w : State r} {n : Nat} {i : Fin r} {a : Int}
    {x : Stream r} (h : (productA g w).f x = atom n i a) : x n i = a := by
  have hx : At n x := by
    rw [← (productPivot g w).left x]
    apply (productPivot g w).u.filtered
    change At n ((productA g w).f x)
    rw [h]
    intro k hk
    funext j
    exact ite_eq_right (by intro h; omega)
  have hz : (shiftOp g w).f x n = 0 := strict g w hx n (by omega)
  have e : x n - (shiftOp g w).f x n = atom n i a n := congrFun h n
  rw [hz,Group.sub0] at e
  rw [e]
  simp [atom]

theorem live_preimage {g : Graph r} {w : State r} {n : Nat} {i : Fin r} {a : Int}
    {x : Stream r} (h : (productA g w).f x = atom n i a) (nz : a ≠ 0)
    (live : ∀ j, w (power g.next j i) ≠ 0) (k : Nat)
    (finiteTail : ∀ u, n+k ≤ u → x u = 0) : False := by
  induction k generalizing n i a x with
  | zero =>
    exact nz ((leading h).symm.trans (congrFun (finiteTail n (by omega)) i))
  | succ k ih =>
    have step : (productA g w).f (x-atom n i a) =
        atom (level g i n) (g.next i) (w i*a) := by
      rw [(productA g w).linear.2,h,← atom_step]
      exact Group.swap _ _
    apply ih step (Int.mul_ne_zero (live 0) nz)
    · intro j
      have m := live (j+1)
      rw [power_add] at m
      exact m
    · intro u hu
      have := raises g i n
      apply (Group.diff _ _).mpr
      rw [finiteTail u (by omega)]
      funext t
      exact (ite_eq_right (by intro h; omega)).symm

theorem in_every_tail (g : Graph r) (w : State r) (x : Direct (State r)) (s : Int) :
    flag (sumA g w) s ((image (sumA g w)).cls x) := by
  have all (k : Nat) : flag (sumA g w) k ((image (sumA g w)).cls x) := by
    induction k with
    | zero => exact ⟨x,by intro n hn; omega,rfl⟩
    | succ k ih =>
      obtain ⟨y,hy,e⟩ := ih
      refine ⟨(sumR g w).f y,?_,?_⟩
      · rw [Int.natCast_succ]
        exact strict g w (x:=y.val) hy
      · rw [← e]
        symm
        exact ((image _).cls_eq _ _).mpr ⟨y,rfl⟩
  obtain ⟨y,hy,e⟩ := all s.toNat
  exact ⟨y,Flag.mono (by omega : s ≤ s.toNat) hy,e⟩

theorem sum_strong_iff (g : Graph r) (w : State r) :
    StrongToCoker (sumA g w) ↔ Cut g w := by
  constructor
  · intro strong i k pos cycle live
    let x := pulse 0 i 1
    have e := strong.2.separated _ (in_every_tail g w x)
    obtain ⟨y,hy⟩ := ((image (sumA g w)).cls_zero x).mp e
    obtain ⟨m,hm⟩ := y.ok.1
    exact live_preimage (g:=g) (w:=w) (i:=i) (n:=0) (a:=1) (x:=y.val)
      (congrArg Layer.Rep.val hy) (by decide) (forever pos cycle live) m
      (fun u hu => hm u (by omega))
  · exact fun h => pivot_strong (sumPivot h)


/-- The extra diagonal coefficient is twice the identity, with no delay. -/
def twice (X : Type) [Group X] [Flag X] := (Op.identity X).add (Op.identity X)
def twoState (r : Nat) : Coeff (State r) (State r) where
  f x i := 2 * x i
  linear := ⟨funext (fun _ => rfl),by
    intro x y
    funext i
    exact Int.mul_sub _ _ _⟩

def projection (r : Nat) : KernelProjection (twoState r) where
  p := ⟨fun _ => 0,⟨rfl,fun _ _ => rfl⟩⟩
  maps _ := rfl
  fixes x h := by
    funext i
    have e : 2 * x i = 0 := congrFun h i
    change 0 = x i
    omega

def block (a : Op X X) : Op (Pair X X) (Pair X X) :=
  ((a.comp (Op.fst _ _)).add (a.comp (Op.snd _ _))).pair
    ((a.comp (Op.fst _ _)).add ((a.add (twice _)).comp (Op.snd _ _)))

def residual (P : Pivot X) := Blocks.schur P P.a P.a (P.a.add (twice _))

theorem residual_eq (P : Pivot X) (x : X) : (residual P).f x = (twice X).f x := by
  change plus (P.a.f x) ((twice X).f x) - P.a.f (P.u.f (P.a.f x)) = _
  rw [P.left]
  apply Eq.trans _ (cancel_first (P.a.f x) ((twice X).f x) 0 |>.trans (Group.sub0 _))
  rw [plus_zero]

theorem delayed (P : Pivot (Stream r)) : Delayed (residual P) (twoState r) 0 := by
  constructor
  · intro _ _ hn; omega
  · intro x n
    rw [residual_eq]
    funext i
    change x n i - (0 - x n i) = 2*x n i
    omega

def vector (i : Fin r) : State r := fun j => if j=i then 1 else 0

theorem order_two (i : Fin r) :
    (imageM (twoState r)).cls (vector i) ≠ 0 ∧
    (imageM (twoState r)).cls ((twoState r).f (vector i)) = 0 := by
  rw [ne_eq,(imageM _).cls_zero,(imageM _).cls_zero]
  refine ⟨?_,⟨_,rfl⟩⟩
  rintro ⟨x,h⟩
  have e : 2*x i = vector i i := congrFun h i
  rw [vector,ite_eq_left rfl] at e
  omega

/-- The target is a product of the actual integral cokernels. The free
kernel factors and the unrestricted head (length zero) are trivial. -/
def ProductTorsion (g : Graph r) (w : State r) :=
  (twoTerm (block (productA g w))).couple.Strong
    ((colimit (delayed (productPivot g w)) (projection r)).F
      (twoTerm (residual (productPivot g w))).couple) ∧
  ∀ i : Fin r, (imageM (twoState r)).cls (vector i) ≠ 0 ∧
    (imageM (twoState r)).cls ((twoState r).f (vector i)) = 0

theorem product_block (g : Graph r) (w : State r) : ProductTorsion g w := by
  let P := productPivot g w
  exact ⟨strong_source (Blocks.contract P P.a P.a (P.a.add (twice _)))
    (delayed P) (projection r),order_two⟩


/-- On either assembly subtracting the first output from the second
cancels the whole A block, including all its interaction terms. -/
theorem row_sub (a : Op X X) (x : Pair X X) :
    ((block a).f x).b - ((block a).f x).a = (twice X).f x.b := by
  change plus (a.f x.a) (plus (a.f x.b) ((twice X).f x.b)) -
    plus (a.f x.a) (a.f x.b) = _
  rw [cancel_first]
  apply Eq.trans _ (cancel_first (a.f x.b) ((twice X).f x.b) 0 |>.trans (Group.sub0 _))
  rw [plus_zero]

theorem column_add (a : Op X X) (x : Pair X X) :
    ((block a).f x).a = a.f (plus x.a x.b) :=
  (map_plus a.linear x.a x.b).symm

theorem block_inj (a : Op (Direct (State r)) (Direct (State r)))
    (ha : ∀ x, a.f x = 0 → x = 0) (x : Pair (Direct (State r)) (Direct (State r)))
    (h : (block a).f x = 0) : x = 0 := by
  have e := row_sub a x
  rw [h] at e
  have b : x.b = 0 := by
    apply Layer.Rep.ext
    funext n i
    have d : 0-0 = x.b.val n i - (0 - x.b.val n i) :=
      congrArg (fun z => z.val n i) e
    change x.b.val n i = 0
    omega
  have f := column_add a x
  rw [h,b,plus_zero] at f
  exact (pairEq _ _).mpr ⟨ha _ f.symm,b⟩

/-- A compatible family of torsion prefixes in the actual cokernel of D
would need an element with odd row difference in every position. -/
theorem block_incomplete (a : Op (Direct (State r)) (Direct (State r)))
    (i : Fin r) : ¬ Couple.Complete (flag (block a)) := by
  let Q := image (block a)
  let t (n : Nat) : Pair (Direct (State r)) (Direct (State r)) :=
    ⟨0,segment (vector i) n⟩
  let c (n : Nat) := Q.cls (t n)
  have hc (n : Nat) : flag (block a) n (c n - c (n+1)) := by
    refine ⟨t n - t (n+1),⟨?_,?_⟩,rfl⟩
    · exact at_sub (at_zero _) (at_zero _)
    · intro k hk
      apply (Group.diff _ _).mpr
      exact (ite_eq_left (show k < n by omega)).trans
        (ite_eq_left (show k < n+1 by omega)).symm
  intro complete
  obtain ⟨z,hz⟩ := complete c hc
  refine Quotient.inductionOn z (motive:=fun q : Q.Mod => (∀ n : Nat, flag (block a) n (c n-q)) → False)
    ?_ hz
  intro y hy
  obtain ⟨u,hu⟩ := y.a.ok.1
  obtain ⟨v,hv⟩ := y.b.ok.1
  let n := max u v
  obtain ⟨b,hb,e⟩ := hy (n+1)
  obtain ⟨x,hx⟩ := (Q.cls_eq (t (n+1) - y) b).mp e.symm
  have f := row_sub a x
  change (block a).f x = t (n+1) - y - b at hx
  rw [hx] at f
  have odd : ((segment (vector i) (n+1)).val n i - y.b.val n i - b.b.val n i) -
      (0 - y.a.val n i - b.a.val n i) = x.b.val n i - (0 - x.b.val n i) :=
    congrArg (fun z => z.val n i) f
  have one : (segment (vector i) (n+1)).val n i = 1 := by
    simp [segment,vector]
  have zeroA : y.a.val n i = 0 := congrFun (hu n (Nat.le_max_left _ _)) i
  have zeroB : y.b.val n i = 0 := congrFun (hv n (Nat.le_max_right _ _)) i
  have za : b.a.val n i = 0 := congrFun (hb.1 n (by omega)) i
  have zb : b.b.val n i = 0 := congrFun (hb.2 n (by omega)) i
  omega

theorem sum_injective (g : Graph r) (w : State r) (x : Direct (State r))
    (h : (sumA g w).f x = 0) : x = 0 :=
  Layer.Rep.ext (inj (productPivot g w) x.val (congrArg Layer.Rep.val h))

theorem sum_block (g : Graph r) (w : State r) (i : Fin r) :
    (∀ x, (block (sumA g w)).f x = 0 → x = 0) ∧
    ¬ StrongToCoker (block (sumA g w)) :=
  ⟨block_inj _ (sum_injective g w), fun h => block_incomplete (sumA g w) i h.2.complete⟩


end RE2.Compression.WeightedShift
