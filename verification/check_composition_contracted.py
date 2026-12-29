"""Regenerate the statement only from reviewed data and local qualified modules."""
from hashlib import sha256
from pathlib import Path
import tempfile
import importlib.util
import functools

_spec = importlib.util.spec_from_file_location("_contracted_causal",Path(__file__).with_name("check_composition_causal.py"))
causal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(causal)
sc = causal.sc
formal = sc.formal
PINS = dict(causal.PINS,ZeroThreadLimit="3f72d5f2191b1ebe8c0f7cb3c470f636f97fcb0434b07f96bce1853b2bd2a38b",FiniteLimit="b6979a3838bc33b905fbadb0b9941427625ed1f0c7d509c31651c3c03bf22787",CausalAssembly="eb97907484af9a7564990c913fbe49c039d4d6d07c6e65c06c189aa831c8e1dd",FiniteFilteredTarget="006a33036b37690c85b8f47b5578b0c35c9c336a598f1db7ee5226d1ae861922",CausalTarget="c0f749f56e4fa69bbbc7865a6e8ba6a365e8c8a4f0473e456c086f831b06e565",CausalSupport="56e08b97742c162ccd9430c7bfd2903ea73ef7a0f853ef7a09ac131d2dcdff2d")


def finite(x,cert,ctx):
    nodes=[dict(evidence=cert[k]) for k in ("response","contraction","root")]
    ns="RE2.Compression.Submitted"
    text="import FiniteFilteredTarget\n"+sc.render(x,dict(nodes=nodes)).split("end "+ns)[0]
    text+="open RE2.Compression.FiniteTarget\n"
    for name,obj,key in (("X",x,"source"),("Y",cert["root"]["reduced"],"reduced")):
        w=sc.flatten(obj,"weights")
        low=sc.num(min(w,default=0))
        n=len(w)
        rows=sc.matrix(ctx[key],obj,obj,0)
        text+=sc.values("cycles"+name,rows,name,name,n)
        eq=lambda defs:sc.equation(defs,n)
        bottom=sc.pair(["fun h => by simp [level] at h" for _ in w],"trivial")
        fix=("(by simp only [C@, d@, cycles@, @, pairEq, a_zero, b_zero] at hx ⊢ "
             "<;> (repeat' apply And.intro) <;> (first | rfl | trivial | omega))").replace("@",name) if n else "rfl"
        text+=f"""
def P{name} : Cycles (C{name} 0) where
  p := cycles{name}
  linear := ⟨rfl,fun x y => {eq(['cycles'+name])}⟩
  cycle x := {eq(['C'+name,'d'+name,'cycles'+name])}
  fix x hx := {fix}

theorem bottom{name} (x : {name}) : ((C{name} 0).F {low}).mem x := {bottom}
"""
    degrees=[j for j,ws in enumerate(x["weights"]) for _ in ws]
    n=len(degrees)
    cut=sc.pair([f"(if m = {k} then {coord} else 0)" for k,coord in zip(degrees,sc.coords(n))])
    flags=sc.pair([f"fun e => by simp only [pick, {h} e,ite_self]" for h in sc.coords(n,"hx",(".1",".2"))],"trivial")
    eq="(by simp only [pick,CX,dX,X,pairEq,a_sub,b_sub,a_zero,b_zero] <;> (repeat' apply And.intro) <;> (first | rfl | split <;> simp_all <;> omega | omega))"
    goal="(CX 0).couple.Strong (originalTarget.F (CX 0).couple) ∧ Degreewise degrees originalTarget"
    text+=f"""
def pick (m : Int) (x : X) : X := {cut}
def degrees : Degrees (CX 0) where
  cut := pick
  linear m := ⟨by simp [pick,X,pairEq,a_zero,b_zero],fun x y => {eq}⟩
  idem m x := {eq}
  filt m s x hx := {flags}
  shift m x := {eq}

def originalTarget := colimit PX bottomX
def residualTarget := colimit PY bottomY
theorem cycleTower (s : Int) : Couple.RZero ((CX 0).couple.Cycles s) :=
  (CX 0).couple.exitingRE (FiniteTarget.exiting (topX 0)) s
theorem independent : (CX 0).couple.Strong (originalTarget.F (CX 0).couple) :=
  FiniteTarget.direct PX bottomX (topX 0)
theorem residual : (CY 0).couple.Strong (residualTarget.F (CY 0).couple) :=
  FiniteTarget.direct PY bottomY (topY 0)
theorem sourceStrong : {goal} :=
  ⟨FiniteTarget.transfer PX bottomX reduction (topY 0),graded (topX 0) degrees originalTarget⟩
theorem checkedStatement : {goal} := sourceStrong
end {ns}
"""
    if not n:
        text=text.replace("FiniteTarget.exiting (topX 0)","FiniteTarget.exiting (u:=1) (topX 0)").replace("FiniteTarget.direct PX","FiniteTarget.direct (u:=1) PX").replace(
            "graded (topX 0)","graded (u:=1) (topX 0)")
    if not sc.flatten(cert["root"]["reduced"],"weights"):
        text=text.replace("FiniteTarget.direct PY","FiniteTarget.direct (u:=1) PY").replace(
            "FiniteTarget.transfer PX","FiniteTarget.transfer (t:=1) PX")
    return text,ns+".sourceStrong",goal,sc.MODULES+("FiniteFilteredTarget",)



