/-!
Ordered rational reduction for finite decreasing flags. Lists of columns
and pivots store the most recent item first, so reduction visits the tail
before the head. All spans, projections and leading entries are on actual
rational vectors. No rank formula is a premise of the reduction trace.
-/
namespace RE2.FlagReduction
set_option warningAsError true

abbrev Vec (n : Nat) := Fin n → Rat
variable {n : Nat}
def zero : Vec n := fun _ => 0
def add (x y : Vec n) : Vec n := fun i => x i + y i
def mul (a : Rat) (x : Vec n) : Vec n := fun i => a * x i

/-- Finite rational linear combinations of the given columns. -/
inductive Span (xs : List (Vec n)) : Vec n → Prop where
  | origin : Span xs zero
  | col {x} : x ∈ xs → Span xs x
  | sum {x y} : Span xs x → Span xs y → Span xs (add x y)
  | scale (a : Rat) {x} : Span xs x → Span xs (mul a x)

variable {xs ys : List (Vec n)} {x y : Vec n}

theorem Span.subset (h : ∀ z ∈ xs, Span ys z) (hx : Span xs x) : Span ys x := by
  induction hx with
  | origin => exact .origin
  | col hz => exact h _ hz
  | sum _ _ a b => exact .sum a b
  | scale c _ a => exact .scale c a

theorem Span.weaken (hx : Span xs x) (y : Vec n) : Span (y :: xs) x :=
  Span.subset (fun _ hz => .col (.tail _ hz)) hx

theorem Span.nil (h : Span [] x) : x = zero := by
  induction h with
  | origin => rfl
  | col hz => cases hz
  | sum _ _ a b => rw [a,b]; funext i; simp [add, zero, Rat.add_zero]
  | scale c _ a => rw [a]; funext i; simp [mul, zero, Rat.mul_zero]

theorem Span.decompose (h : Span (x :: xs) y) :
    ∃ a t, Span xs t ∧ y = add (mul a x) t := by
  induction h with
  | origin => exact ⟨0, zero, .origin, by funext i; simp [zero, add, mul, Rat.add_zero]⟩
  | @col z hz =>
    rcases List.mem_cons.mp hz with rfl | hz
    · exact ⟨1, zero, .origin, by funext i; simp [zero, add, mul, Rat.one_mul, Rat.add_zero]⟩
    · exact ⟨0, z, .col hz, by funext i; simp [add, mul, Rat.zero_mul, Rat.zero_add]⟩
  | sum _ _ a b =>
    obtain ⟨c,u,hu,rfl⟩ := a
    obtain ⟨d,v,hv,rfl⟩ := b
    exact ⟨c+d, _, .sum hu hv, by funext i; unfold add mul; grind⟩
  | scale c _ a =>
    obtain ⟨d,t,ht,rfl⟩ := a
    exact ⟨c*d, _, .scale c ht, by funext i; unfold add mul; grind⟩

/-- Independence in successive span form, also for the empty family. -/
def Independent : List (Vec n) → Prop
  | [] => True
  | v :: vs => (¬ Span vs v) ∧ Independent vs

def Basis (U : Vec n → Prop) (vs : List (Vec n)) := Independent vs ∧ Span vs = U

structure Column (n : Nat) where
  grade : Int
  v : Vec n

structure Pivot (n : Nat) where
  grade : Int
  row : Fin n
  v : Vec n

def eliminate (p : Pivot n) (x : Vec n) : Vec n :=
  add x (mul (-(x p.row)) p.v)

def reduce : List (Pivot n) → Vec n → Vec n
  | [], x => x
  | p :: ps, x => eliminate p (reduce ps x)

def normalize (v : Vec n) (r : Fin n) : Vec n := mul (v r)⁻¹ v

/-- The order on the rows refines their target grades. Ties can be broken
arbitrarily. Only vanishing on strictly lower grades will be needed. -/
def Lead (w : Fin n → Int) (v : Vec n) (r : Fin n) :=
  v r ≠ 0 ∧ ∀ s, w s < w r → v s = 0

def insert (x : Column n) (ps : List (Pivot n)) (r : Fin n) : Pivot n :=
  ⟨x.grade, r, normalize (reduce ps x.v) r⟩

/-- A checked step computes the residual from the original column.
Dependent columns must reduce to zero. A pivot must be a nonzero entry
of minimum target grade. In both cases the source order is checked. -/
inductive Ordered (w : Fin n → Int) : List (Column n) → List (Pivot n) → Prop where
  | empty : Ordered w [] []
  | skip {cs ps} (x : Column n) (prev : Ordered w cs ps)
      (ord : ∀ y ∈ cs, x.grade ≤ y.grade) (dep : reduce ps x.v = zero) :
      Ordered w (x :: cs) ps
  | pivot {cs ps} (x : Column n) (r : Fin n) (prev : Ordered w cs ps)
      (ord : ∀ y ∈ cs, x.grade ≤ y.grade) (first : Lead w (reduce ps x.v) r) :
      Ordered w (x :: cs) (insert x ps r :: ps)

