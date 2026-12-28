/-
Integral two-term cochain complex with D = [[1,1],[1,3]]. All flags
are decreasing. No infinite sum, page transport or obstruction theorem
is used. The final specialization is a pointwise statement for each n.
-/
namespace RE2.IntegralSchur

abbrev V := Int × Int

def D (v : V) : V := (v.1+v.2, v.1+3*v.2)
def S (a : Int) : Int := 2*a

/-- Domain and codomain basis maps from diagonal to original coordinates. -/
def P (v : V) : V := (v.1-v.2,v.2)
def Pinv (v : V) : V := (v.1+v.2,v.2)
def Q (v : V) : V := (v.1,v.1+v.2)
def Qinv (v : V) : V := (v.1,v.2-v.1)

theorem unimodular (v : V) : P (Pinv v) = v ∧ Pinv (P v) = v ∧
    Q (Qinv v) = v ∧ Qinv (Q v) = v := by
  rcases v with ⟨x,y⟩
  simp [P,Pinv,Q,Qinv]
  omega

theorem diagonal (v : V) : Qinv (D (P v)) = (v.1, S v.2) := by
  simp [Qinv,D,P,S]
  omega

def p0 (v : V) := v.2
def p1 (v : V) := v.2-v.1
def i0 (a : Int) : V := (-a,a)
def i1 (a : Int) : V := (0,a)
def h (v : V) : V := (v.1,0)

def add (x y : V) : V := (x.1+y.1, x.2+y.2)
def sub (x y : V) : V := (x.1-y.1, x.2-y.2)

/-- Additivity gives integral linearity. -/
theorem additive (v w : V) (a b : Int) :
    D (add v w) = add (D v) (D w) ∧ S (a+b) = S a + S b ∧
    p0 (add v w) = p0 v + p0 w ∧ p1 (add v w) = p1 v + p1 w ∧
    i0 (a+b) = add (i0 a) (i0 b) ∧ i1 (a+b) = add (i1 a) (i1 b) ∧
    h (add v w) = add (h v) (h w) ∧
    P (add v w) = add (P v) (P w) ∧ Q (add v w) = add (Q v) (Q w) ∧
    Pinv (add v w) = add (Pinv v) (Pinv w) ∧ Qinv (add v w) = add (Qinv v) (Qinv w) := by
  simp [D,S,add,p0,p1,i0,i1,h,P,Q,Pinv,Qinv]
  omega

theorem chain_maps (v : V) (a : Int) :
    p1 (D v) = S (p0 v) ∧ D (i0 a) = i1 (S a) := by
  simp [p0,p1,D,i0,i1,S]
  omega

theorem retraction (a : Int) : p0 (i0 a) = a ∧ p1 (i1 a) = a := by
  simp [i0,i1,p0,p1]

theorem contraction (x y : V) :
    i0 (p0 x) = sub x (h (D x)) ∧ i1 (p1 y) = sub y (D (h y)) := by
  simp [p0,p1,D,i0,i1,h,sub]
  omega

theorem normalized (a : Int) (y : V) : h (i1 a) = (0,0) ∧ p0 (h y) = 0 := by
  exact ⟨rfl,rfl⟩

theorem kernel_zero (x : V) : D x = (0,0) ↔ x = (0,0) := by
  rcases x with ⟨x,y⟩
  simp [D]
  omega

/-- Integral lifting of the residual equation. -/
def reconstruct (w : V) (a : Int) : V := add (h w) (i0 a)

theorem response (w : V) (a : Int) : D (reconstruct w a) = w ↔ S a = p1 w := by
  rcases w with ⟨x,y⟩
  simp [reconstruct,h,i0,add,D,S,p1]
  omega

theorem image_iff_even (w : V) : (∃ v, D v = w) ↔ p1 w % 2 = 0 := by
  constructor
  · rintro ⟨v,rfl⟩
    rw [(chain_maps v 0).1]
    unfold S
    omega
  · intro e
    exact ⟨_,(response w (p1 w / 2)).mpr (by unfold S; omega)⟩


/-- The cokernel is the quotient by the *integral* image. -/
def Related (v w : V) := ∃ x, D x = sub v w
abbrev Coker := Quot Related
def cls (v : V) : Coker := Quot.mk Related v
def residue (v : V) : Fin 2 := ⟨(p1 v % 2).toNat, by omega⟩

theorem related_iff (v w : V) : Related v w ↔ residue v = residue w := by
  unfold Related
  rw [image_iff_even,Fin.ext_iff]
  simp only [p1,sub,residue]
  omega

def encode : Coker → Fin 2 :=
  Quot.lift residue (fun a b => (related_iff a b).mp)

