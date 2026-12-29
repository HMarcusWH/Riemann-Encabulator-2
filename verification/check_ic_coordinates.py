"""Independent arithmetic and Lean certificates for finite coordinates.
The higher comparison is always left unproved. No imported goal text is evaluated.
"""
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import permutations
from pathlib import Path
import tempfile

spec=importlib.util.spec_from_file_location("_coordinates",Path(__file__).with_name("check_solver_homological.py"))
al=importlib.util.module_from_spec(spec)
spec.loader.exec_module(al)
need=al.need
FORMATS={
    "grothendieck_smith":("abelian_presentation","smith_coordinates"),
    "higher_interface":("split_Q","flag_only"),
    "symbol_derivation":("milnor_Q","relation_or_residue"),
    "field_classes":("split_Q","elementary_reduction"),
}


def validate(s):
    al.keys(s,"kind category goal comparison")
    g=s["goal"]
    need(type(g) is dict and g.get("method") in FORMATS)
    method=g["method"]
    cat,comparison=FORMATS[method]
    if method=="field_classes":
        if g["degree"]==0:
            comparison="dimension"
            need(len(g["shape"])==3 and all(al.index(i,4,1) for i in g["shape"]))
        else:
            need(1<=len(g["matrix"])<=4)
    elif method=="higher_interface":
        need(2<=len(g["dimensions"])<=4 and all(al.index(i,4,1) for i in g["dimensions"]))
    elif method=="symbol_derivation":
        need(1<=len(g["symbols"])<=8 and len(g["steps"])<=8)
    else:
        need(1<=len(g["generators"])<=5 and 1<=len(g["relations"])<=5)
    need(s["kind"]=="k_calculation" and s["category"]==cat and s["comparison"]==comparison)


def check(s,certificate):
    validate(s)
    al.keys(certificate,"conclusion witness")
    w,r=certificate["witness"],certificate["conclusion"]
    al.keys(w,"proof route scope")
    al.keys(r,"calculation status higher_comparison")
    need(r["status"]=="certified" and r["higher_comparison"] is False)
    al.check(s["goal"],dict(**w,conclusion=r["calculation"]))
    return r


def num(x):
    x=Q(x)
    return f"(({x.numerator} : Rat) / {x.denominator})" if x.denominator!=1 else f"({x.numerator} : Rat)"


def rows(columns):
    return [list(row) for row in zip(*columns,strict=True)]


def product(a,b):
    return [["("+" + ".join(f"{u} * {v}" for u,v in zip(row,col,strict=True))+")"
             for col in rows(b)] for row in a]


def matrix(a):
    return "["+",".join("["+",".join(r)+"]" for r in a)+"]"


def mat(a):
    return [[num(x) for x in row] for row in rows(a)]


def unit(n):
    return [[num(int(i==j)) for j in range(n)] for i in range(n)]


def equal(a,b):
    return f"{matrix(a)} = {matrix(b)}"


def det(a):
    n=len(a)
    out=[]
    for perm in permutations(range(n)):
        sign=sum(x>y for i,x in enumerate(perm) for y in perm[i+1:])%2
        out.append(("-1 * " if sign else "")+" * ".join(a[i][j] for i,j in enumerate(perm)))
    return "("+" + ".join(out)+")"


def smith(g,p):
    def ints(row):
        return [f"({int(x)} : Int)" for x in row]
    n,m=len(g["generators"]),len(g["relations"])
    a=list(map(ints,rows(g["relations"])))
    u,ui,v,vi=(list(map(ints,p[key])) for key in ("u","u_inverse","v","v_inverse"))
    for t,inv,r in ((u,ui,n),(v,vi,m)):
        yield equal(product(t,inv),[ints([i==j for j in range(r)]) for i in range(r)])
    diag=p["diagonal"]
    d=[ints([diag[i] if i==j and i<len(diag) else 0 for j in range(m)]) for i in range(n)]
    yield equal(product(product(u,a),v),d)
    for k in diag:
        yield f"(0:Int) < {int(k)}"
    for a,b in zip(diag,diag[1:]):
        yield f"({int(b)}:Int) % {int(a)} = 0"