variable {w : Fin n → Int} {cs : List (Column n)} {ps : List (Pivot n)}

/-- Subtracting the earlier pivots is reversible inside any rational
span that contains them. -/
theorem reduce_span (inside : ∀ p ∈ ps, Span xs p.v) (v : Vec n) :
    Span xs (reduce ps v) ↔ Span xs v := by
  induction ps with
  | nil => exact Iff.rfl
  | cons p ps ih =>
    rw [reduce, ← ih (fun q hq => inside q (.tail _ hq))]
    have hp := inside p (.head _)
    let z := reduce ps v
    constructor
    · intro h
      have e : add (eliminate p z) (mul (z p.row) p.v) = z := by
        funext i
        unfold eliminate add mul
        grind
      change Span xs z
      rw [← e]
      exact Span.sum h (Span.scale (z p.row) hp)
    · intro h
      exact .sum h (.scale _ hp)

theorem normalize_span (r : Fin n) (h : x r ≠ 0) :
    Span xs (normalize x r) ↔ Span xs x := by
  constructor
  · intro hn
    have e : mul (x r) (normalize x r) = x := by
      funext i
      unfold normalize mul
      rw [← Rat.mul_assoc, Rat.mul_inv_cancel _ h, Rat.one_mul]
    exact e ▸ (Span.scale (x r) hn)
  · exact fun hx => .scale _ hx

/-- Triangularity is a consequence of reduction, not part of the trace. -/
def Triangular (f : Pivot n → Vec n) : List (Pivot n) → Prop
  | [] => True
  | p :: qs => f p p.row = 1 ∧ (∀ q ∈ qs, f p q.row = 0) ∧ Triangular f qs

theorem cleared (tri : Triangular Pivot.v ps) (v : Vec n) :
    ∀ q ∈ ps, reduce ps v q.row = 0 := by
  induction ps with
  | nil => simp
  | cons p ps ih =>
    rcases tri with ⟨unit, older, tr⟩
    intro q hq
    rw [reduce]
    unfold eliminate add mul
    rcases List.mem_cons.mp hq with rfl | hq
    · rw [unit, Rat.mul_one, Rat.add_neg_cancel]
    · rw [older _ hq, Rat.mul_zero, Rat.add_zero, ih tr _ hq]

theorem Ordered.triangular (trace : Ordered w cs ps) : Triangular Pivot.v ps := by
  induction trace with
  | empty => trivial
  | skip _ _ _ _ ih => exact ih
  | pivot x r _ _ first ih =>
    refine ⟨Rat.inv_mul_cancel _ first.1, ?_, ih⟩
    intro q hq
    simp only [insert, normalize, mul, cleared ih x.v q hq, Rat.mul_zero]

theorem Ordered.leading (trace : Ordered w cs ps) :
    ∀ p ∈ ps, ∀ s, w s < w p.row → p.v s = 0 := by
  induction trace with
  | empty => simp
  | skip _ _ _ _ ih => exact ih
  | pivot x r _ _ first ih =>
    intro p hp s hs
    rcases List.mem_cons.mp hp with rfl | hp
    · exact (show (reduce _ x.v r)⁻¹ * reduce _ x.v s = 0 by rw [first.2 s hs, Rat.mul_zero])
    · exact ih p hp s hs

theorem Ordered.sources (trace : Ordered w cs ps) :
    ∀ p ∈ ps, ∃ c ∈ cs, p.grade = c.grade := by
  induction trace with
  | empty => simp
  | skip x _ _ _ ih =>
    intro p hp
    obtain ⟨c,hc,e⟩ := ih p hp
    exact ⟨c,.tail _ hc,e⟩
  | pivot x r _ _ _ ih =>
    intro p hp
    rcases List.mem_cons.mp hp with rfl | hp
    · exact ⟨x,.head _,rfl⟩
    · obtain ⟨c,hc,e⟩ := ih p hp
      exact ⟨c,.tail _ hc,e⟩

private theorem span_eq (a : ∀ z ∈ xs, Span ys z) (b : ∀ z ∈ ys, Span xs z) :
    Span xs = Span ys :=
  funext fun _ => propext ⟨Span.subset a, Span.subset b⟩

private theorem span_extend (base : Span xs = Span ys) :
    Span (x :: xs) = Span (x :: ys) := by
  apply span_eq
  · intro v hv
    rcases List.mem_cons.mp hv with rfl | hv
    · exact .col (.head _)
    · exact Span.weaken (base ▸ (Span.col hv)) _
  · intro v hv
    rcases List.mem_cons.mp hv with rfl | hv
    · exact .col (.head _)
    · exact Span.weaken (base.symm ▸ (Span.col hv)) _