def decode (a : Fin 2) : Coker := cls (i1 (a.val : Int))

theorem encode_decode (a : Fin 2) : encode (decode a) = a := by
  change residue (i1 (a.val : Int)) = a
  apply Fin.ext
  simp only [residue,p1,i1]
  omega

theorem decode_encode (x : Coker) : decode (encode x) = x := by
  induction x using Quot.ind with
  | _ v =>
    exact Quot.sound ((related_iff _ _).mpr (encode_decode (residue v)))

theorem class_eq (v w : V) : cls v = cls w ↔ Related v w := by
  constructor
  · intro e
    exact (related_iff _ _).mpr (congrArg encode e)
  · exact Quot.sound

theorem residue_add (v w : V) : residue (add v w) = residue v + residue w := by
  apply Fin.ext
  simp only [residue,p1,add,Fin.add_def]
  omega

/-- Addition transported from Fin 2 agrees with addition of representatives. -/
def plus (x y : Coker) : Coker := decode (encode x + encode y)

theorem plus_classes (v w : V) : plus (cls v) (cls w) = cls (add v w) := by
  change decode (residue v + residue w) = _
  rw [← residue_add]
  exact decode_encode (cls (add v w))

theorem cokernel_mod_two :
    (∀ x, decode (encode x) = x) ∧ (∀ a, encode (decode a) = a) ∧
    (∀ x y, encode (plus x y) = encode x + encode y) ∧
    (∀ v w, plus (cls v) (cls w) = cls (add v w)) :=
  ⟨decode_encode,encode_decode,fun _ _ => encode_decode _,plus_classes⟩

theorem torsion :
    cls (0,1) ≠ cls (0,0) ∧ plus (cls (0,1)) (cls (0,1)) = cls (0,0) ∧
    ¬ (∃ x, D x = (0,1)) ∧ D (-1,1) = (0,2) := by
  rw [plus_classes,ne_eq,class_eq,class_eq,related_iff,related_iff,image_iff_even]
  decide


/-- A coordinate of weight w lies in the decreasing filtration F^s when
it is zero or s ≤ w. The reduced coordinate keeps the second weight. -/
def layer (w s a : Int) : Prop := a = 0 ∨ s ≤ w

def flag (u v s : Int) (x : V) : Prop :=
  layer u s x.1 ∧ layer v s x.2

theorem flag_subgroup (u v s : Int) : flag u v s (0,0) ∧
    ∀ x y, flag u v s x → flag u v s y → flag u v s (sub x y) := by
  simp only [flag,layer,sub]
  refine ⟨by simp,?_⟩
  intro x y g k
  omega

theorem decreasing (u v s t : Int) (st : s ≤ t) (x : V) :
    flag u v t x → flag u v s x := by
  unfold flag layer
  omega

/-- Conditions on the original two-term complex, the residual complex,
both chain maps in both degrees, and the degree -1 homotopy. -/
structure Filtered (a b c d : Int) : Prop where
  diff : ∀ s x, flag a b s x → flag c d s (D x)
  reduced : ∀ s x, layer b s x → layer d s (S x)
  proj0 : ∀ s x, flag a b s x → layer b s (p0 x)
  proj1 : ∀ s x, flag c d s x → layer d s (p1 x)
  incl0 : ∀ s x, layer b s x → flag a b s (i0 x)
  incl1 : ∀ s x, layer d s x → flag c d s (i1 x)
  homotopy : ∀ s y, flag c d s y → flag a b s (h y)

/-- Necessary and sufficient conditions for this specific contraction
with source weights (a,b) and target weights (c,d). -/
theorem filtered_iff (a b c d : Int) :
    Filtered a b c d ↔ b ≤ a ∧ a = c ∧ c ≤ d := by
  constructor
  · intro f
    have e := f.diff a (1,0) (by simp [flag,layer])
    have g := f.homotopy c (1,0) (by simp [flag,layer])
    have k := f.incl0 b 1 (by simp [layer])
    simp [flag,layer,D,h,i0] at e g k
    omega
  · intro compatible
    constructor <;> intro s x g <;>
      simp only [flag,layer,D,S,p0,p1,i0,i1,h] at * <;> grind

theorem filtered_bases {a b c d : Int} (f : Filtered a b c d) (s : Int) (x : V) :
    (flag a b s (P x) ↔ flag a b s x) ∧ (flag a b s (Pinv x) ↔ flag a b s x) ∧
    (flag c d s (Q x) ↔ flag c d s x) ∧ (flag c d s (Qinv x) ↔ flag c d s x) := by
  have := (filtered_iff _ _ _ _).mp f
  simp only [flag,layer,P,Pinv,Q,Qinv]
  omega

