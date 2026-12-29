"""Independent presentation compiler and exact simultaneous image verifier."""
from hashlib import sha256
from pathlib import Path
from math import gcd
import re
import tempfile
from functools import lru_cache


def need(test, why):
    if not test:
        raise ValueError(why)


def fields(s, keys):
    need(type(s) is dict and set(s)==set(keys.split()), "unexpected presentation fields")


def num(x):
    need(type(x) is str and 0<len(x)<=42 and str(int(x))==x and int(x).bit_length()<=128, "bad integer")
    return int(x)


def modulus(x):
    m=num(x)
    need(m==0 or m>=2,"invalid order")
    return m


def vector(x,n):
    need(type(x) is list and len(x)==n,"coefficient count")
    return list(map(num,x))


def factor(xs):
    need(type(xs) is list and 1<=len(xs)<=16,"factor width")
    result={}
    for x in xs:
        fields(x,"id degree order")
        name,deg=x["id"],x["degree"]
        need(type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,40}",name) and name not in result,"basis label")
        need(type(deg) is int and abs(deg)<=10**6,"degree")
        result[name]=(deg,modulus(x["order"]))
    return result


def tensor(s):
    fields(s,"kind ring left right panels factors")
    a,b=map(factor,[s["left"],s["right"]])
    basis=[i+"*"+j for i in a for j in b]
    ps=s["panels"]
    n=len(basis)
    need(n<=32 and type(ps) is list and 1<=len(ps)<=32,"bounded panel system")
    labels=set()
    rows=[]
    for p in ps:
        fields(p,"id order coefficients rhs modulus")
        lab,order=p["id"],p["order"]
        need(type(lab) is str and 0<len(lab.encode())<=80 and lab not in labels and order in ("LR","RL"),"panel")
        labels.add(lab)
        m=modulus(p["modulus"])
        cs=vector(p["coefficients"],n)
        if order=="RL":
            cs=[cs[j*len(a)+i]*(-1 if (dx*dy)%2 else 1)
                for i,(dx,_) in enumerate(a.values()) for j,(dy,_) in enumerate(b.values())]
        for k,(_,u) in enumerate(a.values()):
            for l,(_,v) in enumerate(b.values()):
                image=gcd(u,v)*cs[k*len(b)+l]
                need(image==0 or m and image%m==0,"tensor map does not descend")
        rows.append((cs,num(p["rhs"]),m))
    pure=s["factors"]
    if pure is not None:
        fields(pure,"left right")
        xs,ys=vector(pure["left"],len(a)),vector(pure["right"],len(b))
        for i,z in enumerate(x*y for x in xs for y in ys):
            rows.append(([int(k==i) for k in range(n)],z,0))
    return basis,rows



def tower(s):
    fields(s,"kind ring groups maps section_degree")
    gs=s["groups"]
    ds=s["maps"]
    e=s["section_degree"]
    need(s["ring"]=="Z" and type(e) is int and 0<=e<=3 and type(gs) is list and type(ds) is list and
         1<=len(gs)<=8 and len(ds)==len(gs),"tower shape")
    need(all(type(g) is list and 1<=len(g)<=6 for g in gs),"group rank")
    groups=[list(map(modulus,g)) for g in gs]
    pairs=list(zip(groups,groups[1:]+groups[-1:]))
    indices=[(i,p,j,k) for i,(t,a) in enumerate(pairs) for p in range(1+(e if i==len(gs)-1 else 0))
             for j in range(len(a)) for k in range(len(t))]
    need(len(indices)<=64,"tower system too large")
    basis=["s%d_%d_%d_%d"%x for x in indices]
    rows=[]
    for i,(t,a) in enumerate(pairs):
        tail=i==len(gs)-1
        maps=ds[i]
        need(type(maps) is list and 1<=len(maps)<=(4 if tail else 1),"transition length")
        n,m=len(a),len(t)
        need(all(type(d) is list and len(d)==m for d in maps),"transition target")
        maps=[[vector(r,n) for r in d] for d in maps]
        for d in maps:
            for z,r in zip(t,d):
                need(all(not u*h or z and (u*h)%z==0 for u,h in zip(a,r)),"transition fails descent")
        for power in range(len(maps)+(e if tail else 0)):
            for r,z in enumerate(t):
                for col in range(m):
                    row=[maps[power-p][r][j] if i==h and k==col and 0<=power-p<len(maps) else 0
                         for h,p,j,k in indices]
                    rows.append((row,int(not power and col==r),z))
        for l,(h,_,j,k) in enumerate(indices):
            if h==i and t[k]:
                rows.append(([t[k]*int(b==l) for b in range(len(indices))],0,a[j]))
    return basis,rows