private theorem span_drop (dep : reduce ps x = zero) :
    Span (x :: ps.map Pivot.v) = Span (ps.map Pivot.v) := by
  apply span_eq
  · intro v hv
    rcases List.mem_cons.mp hv with rfl | hv
    · apply (reduce_span (fun _ hp => .col (List.mem_map_of_mem hp)) _).mp
      rw [dep]
      exact .origin
    · exact .col hv
  · exact fun _ h => .col (.tail _ h)

private theorem span_pivot (c : Column n) (r : Fin n) (first : Lead w (reduce ps c.v) r) :
    Span (c.v :: ps.map Pivot.v) = Span ((insert c ps r :: ps).map Pivot.v) := by
  have exchange (v : Vec n) :
      Span (v :: ps.map Pivot.v) (insert c ps r).v ↔ Span (v :: ps.map Pivot.v) c.v :=
    (normalize_span r first.1).trans
      (reduce_span (fun _ hp => .col (.tail _ (List.mem_map_of_mem hp))) _)
  rw [List.map_cons]
  apply span_eq
  · intro z hz
    rcases List.mem_cons.mp hz with rfl | hz
    · exact (exchange _).mp (.col (.head _))
    · exact .col (.tail _ hz)
  · intro z hz
    rcases List.mem_cons.mp hz with rfl | hz
    · exact (exchange _).mpr (.col (.head _))
    · exact .col (.tail _ hz)

def columnsAt (i : Int) (cs : List (Column n)) :=
  (cs.filter fun c => decide (i ≤ c.grade)).map Column.v

def pivotsAt (i : Int) (ps : List (Pivot n)) :=
  ps.filter fun p => decide (i ≤ p.grade)