def inverse_proof(x,cert,ctx):
    text,_,_,names=finite(x,cert,ctx)
    ns="RE2.Compression.Submitted"
    text="import FiniteLimit\n"+text.split("end "+ns)[0]
    dims=list(map(len,x["weights"]))
    n=sum(dims)
    total="(CX 0).couple.Strong (inverseTarget.F (CX 0).couple)"
    text+="\ndef inverseTarget := FiniteTarget.inverse (C:=CX 0) "+("(u:=1) " if not n else "")+"(topX 0)\n"
    lemma="FiniteTarget.limit_iff (C:=CX 0) "+("(u:=1) " if not n else "")+"(topX 0) PX bottomX"
    forms=ctx["forms"]
    if ctx["acyclic"]:
        h=[[0]*n for _ in range(n)]
        pos=0
        for j,f in enumerate(forms):
            if f:
                for i,row in enumerate(f["v"]):
                    for k in range(dims[j+1]):
                        h[pos+i][pos+dims[j]+k]=sum(int(row[l])*int(f["u"][l][k]) for l in range(f["rank"]))
            pos+=dims[j]
        text+=sc.values("fill",h,"X","X",n)
        goal=total
        text+=f"""
theorem inverseDecision : {goal} := by
  apply ({lemma}).mpr
  intro x hx
  refine ⟨fill x, ?_⟩
  simp only [CX,dX,X,fill,pairEq,a_zero,b_zero] at hx ⊢ <;>
    (repeat' apply And.intro) <;> (first | rfl | trivial | omega)
"""
    else:
        z=None
        for i,width in enumerate(dims):
            prev=forms[i-1] if i else None
            nxt=forms[i] if i<len(forms) else None
            for j in range((nxt or {}).get("rank",0),width):
                col=[int(r[j]) for r in nxt["v"]] if nxt else [int(k==j) for k in range(width)]
                image=[sum(int(a)*b for a,b in zip(row,col)) for row in prev["u"]] if prev else col
                diag=list(map(int,prev["diagonal"])) if prev else []
                if any(t%diag[k] if k<len(diag) else t for k,t in enumerate(image)):
                    z=[0]*sum(dims[:i])+col+[0]*sum(dims[i+1:])
                    break
            if z is not None:
                break
        if z is None:
            raise ValueError("no nonboundary cycle")
        goal="¬ "+total
        text+=f"""
def detected : X := {sc.pair(list(map(sc.num,z)))}
theorem inverseDecision : {goal} := by
  intro h
  obtain ⟨y,e⟩ := ({lemma}).mp h detected (by rfl)
  simp only [CX,dX,X,detected,pairEq] at e
  omega
"""
    text+=f"theorem inverseType : {goal} := inverseDecision\nend {ns}\n"
    return text,ns+".inverseDecision",goal,names+("FiniteLimit",)