/-- Exact image test inside every filtered subcomplex. -/
theorem image_in_layer {a b c d : Int} (f : Filtered a b c d) (s : Int) (y : V)
    (hy : flag c d s y) :
    (∃ x, flag a b s x ∧ D x = y) ↔ (∃ z, layer b s z ∧ S z = p1 y) := by
  constructor
  · rintro ⟨x,g,rfl⟩
    exact ⟨_,f.proj0 s x g,(chain_maps x 0).1.symm⟩
  · rintro ⟨z,g,e⟩
    refine ⟨reconstruct y z,?_,(response y z).mpr e⟩
    have k := f.homotopy s y hy
    have i := f.incl0 s z g
    simp only [flag,layer,reconstruct,add,h,i0] at k i ⊢
    omega

/-- Filtration on H¹ induced by representatives of the original complex. -/
theorem filtered_cokernel {a b c d : Int} (f : Filtered a b c d) (s : Int) (x : Coker) :
    (∃ y, flag c d s y ∧ cls y = x) ↔ (x = cls (0,0) ∨ s ≤ d) := by
  constructor
  · rintro ⟨y,g,rfl⟩
    rcases f.proj1 s y g with z | e
    · left
      rw [class_eq,related_iff]
      apply Fin.ext
      simp only [residue,z]
      rfl
    · exact Or.inr e
  · rintro (rfl | e)
    · exact ⟨(0,0),by simp [flag,layer],rfl⟩
    · exact ⟨_,f.incl1 s ((encode x).val : Int) (Or.inr e),decode_encode x⟩


/-- D is filtered from (0,0) to (1,0), but p1 and h fail on the vector
(1,0) in F¹. Keeping only the second coordinate loses that obstruction. -/
theorem incompatible_flag :
    (∀ s x, flag 0 0 s x → flag 1 0 s (D x)) ∧
    flag 1 0 1 (1,0) ∧ ¬ layer 0 1 (p1 (1,0)) ∧
    ¬ flag 0 0 1 (h (1,0)) ∧ ¬ Filtered 0 0 1 0 := by
  rw [filtered_iff]
  refine ⟨?_,by simp [flag,layer],?_,?_,by omega⟩
  · intro s x g
    simp [flag,layer,D] at *
    omega
  · simp [layer,p1]
  · simp [flag,layer,h]

/-- Even changing the maps cannot give a filtered contraction for the
same bad flag and retained target weight 0. At F¹ the original target
is nonzero, but both the original source and the reduced target vanish. -/
theorem incompatible_no_retraction (pr : V → Int) (inc : Int → V) (hom : V → V)
    (ip : ∀ y, inc (pr y) = sub y (D (hom y))) (i0' : inc 0 = (0,0))
    (fp : ∀ y, flag 1 0 1 y → layer 0 1 (pr y))
    (fh : ∀ y, flag 1 0 1 y → flag 0 0 1 (hom y)) : False := by
  have g : flag 1 0 1 (1,0) := by simp [flag,layer]
  have z := fp _ g
  have e := fh _ g
  simp [layer,flag] at z e
  have eq := ip (1,0)
  rw [z,i0'] at eq
  simp [D,sub,e] at eq

def upper (n : Int) : Int := n + (n.natAbs : Int) + 1

/-- At each index the pivot is level n in both degrees. Only the residual
two-term complex spans the gap. This theorem concerns an individual block. -/
theorem indexed_flag (n : Int) :
    Filtered n n n (upper n) ∧ upper n - n = (n.natAbs : Int) + 1 := by
  rw [filtered_iff]
  unfold upper
  omega

theorem indexed_cokernel (n s : Int) :
    (∃ y, flag n (upper n) s y ∧ cls y = cls (0,1)) ↔ s ≤ upper n := by
  rw [filtered_cokernel (indexed_flag n).1,or_iff_right torsion.1]

/-- Between the weights, the reduced source is absent. In this range the
filtered image test requires vanishing, not just evenness, of the residual. -/
theorem intermediate_image (n s : Int) (hs : n < s) (y : V)
    (hy : flag n (upper n) s y) :
    (∃ x, flag n n s x ∧ D x = y) ↔ p1 y = 0 := by
  rw [image_in_layer (indexed_flag n).1 s y hy]
  simp [layer,show ¬ s ≤ n by omega,S,eq_comm]

theorem unbounded_gaps (M : Nat) : ∃ n, (M : Int) < upper n - n := by
  refine ⟨(M : Int),?_⟩
  unfold upper
  omega

end RE2.IntegralSchur