def field(g,p,r):
    if g["degree"]==0:
        i,q,section=map(mat,(g["inclusion"],g["projection"],p["section"]))
        u,n,w=g["shape"]
        yield f"({n}:Nat) = {u}+{w}"
        yield equal(product(q,i),[[num(0)]*u for _ in range(w)])
        yield equal(product(q,section),unit(w))
        yield det(mat(p["line_basis"]))+" ≠ 0"
    else:
        n=len(g["matrix"])
        a=mat(g["matrix"])
        yield equal(product(a,mat(p["inverse"])),unit(n))
        yield det(a)+" = "+num(r["determinant"])
        yield "steps.foldl addRow original = normal"


def changes(g,p,r):
    n=len(g["matrix"])
    ops="["+",".join(f"({i},{j},{num(x)})" for i,j,x in p["transvections"])+"]"
    normal=unit(n)
    normal[0][0]=num(r["determinant"])
    return f"""
abbrev Matrix := List (List Rat)
abbrev Step := Nat × Nat × Rat
def addRow (a : Matrix) (z : Step) : Matrix :=
  let (i,j,t) := z
  if i<a.length ∧ j<a.length ∧ i≠j then
    a.set i (List.zipWith (fun x y => x+t*y) (a[i]?.getD []) (a[j]?.getD []))
  else a
def original : Matrix := {matrix(mat(g["matrix"]))}
def normal : Matrix := {matrix(normal)}
def steps : List Step := {ops}
def Elementary (x y : Matrix) := ∃ z, y = addRow x z
theorem reduction : Stable Elementary original normal := by
  have e : steps.foldl addRow original = normal := by decide +kernel
  rw [← e]
  exact word_stable addRow (fun _ z => ⟨z,rfl⟩) original steps
"""


def flag(g,p):
    yield f"2 * ({g['weight']}:Int) - ({g['motivic_degree']}) = {g['k_degree']}"
    dims=g["dimensions"]
    for a in p["flag_bases"]:
        yield det(mat(a))+" ≠ 0"
    for item in p["composites"]:
        i,j=item["from"],item["to"]
        yield equal(product(mat(item["map"]),mat(p["flag_bases"][i])),mat(p["flag_bases"][j][:dims[i]]))
    d=[0]+dims
    for i,x in enumerate(d):
        for j,y in enumerate(d[i:],i):
            for z in d[j:]:
                yield f"({x}:Nat) ≤ {y} ∧ {y} ≤ {z} ∧ {z}-{x} = ({y}-{x})+({z}-{y})"


