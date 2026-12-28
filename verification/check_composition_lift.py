"""Independent presentation compiler and exact simultaneous image verifier."""
from hashlib import sha256
from pathlib import Path
from math import gcd
import re
import tempfile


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



def compile_system(s):
    need(s["ring"] in ("Z","Q"),"coefficient ring")
    basis,rows={"joint_tensor_lift":tensor,"tower_section":tower,"k0_comparison":classes}[s["kind"]](s)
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
    need(raw(claim)==raw(proofs["root"]),"changed lift conclusion")
    return claim,ok


def render(s,proofs):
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


def certify(s,proofs,lean,load,digest,expected=None):
    sc=load("check_composition_schur")
    text,goal=render(s,proofs)
    declaration="RE2.Simultaneous.decision"
    if expected is not None:
        need(expected.get("declaration")==declaration and expected.get("statement")==goal,"changed statement")
    compiler=sc.formal._compiler(lean)
    with tempfile.TemporaryDirectory() as work:
        n,t,a=sc.audit(compiler,Path(work),"Submitted",text)
    return dict(format="encabulator/simultaneous-lean-v1",source_sha256=digest(s),system_sha256=digest(proofs["system"]),
                compiler=dict(version=sc.formal.VERSION,commit=sc.formal.COMMIT),
                generator_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                declaration=declaration,statement=goal,proof_sha256=sha256(text.encode()).hexdigest(),
                checked=dict(declarations=n,theorems=t,axioms=list(a)))