def render(req,candidate,ctx):
    x=req["objects"][req["subject"]]["source"]
    cert=candidate["nodes"][0]["evidence"]
    if x["kind"]=="integral_schur":
        return inverse_proof(x,cert,ctx) if "acyclic" in ctx else finite(x,cert,ctx)
    return causal_source(x,cert,ctx,req["objects"][req["subject"]]["target"]=="limit")


@functools.lru_cache(maxsize=2)
def compiled(compiler,compiler_sha,sources,instance):
    deps=sc._dependencies(compiler,compiler_sha,sources)
    with tempfile.TemporaryDirectory() as folder:
        work=Path(folder)
        reports={}
        for name,data,report in deps:
            (work/(name+".olean")).write_bytes(data)
            reports[name]=report
        reports["Submitted"]=sc.audit(compiler,work,"Submitted",instance)
    return tuple((k,n,t,tuple(a)) for k,(n,t,a) in reports.items())


def certify(req,candidate,ctx,lean,expected=None):
    text,declaration,goal,names=render(req,candidate,ctx)
    if expected is not None and (type(expected)!=dict or expected.get("declaration")!=declaration):
        raise ValueError("wrong source declaration")
    compiler=formal._compiler(lean)
    sources=tuple((name,(formal.ROOT/(name+".lean")).read_bytes()) for name in names)
    pins={name:sha256(data).hexdigest() for name,data in sources}
    if any(v!=PINS[k] for k,v in pins.items()):
        raise ValueError("unqualified theorem sources")
    result=compiled(compiler,sha256(Path(compiler).read_bytes()).digest(),sources,text)
    return dict(format="encabulator/source-convergence-lean-v1",declaration=declaration,
                statement=goal,request_sha256=formal._digest(req),candidate_sha256=formal._digest(candidate),
                source_sha256=formal._digest(req["objects"][req["subject"]]["source"]),
                modules=pins,compiler=dict(version=formal.VERSION,commit=formal.COMMIT),
                generator_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                proof_sha256=sha256(text.encode()).hexdigest(),
                checked={k:dict(declarations=n,theorems=t,axioms=list(a)) for k,n,t,a in result})


ASSEMBLY=causal.MODULES+("FiniteFilteredTarget","CausalTarget","CausalSupport","CausalAssembly")