def classes(s):
    fields(s,"kind category ring degree comparison objects triples left right")
    need(s["ring"]=="Z" and type(s["degree"]) is int and s["degree"]==0 and s["category"]=="split_Q",
         "expected split rational K0")
    objs=s["objects"]
    triples=s["triples"]
    need(type(objs) is list and 1<=len(objs)<=24 and type(triples) is list and len(triples)<=48,"presentation size")
    dims={}
    for obj in objs:
        fields(obj,"id dimension")
        name,dim=obj["id"],obj["dimension"]
        need(type(name) is str and 0<len(name.encode())<=40 and name not in dims and type(dim) is int
             and 0<=dim<=10**6,"object")
        dims[name]=dim
    for t in triples:
        need(type(t) is list and len(t)==3 and all(type(x) is str and x in dims for x in t),"triple")
        need(dims[t[0]]+dims[t[2]]==dims[t[1]],"dimension relation")
    n=len(dims)
    diff=[a-b for a,b in zip(vector(s["left"],n),vector(s["right"],n))]
    if s["comparison"]=="dimension":
        return ["zero"],[([0],sum(d*c for d,c in zip(dims.values(),diff)),0)]
    need(s["comparison"]=="presentation" and triples,"no comparison")
    return [f"split_{i}" for i in range(len(triples))],[
        ([(m==x)-(l==x)-(r==x) for l,m,r in triples],t,0) for x,t in zip(dims,diff)]



STREAMS = {"product_difference","variable_lag","countable_sweep"}


def stream(s):
    def coefficient(value):
        z=num(value)
        need(abs(z) < 2**20,"stream coefficient")
        return z
    need(s["ring"]=="Z","integral streams")
    if "model" in s:
        fields(s,"kind ring model assembly relation rank diagonal")
        need(s["kind"]=="variable_lag" and s["model"]=="growing_cyclic_v1" and
             s["assembly"]=="product" and s["relation"]=="2" and s["rank"]=="n+1"
             and s["diagonal"] in ("0","1"),"unregistered varying-rank presentation")
        return ["inverse_unit"],[([int(s["diagonal"])],1,2)]
    if s["kind"]=="product_difference":
        fields(s,"kind ring transition")
        t=s["transition"]
        if type(t) is dict:
            fields(t,"law start between")
            need(t["law"]=="square_reset" and type(t["start"]) is int and
                 0<=t["start"]<=65536,"reset tower")
            coefficient(t["between"])
            a=1
        else:
            a=coefficient(t) or 1
    else:
        if "head" in s:
            fields(s,"kind ring divisor diagonal slope offset head square_sign")
            need(type(s["head"]) is list and len(s["head"])<=128 and
                 type(s["square_sign"]) is bool and
                 (not s["square_sign"] or (s["kind"]=="variable_lag" and
                                          abs(coefficient(s["diagonal"]))==1)),"lag head or sign")
            for t in s["head"]:
                coefficient(t)
        else:
            fields(s,"kind ring divisor diagonal slope offset")
        need(type(s["divisor"]) is int and 2<=s["divisor"]<=64,"dependency order")
        coefficient(s["slope"])
        coefficient(s["offset"])
        a=coefficient(s["diagonal"])
    return ["inverse_unit"],[([a],1,0)]