/-- All columns of source grade at least i span the corresponding
retained pivots, even at a tied grade or a dependent step. -/
theorem prefixSpan (trace : Ordered w cs ps) (i : Int) :
    Span (columnsAt i cs) = Span ((pivotsAt i ps).map Pivot.v) := by
  have all {cs : List (Column n)} {ps : List (Pivot n)} {c : Column n}
      (prev : Ordered w cs ps) (ord : ∀ y ∈ cs, c.grade ≤ y.grade) (hi : i ≤ c.grade) :
      pivotsAt i ps = ps := by
    apply List.filter_eq_self.mpr
    intro p hp
    obtain ⟨z,hz,eq⟩ := prev.sources _ hp
    exact decide_eq_true (by rw [eq]; exact Int.le_trans hi (ord z hz))
  induction trace with
  | empty => rfl
  | skip c prev ord dep ih =>
    by_cases h : i ≤ c.grade
    · have hp := all prev ord h
      rw [hp] at ih ⊢
      simp only [columnsAt, List.filter_cons, decide_eq_true_eq, h, ite_true, List.map_cons]
      exact (span_extend ih).trans (span_drop dep)
    · simpa only [columnsAt, List.filter_cons, decide_eq_true_eq, h, ite_false] using ih
  | @pivot cs ps c r prev ord first ih =>
    by_cases h : i ≤ c.grade
    · have hp := all prev ord h
      rw [hp] at ih
      have hp' : pivotsAt i (insert c ps r :: ps) = insert c ps r :: ps := by
        unfold pivotsAt at hp ⊢
        rw [List.filter_cons, hp]
        exact ite_eq_left (decide_eq_true h)
      rw [hp']
      simp only [columnsAt, List.filter_cons, decide_eq_true_eq, h, ite_true, List.map_cons]
      exact (span_extend ih).trans (span_pivot c r first)
    · simpa only [columnsAt, pivotsAt, List.filter_cons, decide_eq_true_eq, insert,
        h, ite_false] using ih

variable {f : Pivot n → Vec n}

theorem Triangular.filter (h : Triangular f ps) (keep : Pivot n → Bool) :
    Triangular f (ps.filter keep) := by
  induction ps with
  | nil => trivial
  | cons p ps ih =>
    rcases h with ⟨unit, older, tr⟩
    rw [List.filter_cons]
    split
    · exact ⟨unit, fun q hq => older q (List.mem_filter.mp hq).1, ih tr⟩
    · exact ih tr

/-- Restriction to pivot coordinates detects zero on the whole span.
In processing order this is forward substitution in a unit triangular matrix. -/
theorem Triangular.detect (h : Triangular f ps) (hx : Span (ps.map f) x)
    (vanish : ∀ p ∈ ps, x p.row = 0) : x = zero := by
  induction ps generalizing x with
  | nil => exact Span.nil hx
  | cons p ps ih =>
    rcases h with ⟨unit,older,tr⟩
    rw [List.map_cons] at hx
    obtain ⟨a,t,ht,rfl⟩ := Span.decompose hx
    have e : t = zero := by
      apply ih tr ht
      intro q hq
      have v := vanish q (.tail _ hq)
      rwa [add, mul, older _ hq, Rat.mul_zero, Rat.zero_add] at v
    have v := vanish p (.head _)
    rw [e, add, mul, unit, Rat.mul_one, zero, Rat.add_zero] at v
    funext j
    rw [e, add, mul, v, Rat.zero_mul, Rat.zero_add]

theorem Triangular.independent (h : Triangular f ps) : Independent (ps.map f) := by
  induction ps with
  | nil => trivial
  | cons p ps ih =>
    rcases h with ⟨unit,older,tr⟩
    refine ⟨?_,ih tr⟩
    intro dep
    have e := Triangular.detect tr dep older
    have v := congrFun e p.row
    rw [unit,zero] at v
    exact (by decide : (1 : Rat) ≠ 0) v

theorem prefixBasis (trace : Ordered w cs ps) (i : Int) :
    Basis (Span (columnsAt i cs)) ((pivotsAt i ps).map Pivot.v) :=
  ⟨(trace.triangular.filter _).independent,(prefixSpan trace i).symm⟩

/-- Low-row projection, padded with zero on the other coordinates. -/
def project (w : Fin n → Int) (j : Int) (v : Vec n) : Vec n :=
  fun r => if w r < j then v r else 0

def projected (w : Fin n → Int) (j : Int) (p : Pivot n) :=
  project w j p.v

def low (w : Fin n → Int) (j : Int) (ps : List (Pivot n)) :=
  ps.filter fun p => decide (w p.row < j)

def high (w : Fin n → Int) (j : Int) (ps : List (Pivot n)) :=
  ps.filter fun p => decide (j ≤ w p.row)

private theorem project_zero (w : Fin n → Int) (j : Int) : project w j zero = zero := by
  funext r
  simp [zero,project]

private theorem project_add (w : Fin n → Int) (j : Int) (x y : Vec n) :
    project w j (add x y) = add (project w j x) (project w j y) := by
  funext r
  simp only [project,add]
  split <;> simp [Rat.zero_add]

private theorem project_mul (w : Fin n → Int) (j : Int) (a : Rat) (x : Vec n) :
    project w j (mul a x) = mul a (project w j x) := by
  funext r
  simp only [project,mul]
  split <;> simp [Rat.mul_zero]

def image (w : Fin n → Int) (j : Int) (U : Vec n → Prop) : Vec n → Prop :=
  fun y => ∃ x, U x ∧ project w j x = y

theorem projectionSpan (w : Fin n → Int) (j : Int) (xs : List (Vec n)) :
    Span (xs.map (project w j)) = image w j (Span xs) := by
  funext y
  apply propext
  constructor
  · intro h
    induction h with
    | origin => exact ⟨_, .origin, project_zero w j⟩
    | col hz =>
      obtain ⟨x,hx,rfl⟩ := List.mem_map.mp hz
      exact ⟨x,.col hx,rfl⟩
    | sum _ _ a b =>
      obtain ⟨x,hx,rfl⟩ := a
      obtain ⟨z,hz,rfl⟩ := b
      exact ⟨_,.sum hx hz,project_add _ _ _ _⟩
    | scale c _ a =>
      obtain ⟨x,hx,rfl⟩ := a
      exact ⟨_,.scale c hx,project_mul _ _ _ _⟩
  · rintro ⟨x,hx,rfl⟩
    induction hx with
    | origin => rw [project_zero]; exact .origin
    | col hz => exact .col (List.mem_map_of_mem hz)
    | sum _ _ a b => rw [project_add]; exact .sum a b
    | scale c _ a => rw [project_mul]; exact .scale c a

def Leading (w : Fin n → Int) (ps : List (Pivot n)) :=
  ∀ p ∈ ps, ∀ s, w s < w p.row → p.v s = 0

theorem Ordered.leadingAt (trace : Ordered w cs ps) (i : Int) :
    Leading w (pivotsAt i ps) := fun p hp => trace.leading p (List.mem_filter.mp hp).1

private theorem high_zero {j : Int} {p : Pivot n}
    (first : ∀ s, w s < w p.row → p.v s = 0) (h : j ≤ w p.row) :
    projected w j p = zero := by
  funext r
  unfold projected project zero
  split
  · exact first r (by omega)
  · rfl

theorem projectedTriangular (h : Triangular Pivot.v ps) (w : Fin n → Int) (j : Int) :
    Triangular (projected w j) (low w j ps) := by
  induction ps with
  | nil => trivial
  | cons p ps ih =>
    rcases h with ⟨unit, older, tr⟩
    unfold low
    rw [List.filter_cons]
    split
    · rename_i take
      refine ⟨?_,?_,ih tr⟩
      · simp only [projected, project, of_decide_eq_true take, ite_true, unit]
      · intro q hq
        have hmem := List.mem_filter.mp hq
        simp only [projected, project, older q hmem.1, ite_self]
    · exact ih tr

theorem projectedSpan (first : Leading w ps) (j : Int) :
    Span ((low w j ps).map (projected w j)) =
      Span ((ps.map Pivot.v).map (project w j)) := by
  rw [List.map_map]
  apply span_eq
  · intro v hv
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp hv
    exact .col (List.mem_map_of_mem (List.mem_filter.mp hp).1)
  · intro v hv
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp hv
    change Span _ (projected w j p)
    by_cases keep : w p.row < j
    · exact .col (List.mem_map_of_mem (List.mem_filter.mpr ⟨hp,decide_eq_true keep⟩))
    · rw [high_zero (first p hp) (by omega)]
      exact .origin

/-- Only the surviving leading rows contribute to projected rank.
This is the reviewer matrix obtained by restricting the original columns. -/
theorem projectedBasis (trace : Ordered w cs ps) (i j : Int) :
    Basis (Span ((columnsAt i cs).map (project w j)))
      ((low w j (pivotsAt i ps)).map (projected w j)) := by
  refine ⟨(projectedTriangular (trace.triangular.filter _) w j).independent, ?_⟩
  rw [projectedSpan (trace.leadingAt i), projectionSpan, projectionSpan, prefixSpan trace i]

private theorem partition_span (w : Fin n → Int) (j : Int)
    (hx : Span (ps.map Pivot.v) x) :
    ∃ a b, Span ((low w j ps).map Pivot.v) a ∧ Span ((high w j ps).map Pivot.v) b ∧
      x = add a b := by
  induction hx with
  | origin => exact ⟨_,_,.origin,.origin, by funext r; simp [add, zero, Rat.zero_add]⟩
  | col hz =>
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp hz
    by_cases keep : w p.row < j
    · refine ⟨p.v,zero,.col (List.mem_map_of_mem (List.mem_filter.mpr
        ⟨hp,decide_eq_true keep⟩)),.origin,?_⟩
      funext r
      rw [add,zero,Rat.add_zero]
    · refine ⟨zero,p.v,.origin,.col (List.mem_map_of_mem (List.mem_filter.mpr
        ⟨hp,decide_eq_true (by omega : j ≤ w p.row)⟩)),?_⟩
      funext r
      rw [add,zero,Rat.zero_add]
  | sum _ _ h k =>
    obtain ⟨a,b,ha,hb,rfl⟩ := h
    obtain ⟨c,d,hc,hd,rfl⟩ := k
    exact ⟨_,_,.sum ha hc,.sum hb hd,by funext r; unfold add; grind⟩
  | scale c _ h =>
    obtain ⟨a,b,ha,hb,rfl⟩ := h
    exact ⟨_,_,.scale c ha,.scale c hb,by funext r; unfold add mul; grind⟩

private theorem high_span_zero (first : Leading w ps) (j : Int)
    (hx : Span ((high w j ps).map Pivot.v) x) : project w j x = zero := by
  induction hx with
  | origin => exact project_zero _ _
  | col hz =>
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp hz
    obtain ⟨inps,le⟩ := List.mem_filter.mp hp
    exact high_zero (first p inps) (of_decide_eq_true le)
  | sum _ _ a b =>
    rw [project_add,a,b]
    funext r
    simp [add,zero,Rat.zero_add]
  | scale c _ a =>
    rw [project_mul,a]
    funext r
    simp [mul,zero,Rat.mul_zero]

/-- Intersection with the high rows is the actual kernel of low projection.
The high pivots span that intersection, including for non-coordinate columns. -/
theorem kernelSpan (tri : Triangular Pivot.v ps) (first : Leading w ps) (j : Int) :
    Span ((high w j ps).map Pivot.v) = fun v => Span (ps.map Pivot.v) v ∧ project w j v = zero := by
  funext v
  apply propext
  constructor
  · intro h
    refine ⟨Span.subset ?_ h, high_span_zero first j h⟩
    intro x hx
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp hx
    exact .col (List.mem_map_of_mem (List.mem_filter.mp hp).1)
  · rintro ⟨hv,vanish⟩
    obtain ⟨a,b,ha,hb,rfl⟩ := partition_span w j hv
    rw [project_add, high_span_zero first j hb] at vanish
    have e : a = zero := by
      apply Triangular.detect (tri.filter _) ha
      intro p hp
      have lowRow : w p.row < j := of_decide_eq_true (List.mem_filter.mp hp).2
      have row := congrFun vanish p.row
      rwa [add,project,ite_eq_left lowRow,zero,Rat.add_zero] at row
    have eq : add a b = b := by
      funext r
      rw [e,add,zero,Rat.zero_add]
    rw [eq]
    exact hb

def intersection (w : Fin n → Int) (i j : Int) (cs : List (Column n)) : Vec n → Prop :=
  fun v => Span (columnsAt i cs) v ∧ project w j v = zero

/-- The kernel condition means actual membership in the decreasing
target filtration, with ties at grade j included in the intersection. -/
theorem intersectionRows (w : Fin n → Int) (cs : List (Column n)) (i j : Int) (v : Vec n) :
    intersection w i j cs v ↔ Span (columnsAt i cs) v ∧ ∀ r, w r < j → v r = 0 := by
  constructor
  · rintro ⟨hv,eq⟩
    refine ⟨hv,fun r lowRow => ?_⟩
    have row := congrFun eq r
    rwa [project,ite_eq_left lowRow,zero] at row
  · rintro ⟨hv,vanish⟩
    refine ⟨hv,?_⟩
    funext r
    unfold project zero
    split
    · exact vanish _ (by assumption)
    · rfl

theorem intersectionBasis (trace : Ordered w cs ps) (i j : Int) :
    Basis (intersection w i j cs) ((high w j (pivotsAt i ps)).map Pivot.v) := by
  refine ⟨((trace.triangular.filter _).filter _).independent,?_⟩
  unfold intersection
  rw [prefixSpan trace i]
  exact kernelSpan (trace.triangular.filter _) (trace.leadingAt _) _

/-! Finite exchange makes the number of columns a well-defined rank.
This lets an independent reviewer use a different rational basis for
each projection or intersection. -/

private theorem exchange (hx : Span (y :: ys) x) (fresh : ¬ Span ys x) :
    Span (y :: ys) = Span (x :: ys) := by
  apply span_eq
  · intro v hv
    rcases List.mem_cons.mp hv with rfl | hv
    · obtain ⟨c,t,ht,e⟩ := Span.decompose hx
      have nz : c ≠ 0 := by
        intro h
        have eq : x = t := by
          rw [e,h]
          funext i
          rw [add,mul,Rat.zero_mul,Rat.zero_add]
        exact fresh (eq.symm ▸ ht)
      have recover : mul c⁻¹ (add x (mul (-1) t)) = v := by
        rw [e]
        funext i
        have hi := Rat.inv_mul_cancel c nz
        unfold mul add
        grind
      rw [← recover]
      exact .scale _ (.sum (.col (.head _)) (.scale _ (ht.weaken x)))
    · exact .col (.tail _ hv)
  · intro v hv
    rcases List.mem_cons.mp hv with rfl | hv
    · exact hx
    · exact .col (.tail _ hv)

private theorem moveToFront (x : Vec n) (xs ys : List (Vec n)) :
    Span (x :: (xs ++ ys)) = Span (xs ++ (x :: ys)) := by
  apply span_eq <;> intro v hv <;> apply Span.col <;>
    simp only [List.mem_append,List.mem_cons] at hv ⊢ <;> grind

private theorem exchangeOne (fresh : ¬ Span ys x) (hx : Span (xs ++ ys) x) :
    ∃ zs, xs.length = zs.length + 1 ∧ Span (xs ++ ys) = Span (zs ++ (x :: ys)) := by
  induction xs with
  | nil => exact False.elim (fresh hx)
  | cons y xs ih =>
    by_cases earlier : Span (xs ++ ys) x
    · obtain ⟨zs,len,eq⟩ := ih earlier
      exact ⟨y :: zs,by simp [len],span_extend eq⟩
    · exact ⟨xs,rfl,(exchange hx earlier).trans (moveToFront x xs ys)⟩

theorem finiteExchange (ind : Independent xs) (cover : ∀ x ∈ xs, Span ys x) :
    ∃ zs, ys.length = xs.length + zs.length ∧ Span ys = Span (zs ++ xs) := by
  induction xs with
  | nil => exact ⟨ys, by simp, by simp⟩
  | cons x xs ih =>
    obtain ⟨zs,len,eq⟩ := ih ind.2 (fun z hz => cover z (.tail _ hz))
    have hx := cover x (.head _)
    rw [eq] at hx
    obtain ⟨ws,shorter,swap⟩ := exchangeOne ind.1 hx
    exact ⟨ws, by rw [List.length_cons]; omega, eq.trans swap⟩

theorem basisLength {U : Vec n → Prop} (a : Basis U xs) (b : Basis U ys) :
    xs.length = ys.length := by
  have eq := a.2.trans b.2.symm
  obtain ⟨_,h,_⟩ := finiteExchange a.1 (ys := ys) (fun v hv => by rw [← eq]; exact .col hv)
  obtain ⟨_,k,_⟩ := finiteExchange b.1 (ys := xs) (fun v hv => by rw [eq]; exact .col hv)
  omega

/-- Dimension on spaces with a finite rational basis. All spaces used
below have explicit bases, so the default branch is never used. -/
noncomputable def rank (U : Vec n → Prop) : Int := by
  classical
  exact if h : ∃ bs, Basis U bs then ((Classical.choose h).length : Int) else 0

theorem rankBasis {U : Vec n → Prop} (h : Basis U xs) : rank U = xs.length := by
  have witness : ∃ bs, Basis U bs := ⟨xs,h⟩
  unfold rank
  rw [dite_eq_left witness, basisLength (Classical.choose_spec witness) h]

private theorem partition_length (ps : List (Pivot n)) (w : Fin n → Int) (j : Int) :
    (low w j ps).length + (high w j ps).length = ps.length := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    unfold low high at *
    simp only [List.filter_cons,decide_eq_true_eq,List.length_cons]
    split <;> split <;> (try simp only [List.length_cons]) <;> omega

/-- Ranks of the original source submatrix and of its projection to rows
strictly below j. Unlike the low-pivot criterion these use no pivot data. -/
noncomputable def rankDifference (w : Fin n → Int) (cs : List (Column n)) (i j : Int) :=
  rank (Span (columnsAt i cs)) - rank (Span ((columnsAt i cs).map (project w j)))

theorem projectionIdentity (trace : Ordered w cs ps) (i j : Int) :
    rank (intersection w i j cs) = rankDifference w cs i j := by
  unfold rankDifference
  rw [rankBasis (intersectionBasis trace i j), rankBasis (prefixBasis trace i),
      rankBasis (projectedBasis trace i j), List.length_map, List.length_map, List.length_map]
  have h := partition_length (pivotsAt i ps) w j
  omega

/-- Concrete grade pairs, with one entry per surviving pivot. -/
abbrev Atom := Int × Int
def atoms (w : Fin n → Int) (ps : List (Pivot n)) : List Atom :=
  ps.map fun p => (p.grade, w p.row)

def tail (v : List Atom) (i j : Int) : Int :=
  match v with
  | [] => 0
  | (x,y) :: xs => (if i ≤ x ∧ j ≤ y then 1 else 0) + tail xs i j

private theorem high_length (ps : List (Pivot n)) (w : Fin n → Int) (i j : Int) :
    ((high w j (pivotsAt i ps)).length : Int) = tail (atoms w ps) i j := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    unfold high pivotsAt atoms at *
    simp only [List.filter_cons,decide_eq_true_eq,List.map_cons,tail]
    split <;> (try simp only [List.filter_cons,decide_eq_true_eq]) <;>
      split <;> try split
    all_goals (try simp only [List.length_cons]) <;> omega

/-- A rational elimination trace discharges the quadrant certificate at
every source and target cut simultaneously. -/
theorem rankCertificate (trace : Ordered w cs ps) :
    rankDifference w cs = tail (atoms w ps) := by
  funext i j
  rw [← projectionIdentity trace i j,rankBasis (intersectionBasis trace i j),
    List.length_map, high_length]

def mixed (d : Int → Int → Int) (i j : Int) :=
  d i j - d (i+1) j - d i (j+1) + d (i+1) (j+1)

def count (v : List Atom) (i j : Int) : Nat :=
  match v with
  | [] => 0
  | (x,y) :: xs => (if i = x ∧ j = y then 1 else 0) + count xs i j

/-- The nonnegative multiplicity recovered by four independent quadrants
is exactly the number of ordered pivots with the given pair of grades. -/
theorem multiplicity (trace : Ordered w cs ps) (i j : Int) :
    mixed (rankDifference w cs) i j = count (atoms w ps) i j := by
  rw [rankCertificate trace]
  generalize atoms w ps = v
  induction v with
  | nil => simp [mixed,tail,count]
  | cons h t ih =>
    obtain ⟨x,y⟩ := h
    unfold mixed at *
    simp only [tail,count]
    split <;> split <;> split <;> split <;> split <;> omega

/-- Pick a least-grade nonzero entry. At equal grades the first row
in the original enumeration wins, as in the stable target sort. -/
def chooseRow (w : Fin n → Int) (v : Vec n) : List (Fin n) → Option (Fin n)
  | [] => none
  | r :: rs =>
    match chooseRow w v rs with
    | none => if v r = 0 then none else some r
    | some s => if v r ≠ 0 ∧ w r ≤ w s then some r else some s

private theorem chooseRow_ok (w : Fin n → Int) (v : Vec n) (rows : List (Fin n)) :
    match chooseRow w v rows with
    | none => ∀ r ∈ rows, v r = 0
    | some r => v r ≠ 0 ∧ ∀ s ∈ rows, w s < w r → v s = 0 := by
  induction rows with
  | nil => simp [chooseRow]
  | cons r rs ih =>
    rw [chooseRow]
    cases e : chooseRow w v rs with
    | none =>
      rw [e] at ih
      by_cases null : v r = 0
      · simp only [null,ite_true]
        exact List.forall_mem_cons.mpr ⟨null,ih⟩
      · simp only [null,ite_false]
        exact ⟨null,List.forall_mem_cons.mpr
          ⟨fun h => False.elim (Int.lt_irrefl _ h),fun s hs _ => ih s hs⟩⟩
    | some s =>
      rw [e] at ih
      change v s ≠ 0 ∧ ∀ t ∈ rs, w t < w s → v t = 0 at ih
      by_cases earlier : v r ≠ 0 ∧ w r ≤ w s
      · simp only [ite_eq_left earlier]
        exact ⟨earlier.1,List.forall_mem_cons.mpr
          ⟨fun h => False.elim (Int.lt_irrefl _ h),fun t ht _ => ih.2 t ht (by omega)⟩⟩
      · simp only [earlier,ite_false]
        refine ⟨ih.1,List.forall_mem_cons.mpr ⟨?_,ih.2⟩⟩
        intro lt
        by_cases nz : v r = 0
        · exact nz
        · exact False.elim (earlier ⟨nz,Int.le_of_lt lt⟩)

/-- Executable reduction on source-sorted rational columns. The most
recent column is at the head, hence the recursion computes the tail first. -/
def pivots (w : Fin n → Int) : List (Column n) → List (Pivot n)
  | [] => []
  | c :: rest =>
    let old := pivots w rest
    match chooseRow w (reduce old c.v) (List.finRange n) with
    | none => old
    | some r => insert c old r :: old

def Sorted (cs : List (Column n)) := cs.Pairwise (fun a b => a.grade ≤ b.grade)

theorem computedTrace (w : Fin n → Int) (ordered : Sorted cs) :
    Ordered w cs (pivots w cs) := by
  induction cs with
  | nil => exact .empty
  | cons c rest ih =>
    obtain ⟨ord,sorted⟩ := List.pairwise_cons.mp ordered
    have correct := chooseRow_ok w (reduce (pivots w rest) c.v) (List.finRange n)
    rw [pivots]
    dsimp only
    cases e : chooseRow w (reduce (pivots w rest) c.v) (List.finRange n) with
    | none =>
      rw [e] at correct
      apply Ordered.skip c (ih sorted) ord
      funext r
      exact correct r (List.mem_finRange r)
    | some r =>
      rw [e] at correct
      apply Ordered.pivot c r (ih sorted) ord
      exact ⟨correct.1,fun s => correct.2 s (List.mem_finRange s)⟩

/-- No pivot trace is an input to this theorem. The computed atoms
certify every quadrant of the original sorted rational columns. -/
theorem computedCertificate (ordered : Sorted cs) (w : Fin n → Int) (i j : Int) :
    rank (intersection w i j cs) = rankDifference w cs i j ∧
    rankDifference w cs i j = tail (atoms w (pivots w cs)) i j ∧
    mixed (rankDifference w cs) i j = count (atoms w (pivots w cs)) i j := by
  have trace := computedTrace w ordered
  exact ⟨projectionIdentity trace i j, by rw [rankCertificate trace], multiplicity trace i j⟩

/-! The delayed-cancellation fixture has x₁ ↦ y₁+y₃ and x₀ ↦ y₁.
Reducing the second column creates a pivot of grade 3. -/
private def target (r : Fin 2) : Int := if r = 0 then 1 else 3
private def firstCol : Column 2 := ⟨1,fun _ => 1⟩
private def lastCol : Column 2 := ⟨0,fun r => if r = 0 then 1 else 0⟩

theorem delayedCertificate :
    mixed (rankDifference target [lastCol,firstCol]) 0 3 = 1 := by
  have ordered : Sorted [lastCol,firstCol] := by
    simp [Sorted,List.pairwise_cons,lastCol,firstCol]
  rw [multiplicity (computedTrace target ordered)]
  decide +kernel

#print axioms reduce_span
#print axioms cleared
#print axioms prefixSpan
#print axioms prefixBasis
#print axioms projectedTriangular
#print axioms projectedBasis
#print axioms kernelSpan
#print axioms intersectionRows
#print axioms intersectionBasis
#print axioms finiteExchange
#print axioms basisLength
#print axioms projectionIdentity
#print axioms rankCertificate
#print axioms multiplicity
#print axioms computedTrace
#print axioms computedCertificate
#print axioms delayedCertificate
end RE2.FlagReduction