def causal_source(x,cert,ctx,inverse=False):
    """Use the verified causal block decoder. The instance must prove the
    delayed law on streams. Evidence from a finite prefix is never imported.
    """
    p,w,h=map(sum,zip(*x["cells"]))
    data=cert["witness"]
    basis=""
    selection=data.get("selected")
    if p==0:
        if isinstance(selection,list):
            rows,cols=[selection[0]],[selection[1]]
        elif isinstance(selection,dict):
            rows,cols=selection["rows"],selection["columns"]
        else:
            raise NotImplementedError("no pivot")
        p=len(rows)
        if rows!=list(range(p)) or cols!=rows:
            def order(pick,size):
                if isinstance(selection,list):
                    axis=list(range(size))
                    axis[0],axis[pick[0]]=pick[0],axis[0]
                    return axis
                return pick+[i for i in range(size) if i not in pick]
            r,c=order(rows,h),order(cols,w)
            orig=[[[int(a) for a in row] for row in band] for band in x["bands"]]
            moved=[[[band[i][j] for j in c] for i in r] for band in orig]
            # The generated stream coordinates are indexed by the original axes
            # in this order. Check recovery of every original band in the kernel.
            basis=f"""
def restore (band : List (List Int)) :=
  ({[r.index(i) for i in range(h)]} : List Nat).map (fun i =>
    ({[c.index(j) for j in range(w)]} : List Nat).map (fun j =>
       ((band[i]?).getD [])[j]?.getD 0))
theorem originalCoordinates :
    ({moved} : List (List (List Int))).map restore = {orig} := by decide
"""
            x=dict(x,bands=[[[str(i) for i in row] for row in b] for b in moved])
        w,h=w-p,h-p
    multi=w!=1 or h!=1
    if "shears" in data or (multi and (inverse or x["assembly"]=="direct_sum" or not h or not w)):
        raise NotImplementedError("residual presentation")
    projected="projection" in data
    t=cert["conclusion"]["projected_target" if projected else "convergence"]
    k=t["delay"]
    val=int(data["projection"]["residual"][k][0][0]) if projected else int(data["numerator"][k][0][0])*int(data["det"][0])
    rows=[[int(t)*int(data["det"][0]) for t in r] for r in data["numerator"][k]] if multi else []
    bands=x["bands"]
    ns="RE2.Compression.CausalInstance"
    raw=causal.render(dict(x,cells=[[p,w,h]],assembly="product",objective="compression"),
                      dict(nodes=[dict(evidence=data)]))
    text="import CausalAssembly\n"+raw.split("end "+ns)[0]+basis
    defs=",".join(f"c{key}{j},{key}{j}" for key in "abgf" for j in range(len(bands)))
    text+="""
open RE2.Compression.CausalAssembly RE2.Compression.CausalTarget RE2.Compression.CausalSupport
open RE2.Compression.FiniteTarget
"""
    if x["assembly"]=="direct_sum":
        text=text.split("def reduction :=")[0]+"open CausalAssembly CausalSupport FiniteTarget\n"
        return direct_sum(text,ns,p,bands,val,k,projected,defs)
    # For C = L A at every band, use the inverse identity at the
    # requested index. This witness applies to the whole polynomial.
    inv=[[int(i)*int(data["det"][0]) for i in r] for r in data["adj"][0]]
    def product(a,b):
        return [[sum(int(i)*int(j) for i,j in zip(r,c,strict=True))
                 for c in zip(*b,strict=True)] for r in a]
    left=product([r[:p] for r in bands[0][p:]],inv)
    if k>=len(bands) or any(product(left,[r[:p] for r in b[:p]])!=
                             [list(map(int,r[:p])) for r in b[p:]] for b in bands):
        raise NotImplementedError("causal division")
    simp=f"inputs,outputs,direct,tailA,pivot,word_step,word_head,CausalAssembly.single,plus,{defs},X,Y,Z,pairEq,a_zero,b_zero"
    def proof(head):
        base="intro x n hn" if head else "intro x n"
        if head and k==0:
            return base+"\n    omega"
        index="n" if head or k==0 else f"(n+{k})"
        equation=f"""have e : (word (pivot.a :: tailA)).f y {index} = (word inputs).f x {index} :=
      congrFun ((invert pivot tailA).right ((word inputs).f x)) {index}"""
        result="0" if head else ("matrixM (x n)" if multi else f"{sc.num(val)} * x n")
        tactic=f"simp only [{simp}] at e ⊢ <;> (repeat' apply And.intro) <;> (first | rfl | omega | simp only [Nat.add_assoc,Nat.reduceAdd,Nat.zero_add,Nat.add_zero] at e ⊢ <;> omega)"
        base+=f"""
    let y := (invert pivot tailA).u.f ((word inputs).f x)
    {equation}
    change (word direct).f x {index} - (word outputs).f y {index} = {result}
    """
        def split(count,indent):
            if count==0:
                return "omega" if head else tactic
            return ("cases n with\n"+indent+"| zero => "+tactic+"\n"+indent+
                    "| succ n => "+split(count-1,indent+"  "))
        return base+split(k if head else len(bands)-1-k,"    ")
    if multi:
        simp+=",a_sub,b_sub,matrixM"
        text+=sc.values("matrixM",rows,"Y","Z",w)
        text+=sc.values("projectK",ctx["kernel"],"Y","Y",w)
        linear=sc.equation(["Z","matrixM"],h)
        coeff=f"def coeff : Coeff Y Z := ⟨matrixM,⟨rfl,fun x y => {linear}⟩⟩"
    else:
        coeff=f"def coeff : Coeff Int Int := ⟨fun x => {sc.num(val)}*x,⟨rfl,by intro x y; dsimp; omega⟩⟩"
    text+=f"""
def source := Blocks.source (invert pivot tailA) (word inputs) (word outputs) (word direct)
def residual := Blocks.schur (invert pivot tailA) (word inputs) (word outputs) (word direct)
{coeff}
theorem delayed : Delayed residual coeff {k} := by
  constructor
  · {proof(True)}
  · {proof(False)}
"""
    if multi:
        text+=f"""
def projection : KernelProjection coeff where
  p := ⟨projectK, ⟨rfl,fun x y => {sc.equation(["projectK"],w)}⟩⟩
  maps x := {sc.equation(["Z","coeff","matrixM","projectK"],h)}
  fixes x h := by
    simp only [coeff,matrixM,projectK,Y,Z,pairEq,a_zero,b_zero] at h ⊢
    <;> (repeat' apply And.intro) <;> (first | rfl | trivial | omega)
"""
    elif val:
        text+=f"""
def projection : KernelProjection coeff where
  p := ⟨fun _ => 0,⟨rfl,fun _ _ => rfl⟩⟩
  maps _ := rfl
  fixes x h := by change {sc.num(val)}*x = 0 at h; change 0 = x; omega
"""
    else:
        text+="""
def projection : KernelProjection coeff where
  p := ⟨fun x => x,⟨rfl,fun _ _ => rfl⟩⟩
  maps x := by change 0*x = 0; omega
  fixes _ _ := rfl
"""
    goal="source.couple.Strong ((CausalTarget.colimit delayed projection).F (twoTerm residual).couple)"
    term="CausalTarget.strong_source reduction delayed projection"
    name="sourceStrong"
    modules=ASSEMBLY
    if inverse:
        modules+=("ZeroThreadLimit",)
        text="import ZeroThreadLimit\n"+text
        goal="source.couple.Strong ((ZeroThread.target reduction delayed).F source.couple)"
        lemma="(ZeroThread.test reduction delayed projection)"
        if k>0 or abs(val)!=1:
            name="sourceRefutation"
            goal="¬ "+goal
            witness=("ZeroThread.head (by decide)" if k>0 else
                     f"ZeroThread.quotient 1 (by intro x; change {sc.num(val)} * x ≠ 1; omega)")
            term=f"fun h => ({witness}) ({lemma}.mp h)"
        else:
            term=f"{lemma}.mpr (ZeroThread.unit (by intro x; change {sc.num(val)}*x = 0 → x = 0; omega) (by intro y; exact ⟨{sc.num(val)} * y, by change {sc.num(val)} * ({sc.num(val)} * y) = y; omega⟩))"
    if x["assembly"]=="completion":
        goal="("+goal+")"
        term="("+term+")"
        goal+=" ∧ PrefixCompletion X ∧ PrefixCompletion Y ∧ PrefixCompletion Z"
        term=f"⟨{term},completion X,completion Y,completion Z⟩"
    text+=f"""theorem {name} : {goal} := {term}
theorem checkedStatement : {goal} := {name}
end {ns}
"""
    return text,ns+"."+name,goal,modules