def prediction(s):
    fields(s,"kind ring prime exponent degree order comparison")
    p,e,n=s["prime"],s["exponent"],s["degree"]
    need(all(type(i) is int for i in (p,e,n)) and 2<=p<=251 and 1<=e<=8 and
         1<=n<=64 and all(p%d for d in range(2,p)),"prime power and positive degree")
    need(s["ring"]=="Z" and s["comparison"] in ("conditional","unconditional"),"comparison")
    order=(p**(e*((n+1)//2))-1 if n%2 else 1)
    proposed=num(s["order"])
    need(order.bit_length()<=128 and proposed>0,"order range")
    return ["predicted_order"],[([1],order,0),([1],proposed,0)]


def augmentation(s):
    fields(s,"kind ring scalars products weight degree")
    need(s["ring"]=="Z" and s["scalars"] in ("Q","F2") and type(s["weight"]) is int and
         -128<=s["weight"]<=0 and type(s["degree"]) is int and s["degree"]==0,"filtered algebra")
    products=s["products"]
    need(type(products) is list and 1<=len(products)<=7,"arity window")
    xs=[num(x) for x in products]
    need(all(x in (0,1) if s["scalars"]=="F2" else x.bit_length()<=16 for x in xs),"coefficient")
    return ["unary_identity"],[([xs[0]**j],v,0) for j,v in enumerate([1,*xs])]


def compile_system(s):
    need(s["ring"] in ("Z","Q"),"coefficient ring")
    basis,rows={**dict.fromkeys(STREAMS,stream),"finite_field_prediction":prediction,"strict_augmentation":augmentation,"joint_tensor_lift":tensor,"tower_section":tower,"k0_comparison":classes}[s["kind"]](s)
    targets=[i for i,(_,_,m) in enumerate(rows) if m]
    need(1<=len(basis)<=64-len(targets) and 1<=len(rows)<=64,"bounded presentation")
    matrix=[[str(x) for x in r]+[str(-m if j==i else 0) for j in targets] for i,(r,_,m) in enumerate(rows)]
    return dict(matrix=matrix,rhs=[str(t) for _,t,_ in rows],basis=basis)


def check(req,s,proofs,load,digest,raw,structural=0):
    system=compile_system(s)
    need(raw(proofs["system"])==raw(system),"changed panel system")
    ic=load("check_integral_schur")
    l=req["limits"]
    meter=ic.Arithmetic(l["max_bits"],l["replay_work"]-structural)
    m,n=len(system["rhs"]),len(system["matrix"][0])
    d=meter.matrix(system["matrix"],m,n)
    rhs=meter.vector(system["rhs"],m)
    answer=proofs["response"]
    fields(answer,"scale smith response")
    diag,u,*_=ic.smith(d,answer["smith"])
    scale=meter.scalar(answer["scale"])
    common=1
    if s["ring"]=="Q":
        for row,k in zip(u.rows,diag):
            t=sum(x*y for x,y in zip(row,rhs))
            common*=k//gcd(k,t*common)
    need(scale==common,"noncanonical common denominator")
    resp=answer["response"]
    ok=ic.response(d,[scale*t for t in rhs],resp)
    if ok:
        result=dict(status="certified",numerators=resp["solution"][:len(system["basis"])],denominator=str(scale))
    else:
        need(s["ring"]=="Z" or resp["modulus"]=="0","congruence does not obstruct Q")
        result=dict(status="obstructed",separator=resp)
    claim=dict(source_sha256=digest(s),system_sha256=digest(system),basis=system["basis"],
               predicate=req["objective"]["predicate"],ring=s["ring"],decision=result)
    if s["kind"]=="finite_field_prediction":
        need(s["comparison"]=="conditional","missing field comparison")
        claim.update(comparison_proved=False,requires="finite_field_K_group_comparison",
                     predicted_order=system["rhs"][0])
    elif s["kind"]=="variable_lag" and s.get("model")=="growing_cyclic_v1":
        claim.update(model=s["model"],presentation=dict(rank="n+1",relation="2",assembly="product"),
                     consequence="three_term_elimination" if ok else "no_right_inverse_at_zero")
    elif s["kind"]=="strict_augmentation":
        claim.update(scalars=s["scalars"],scope="strict_rank_one_positive_arity")
    need(raw(claim)==raw(proofs["root"]),"changed lift conclusion")
    return claim,ok


CYCLIC_PINS = {
    "Boardman": "e8a6f3a13a7c9e078d793952485d511af56cb69e27564cbd3b9a2ba6fcb348c5",
    "QuotientLayers": "3fd3d0e1dce43c71faee8e65f3febf60dd40389eae642a0348e244f060130d5f",
    "TowerSections": "80f0adaa394c0456ba5c2b523113aaa48f3b5212f86927badbd205900d11ef4d",
    "VariableLag": "33c2c83c7ef447c7cf9c1304d1b1a34dd310e26a414fb649c7c511f16d250ff8",
    "TorsionLag": "69276fe4d1486f810df70c201dd5618f19ed61770efa1ec83c2a8666c2a00b26"
}


def render(s,proofs):
    if s["kind"]=="variable_lag" and s.get("model")=="growing_cyclic_v1":
        ok="solution" in proofs["response"]["response"]
        need(ok==(s["diagonal"]=="1"),"diagonal verdict")
        goal=("Elimination" if ok else "¬ ∃ g : Stream → Stream, ∀ y, singular (g y) = y")
        theorem="eliminate" if ok else "no_right"
        return ("import TorsionLag\nnamespace RE2.Simultaneous\n"
                "open RE2.Compression.TorsionLag\n"
                f"theorem decision : {goal} := {theorem}\nend RE2.Simultaneous\n"),goal

    if s["kind"] in ("finite_field_prediction","strict_augmentation"):
        return extension_proof(s,"solution" in proofs["response"]["response"])
    if s["kind"] in STREAMS:
        return stream_proof(s,"solution" in proofs["response"]["response"])
    system=proofs["system"]
    data=proofs["response"]
    decision=data["response"]
    names=["_x"+str(i) for i in range(len(system["matrix"][0]))]
    equations=["d > 0" if s["ring"]=="Q" else "d = 1"]
    for row,t in zip(system["matrix"],system["rhs"]):
        lhs=" + ".join(f"({a}) * {x}" for a,x in zip(row,names) if int(a)) or "0"
        equations.append(lhs+f" = ({t}) * d")
    exists="∃ (d "+" ".join(names)+" : Int), "+" ∧ ".join(equations)
    if "solution" in decision:
        witnesses=", ".join(f"({x} : Int)" for x in [data["scale"],*decision["solution"]])
        goal=exists
        proof=f"exact ⟨{witnesses}, by decide⟩"
    else:
        goal="¬ ("+exists+")"
        variables=", ".join(["d",*names,*("h"+str(i) for i in range(len(equations)))])
        proof="rintro ⟨"+variables+"⟩\n  omega"
    return ("import Init\nnamespace RE2.Simultaneous\nset_option maxHeartbeats 4000000\n"
            "set_option maxRecDepth 8192\ntheorem decision : "+goal+" := by\n  "+proof+
            "\nend RE2.Simultaneous\n"),goal


@lru_cache(maxsize=8)
def audited(audit, compiler, compiler_digest, text):
    with tempfile.TemporaryDirectory() as work:
        return audit(compiler,Path(work),"Submitted",text)


def certify(s,proofs,lean,load,digest,expected=None):
    sc=load("check_composition_schur")
    text,goal=render(s,proofs)
    declaration="RE2.Simultaneous.decision"
    if expected is not None:
        need(expected.get("declaration")==declaration and expected.get("statement")==goal,"changed statement")
    compiler=sc.formal._compiler(lean)
    compiler_hash=sha256(Path(compiler).read_bytes()).digest()
    extra={}
    if s["kind"]=="variable_lag" and s.get("model")=="growing_cyclic_v1":
        sources=tuple((name,(sc.formal.ROOT/(name+".lean")).read_bytes()) for name in CYCLIC_PINS)
        pins={k:sha256(raw).hexdigest() for k,raw in sources}
        need(pins==CYCLIC_PINS,"changed varying-rank theorem module")
        dependencies=sc._dependencies(compiler,compiler_hash,sources)
        with tempfile.TemporaryDirectory() as folder:
            for name,data,_ in dependencies:
                (Path(folder)/(name+".olean")).write_bytes(data)
            n,t,a=sc.audit(compiler,Path(folder),"Submitted",text)
        extra["modules"]=pins
    else:
        n,t,a=audited(sc.audit,compiler,compiler_hash,text)
    return dict(**extra,format="encabulator/simultaneous-lean-v1",source_sha256=digest(s),system_sha256=digest(proofs["system"]),
                compiler=dict(version=sc.formal.VERSION,commit=sc.formal.COMMIT),
                generator_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                declaration=declaration,statement=goal,proof_sha256=sha256(text.encode()).hexdigest(),
                checked=dict(declarations=n,theorems=t,axioms=list(a)))

def reset_tower(t):
    m,start=int(t["between"]),t["start"]
    source=f"""open Classical in
noncomputable def a (n : Nat) : Int :=
  if ∃ k : Nat, n = k*k + {start} then 0 else ({m})

def cutoff (n : Nat) := (n+1)*(n+1) + {start}
theorem hit (n : Nat) : n ≤ cutoff n ∧ a (cutoff n) = 0 := by
  constructor
  · unfold cutoff; rw [Nat.mul_succ]; omega
  · unfold a; exact ite_eq_left ⟨n+1, rfl⟩

noncomputable def back (y : Seq) : Nat → Nat → Int
  | 0, _ => 0
  | k+1, n => y n + a n * back y k (n+1)
theorem stable (y : Seq) (n r : Nat) (zero : a (n+r) = 0)
    (u v : Nat) (hu : r < u) (hv : r < v) : back y u n = back y v n := by
  induction r generalizing n u v with
  | zero =>
    change a n = 0 at zero
    cases u <;> cases v <;> first | omega | simp [back,zero]
  | succ r ih =>
    cases u with
    | zero => omega
    | succ u =>
      cases v with
      | zero => omega
      | succ v =>
        simp only [back]
        rw [ih (n+1) (by rw [show n+1+r = n+(r+1) by omega]; exact zero)
          u v (by omega) (by omega)]

noncomputable def solve (y : Seq) (n : Nat) := back y (cutoff n+1) n
theorem right (y : Seq) (n : Nat) : solve y n - a n * solve y (n+1) = y n := by
  obtain ⟨le,stop⟩ := hit n
  obtain ⟨le',stop'⟩ := hit (n+1)
  have bound : cutoff n ≤ cutoff (n+1) := by
    unfold cutoff
    exact Nat.add_le_add_right (Nat.mul_le_mul (by omega) (by omega)) _
  unfold solve
  rw [back]
  by_cases h : n = cutoff n
  · have eq : a n = 0 := h ▸ stop
    rw [eq]; omega
  · have jump := stable y (n+1) (cutoff n-(n+1))
        (by rw [show n+1+(cutoff n-(n+1))=cutoff n by omega]; exact stop)
        (cutoff n) (cutoff (n+1)+1) (by omega) (by omega)
    rw [jump]; omega

theorem noGlobalSection : ¬ ∀ n : Nat, ∀ b : Int, ∃ x : Int, a n * x = b := by
  intro h
  obtain ⟨x,e⟩ := h (cutoff 0) 1
  rw [(hit 0).2] at e
  omega
"""
    return source,"∀ y : Seq, ∃ x : Seq, ∀ n, x n - a n * x (n+1) = y n","intro y; exact ⟨solve y,right y⟩"


def difference(s,ok):
    if type(s["transition"]) is dict:
        need(ok,"reset tower always admits a section of product difference")
        return reset_tower(s["transition"])
    m=int(s["transition"])
    source=f"""def d (x : Seq) (n : Nat) := x n - ({m}) * x (n+1)
"""
    goal="∀ y : Seq, ∃ x : Seq, d x = y"
    if ok:
        if m==0:
            return source,goal,"intro y; exact ⟨y, by funext n; simp [d]⟩"
        source+=f"""def x (y : Seq) : Seq
  | 0 => 0
  | n+1 => ({m}) * (x y n - y n)
"""
        return source,goal,"intro y; refine ⟨x y, ?_⟩; funext n; unfold d; simp only [x]; omega"
    # Taking every other coordinate gives a positive multiplier m².
    b=m*m
    proof=f"""intro h
  obtain ⟨x,hx⟩ := h (fun n => if n%2=0 then 1 else 0)
  have step (j : Nat) : x (2*j) = {b} * x (2*(j+1))+1 := by
    have e := congrFun hx (2*j)
    have o := congrFun hx (2*j+1)
    unfold d at e o
    rw [ite_eq_left (by omega)] at e
    rw [ite_eq_right (by omega)] at o
    rw [show 2*(j+1)=2*j+1+1 by omega]
    omega
  have lower (k j : Nat) : k ≤ ({b-1} * x (2*j)+1).natAbs := by
    induction k generalizing j with
    | zero => exact Nat.zero_le _
    | succ k ih =>
      have := ih (j+1)
      have := step j
      omega
  have bad := lower (({b-1} * x 0+1).natAbs+1) 0
  simp at bad
  omega"""
    return source,"¬ ("+goal+")",proof


def triangular(s,ok):
    a,q,k,b=map(int,(s["diagonal"],s["divisor"],s["slope"],s["offset"]))
    sweep=s["kind"]=="countable_sweep"
    weight=f"({k}) * i + ({b})"
    if "head" in s:
        weight=f"(({list(map(int,s['head']))} : List Int)[i]?).getD ({weight})"
    source=f"""def w (i : Nat) : Int := {weight}
def d (x : Seq) (n : Nat) := ({a}) * x n - (if n=0 then 0 else w n * x (n/{q}))
def InLevel (k : Nat) (x : Seq) := ∀ n, n < k → x n = 0
def Filtered (f : Seq → Seq) := ∀ k x, InLevel k x → InLevel k (f x)
def Contractible := ∃ h : Seq → Seq, Filtered h ∧ (∀ x, h (d x) = x) ∧ (∀ x, d (h x) = x)
"""
    if not ok:
        return source,"¬ Contractible","""rintro ⟨h,_,_,inv⟩
  have e := congrFun (inv (fun _ => 1)) 0
  simp only [d,ite_true] at e
  omega"""
    source+=f"""def solve (y : Seq) (n : Nat) : Int :=
  if _h : n=0 then ({a}) * y n else ({a}) * (y n + w n * solve y (n/{q}))
termination_by n
decreasing_by omega

theorem right (y : Seq) : d (solve y) = y := by
  funext n
  unfold d
  rw [solve]
  split <;> omega

theorem left (x : Seq) : solve (d x) = x := by
  funext n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    rw [solve]
    split
    · simp_all [d]
    · rw [ih (n/{q}) (by omega)]
      unfold d
      split <;> omega

theorem linear (y z : Seq) :
    solve (fun n => y n - z n) = fun n => solve y n - solve z n := by
  have e : d (fun n => solve y n - solve z n) = fun n => y n - z n := by
    funext n
    have h := congrFun (right y) n
    have g := congrFun (right z) n
    unfold d at *
    simp only [Int.mul_sub]; split <;> omega
  exact (congrArg solve e).symm.trans (left _)

theorem filtered : Filtered solve := by
  intro l y hy n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro h
    rw [solve,hy n h]
    split
    · simp
    · rw [ih (n/{q}) (by omega) (by omega)]
      simp

theorem filtered_d : Filtered d := by
  intro l x hx n hn
  unfold d
  rw [hx n hn, hx (n/{q}) (by omega)]
  simp

theorem inverse : Contractible := ⟨solve,filtered,left,right⟩
"""
    if not sweep:
        if s.get("square_sign"):
            source+=r"""
open Classical in
noncomputable def twist (x : Seq) (n : Nat) : Int :=
  if ∃ j : Nat, n = j*j then -x n else x n
theorem twice (x : Seq) : twist (twist x) = x := by
  funext n
  unfold twist
  split <;> omega
theorem filtered_twist : Filtered twist := by
  intro k x h n hn
  unfold twist
  rw [h n hn];simp
noncomputable def actual (x : Seq) := twist (d x)
"""
            return source,("∃ h : Seq → Seq, Filtered h ∧ (∀ x, h (actual x) = x) ∧ "
                           "(∀ x, actual (h x) = x)"),"""refine ⟨fun y => solve (twist y),?_,?_,?_⟩
  · exact fun k x hx => filtered k _ (filtered_twist k x hx)
  · intro x; change solve (twist (twist (d x))) = x; rw [twice,left]
  · intro x; change twist (d (solve (twist x))) = x; rw [right,twice]"""
        return source,"Contractible","exact inverse"
    source+=r"""
def cut (k : Nat) (x : Seq) (i : Nat) := if i < k then 0 else x i
def p (k : Nat) := cut k
def r (k : Nat) (y : Seq) := d (p k (solve y))
def h (k : Nat) (y : Seq) (i : Nat) := if i < k then solve y i else 0

theorem stage (k : Nat) (x : Seq) :
    p k (p k x) = p k x ∧ r k (r k x) = r k x ∧
    r k (d x) = d (p k x) ∧
    (∀ i, x i - p k x i = h k (d x) i) ∧
    (∀ i, x i - r k x i = d (h k x) i) := by
  have pp (z : Seq) : p k (p k z) = p k z := by funext i; unfold p cut; split <;> rfl
  refine ⟨pp x, ?_, ?_, ?_, ?_⟩
  · unfold r; rw [left,pp]
  · unfold r; rw [left]
  · intro i; simp only [p,cut,h,left]; split <;> omega
  · intro i
    have e := congrFun (right x) i
    have pieces (j : Nat) : h k x j = solve x j - p k (solve x) j := by
      unfold h p cut
      split <;> omega
    unfold r
    unfold d at e ⊢
    simp only [pieces,Int.mul_sub]
    split <;> omega

theorem stage_filtered (k : Nat) : Filtered (p k) ∧ Filtered (r k) ∧ Filtered (h k) := by
  have a : Filtered (p k) := by
    intro l y hy i hi
    simp [p,cut,hy i hi]
  refine ⟨a, fun l y hy => filtered_d l _ (a l _ (filtered l y hy)), ?_⟩
  intro l y hy i hi
  simp [h,filtered l y hy i hi]

theorem stable (n k : Nat) (hk : n ≤ k) (x : Seq) :
    InLevel n (p k x) ∧ InLevel n (r k x) ∧ ∀ i, i < n → h k x i = solve x i := by
  have a (y : Seq) : InLevel n (p k y) := by
    intro i hi
    simp [p,cut,show i < k by omega]
  exact ⟨a x, filtered_d n _ (a _), fun i hi => ite_eq_left (by omega)⟩
"""
    goal=("Contractible ∧ (∀ n k : Nat, n ≤ k → ∀ x : Seq, InLevel n (p k x) ∧ "
          "InLevel n (r k x) ∧ ∀ i, i < n → h k x i = solve x i)")
    return source,goal,"exact ⟨inverse,stable⟩"


def stream_proof(s,ok):
    stem,goal,proof=(difference if s["kind"]=="product_difference" else triangular)(s,ok)
    return ("import Init\nnamespace RE2.Simultaneous\nabbrev Seq := Nat → Int\n"+stem+
            "theorem decision : "+goal+" := by\n  "+proof+"\nend RE2.Simultaneous\n"),goal

def extension_proof(s,ok):
    source = "import Init\nnamespace RE2.Simultaneous\n"
    if s["kind"]=="finite_field_prediction":
        p,n,e=s["prime"],s["degree"],s["exponent"]
        source+=f"""def q : Nat := {p}^{e}
def predicted (n : Nat) := if n%2=0 then 1 else q^((n+1)/2)-1
theorem arithmetic : predicted {n} = {prediction(s)[1][0][1]} := by decide
"""
        # No group identification axiom. An actual comparison is a premise.
        test=f"order = {s['order']}"
        goal=f"∀ order : Nat, order = predicted {n} → "+(test if ok else "¬ ("+test+")")
        proof="intro order comparison; rw [comparison]; decide"
    else:
        xs=s["products"]
        source+=r"""
/- On a degree zero commutative line the endomorphism is determined by
its scalar. Write the positive arity as n+1. The augmentation ignores
the permutation labels. Reduced cells with repeated neighbors are zero. -/
def aug (a : Int) (n k : Nat) : Int := if k=0 then a^n else 0
theorem unary (a : Int) : aug a 0 0 = 1 := by simp [aug]
theorem equivariant (a : Int) (n k : Nat) (σ τ : Fin (n+1) → Fin (n+1)) :
    (fun _ : Fin (n+1) → Fin (n+1) => aug a n k) σ =
    (fun _ : Fin (n+1) → Fin (n+1) => aug a n k) τ := rfl
theorem edge (a : Int) (n : Nat) : aug a n 0 - aug a n 0 = 0 := by omega
theorem higher_face (a : Int) (n k : Nat) : aug a n (k+1) = 0 := by simp [aug]
theorem insert (a : Int) (n m k l : Nat) :
    aug a (n+m) (k+l) = aug a n k * aug a m l := by
  cases k <;> cases l <;> simp [aug,Int.pow_add]
theorem positive_shuffle (a : Int) (n m k l : Nat) (h : 0 < k+l)
    (signs : List Int) : (signs.map (fun sign => sign * aug a (n+m) (k+l))).sum = 0 := by
  induction signs with
  | nil => rfl
  | cons _ _ ih => simp only [List.map_cons,List.sum_cons,ih]; unfold aug; rw [ite_eq_right (Nat.ne_of_gt h)]; simp
"""
        source+=f"""def weight : Int := ({s["weight"]})
theorem filtered (n : Nat) : ((n:Int)+1) * weight ≤ weight := by unfold weight; omega
def mul : Int := ({xs[0]})
"""
        eqs=" ∧ ".join(f"aug mul {i+1} 0 = ({a})" for i,a in enumerate(xs))
        if ok:
            goal=f"({eqs}) ∧ ∀ n m k l, aug mul (n+m) (k+l) = aug mul n k * aug mul m l"
            proof="exact ⟨by decide, insert mul⟩"
        else:
            goal=f"¬ ({eqs})"
            proof="decide"
    return source+"theorem decision : "+goal+" := by\n  "+proof+"\nend RE2.Simultaneous\n",goal