def symbols(g,p,r):
    prime=g["prime"]
    terms={}
    def add(a,b,m):
        terms.setdefault((a,b),[]).append(str(m))
    def unit_data(z,v):
        q=z/(Q(prime)**v)
        assert q.numerator%prime and q.denominator%prime
        return q, q.numerator*pow(q.denominator,-1,prime)%prime
    parts=[]
    for (m,x,y),(i,j,t) in zip(g["symbols"],p["valuations"],strict=True):
        add(Q(x),Q(y),m)
        (a,u),(b,v)=unit_data(Q(x),i),unit_data(Q(y),j)
        for z,order,q,res in ((x,i,a,u),(y,j,b,v)):
            yield f"{num(z)} * ({prime}:Rat)^{max(-order,0)} = {num(q)} * ({prime}:Rat)^{max(order,0)}"
            yield f"(({q.numerator}:Int) - {res}*{q.denominator}) % {prime} = 0 ∧ ({res}:Nat)>0 ∧ ({res}:Nat)<{prime} ∧ ({q.denominator}:Int)%{prime} ≠ 0"
        sign=(-1)**((i*j)%2)
        yield (f"(({sign}:Int)*{u}^{max(j,0)}*{v}^{max(-i,0)} - "
               f"{t}*{u}^{max(-j,0)}*{v}^{max(i,0)}) % {prime} = 0")
        parts.append((m,t))
    pos=" * ".join(f"({t}:Int)^{m}" for m,t in parts if m>0) or "(1:Int)"
    neg=" * ".join(f"({t}:Int)^{-m}" for m,t in parts if m<0) or "(1:Int)"
    yield f"({pos} - {r['tame']} * {neg}) % {prime} = 0"
    if not r["zero"]:
        yield f"({r['tame']}:Nat) ≠ 1"
        return
    for rule,m,x,*args in g["steps"]:
        x=Q(x)
        if rule=="steinberg":
            yield f"{num(x)} + {num(1-x)} = 1 ∧ {num(x)} ≠ 1 ∧ {num(x)} ≠ 0"
            add(x,1-x,-m)
        else:
            y,z=map(Q,args)
            yield f"{num(x)} * {num(y)} = {num(x*y)} ∧ {num(x*y)} ≠ 0 ∧ {num(z)} ≠ 0"
            for a,k in ((x,m),(y,m),(x*y,-m)):
                add(a,z,k) if rule=="left" else add(z,a,k)
    for values in terms.values():
        yield "(0:Int) + " + " + ".join(f"({x})" for x in values)+" = 0"


def render(g,p,r):
    stem="import KCoordinates\nnamespace RE2.CoordinateInstance\nopen RE2.KCoordinates\nset_option maxHeartbeats 8000000\nset_option maxRecDepth 8192\n"
    if g["kind"]=="k.field":
        if g["degree"]==1:
            stem+=changes(g,p,r)
        laws=field(g,p,r)
    elif g["kind"]=="k.presentation":
        laws=smith(g,p)
    elif g["kind"]=="k.milnor":
        laws=symbols(g,p,r)
    else:
        laws=flag(g,p)
    laws=list(laws)
    statement=" ∧\n  ".join("("+law+")" for law in laws)
    proof="⟨"+", ".join("by decide +kernel" for _ in laws)+"⟩"
    return stem+"theorem verify : "+statement+" := "+proof+"\nend RE2.CoordinateInstance\n",statement


def certify(s,candidate,lean,load,digest):
    sc=load("check_composition_schur")
    compiler=sc.formal._compiler(lean)
    path=Path(__file__).resolve().parents[1]/"companions/solver/lean/KCoordinates.lean"
    source=path.read_bytes()
    if sha256(source).hexdigest()!=al.LEAN_SOURCES["KCoordinates"]:
        raise ValueError("unqualified K-coordinate source")
    # The audit prints dependencies for all declarations in one pass.
    code="\n".join(line for line in source.decode().splitlines() if not line.startswith("#print axioms"))
    modules=sc._dependencies(compiler,sha256(Path(compiler).read_bytes()).digest(),(("KCoordinates",code.encode()),))
    _,obj,base=modules[0]
    nodes=candidate["nodes"]
    text,statement=render(s["goal"],nodes[1]["evidence"]["proof"],nodes[2]["evidence"]["calculation"])
    with tempfile.TemporaryDirectory() as work:
        (Path(work)/"KCoordinates.olean").write_bytes(obj)
        result=sc.audit(compiler,Path(work),"Submitted",text)
    return dict(format="encabulator/coordinate-lean-v1",declaration="RE2.CoordinateInstance.verify",
                compiler=dict(version=sc.formal.VERSION,commit=sc.formal.COMMIT),
                source_sha256=digest(s),candidate_sha256=digest(candidate),statement=statement,
                modules=dict(KCoordinates=al.LEAN_SOURCES["KCoordinates"]),
                checked={k:dict(declarations=n,theorems=t,axioms=list(a))
                         for k,(n,t,a) in (("KCoordinates",base),("Submitted",result))},
                proof_sha256=sha256(text.encode()).hexdigest())