def direct_sum(text,ns,p,bands,val,k,projected,defs):
    if p!=1 or k!=1 or len(bands)!=2 or (not projected and int(bands[1][0][0])):
        raise NotImplementedError("finite support pivot")
    if any(b[0][0]!=b[1][0] for b in bands) or bands[0][0][1]!=bands[0][1][1]:
        raise NotImplementedError("source readout")
    simp=f"inputs,outputs,direct,tailA,pivot,word_step,word_head,CausalAssembly.single,plus,{defs},cinv0,inv0,X,Y,Z,R,emptyWord"
    if projected:
        text+="""
abbrev R := Direct Int
theorem emptyWord (x : Nat → Int) (n : Nat) : (word ([] : List (Coeff Int Int))).f x n = 0 := rfl
def operator : Op (Pair R R) (Pair R R) :=
  (((polynomial (pivot.a :: tailA)).comp (Op.fst _ _)).add
    ((polynomial inputs).comp (Op.snd _ _))).pair
    (((polynomial outputs).comp (Op.fst _ _)).add ((polynomial direct).comp (Op.snd _ _)))
def source := twoTerm operator
"""
        first="pivot.a :: tailA"
    else:
        text+="""
abbrev R := Direct Int
theorem emptyWord (x : Nat → Int) (n : Nat) : (word ([] : List (Coeff Int Int))).f x n = 0 := rfl
def source := Blocks.source (CausalAssembly.unit pivot) (polynomial inputs)
    (polynomial outputs) (polynomial direct)
def residual := Blocks.schur (CausalAssembly.unit pivot) (polynomial inputs)
    (polynomial outputs) (polynomial direct)
def sumReduction : FilteredContraction source (twoTerm residual) :=
  Blocks.contract _ _ _ _
"""
        first="[pivot.a]"
    if abs(val)==1:
        if projected:
            raise NotImplementedError("zero projected cokernel")
        name="sourceStrong"
        goal="source.couple.Strong (source.couple.Filtration (sumReduction.iso.symm.target (.colimit receiving)))"
        text+=f"""
theorem delayed : UnitDelay residual {sc.num(val)} := by
  refine ⟨by omega,?_,?_⟩
  · intro x
    change (word direct).f x.val 0 - (word outputs).f ((word [pivot.u]).f ((word inputs).f x.val)) 0 = 0
    simp only [{simp}] <;> omega
  · intro x n
    change (word direct).f x.val (n+1) - (word outputs).f ((word [pivot.u]).f ((word inputs).f x.val)) (n+1) = _
    simp only [{simp}] <;> omega
def receiving := FiniteTarget.colimit (projector delayed) (low (f:=residual))
theorem sourceStrong : {goal} := by
  obtain ⟨cond,re,w⟩ := vanish _ (transient delayed)
  rw [sumReduction.iso.symm.filtration]
  exact sumReduction.iso.symm.transferStrong (.colimit receiving) cond re w
"""
    else:
        name="sourceRefutation"
        goal="∀ (T : Type) [Group T] (G : source.couple.Colimit T), ¬ source.couple.Strong (G.F source.couple)"
        text+=f"""
def witness : Escape source where
  low _ := ⟨⟨fun _ h => by omega,fun _ h => by omega⟩,
    fun _ h => by omega,fun _ h => by omega⟩
  q n := ⟨0,0,segment 1 n⟩
  cycles _ := source.linear.1
  next n := by
    refine ⟨at_sub (at_zero _) (at_zero _),at_sub (at_zero _) (at_zero _),?_⟩
    intro i hi
    change (if i < n then (1:Int) else 0) - (if i < n+1 then (1:Int) else 0) = 0
    omega
  readout n x := x.b.b.val n - x.b.a.val n
  sub n x y := by
    change (x.b.b.val n-y.b.b.val n)-(x.b.a.val n-y.b.a.val n) = _
    simp only [X,Y,Z,R]
    omega
  finite x := by
    obtain ⟨i,hi⟩ := x.b.a.ok.1
    obtain ⟨j,hj⟩ := x.b.b.ok.1
    exact ⟨i+j,by rw [hi _ (by omega),hj _ (by omega)]; rfl⟩
  deep n x hx := by rw [hx.2.1 n (by omega),hx.2.2 n (by omega)]; rfl
  seen n := by
    change (if n < n+1 then (1:Int) else 0) - 0 = 1
    omega
  boundary n x := by
    change ((word outputs).f x.a.a.val n - (0 - (word direct).f x.a.b.val n)) -
      ((word ({first})).f x.a.a.val n - (0 - (word inputs).f x.a.b.val n)) ≠ 1
    cases n <;> simp only [{simp}] <;> omega

theorem sourceRefutation : {goal} :=
  fun _ _ _ h => incomplete witness _ h.complete
"""
    text+=f"theorem checkedStatement : {goal} := {name}\nend {ns}\n"
    return text,ns+"."+name,goal,ASSEMBLY
