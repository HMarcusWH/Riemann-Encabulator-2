"""Generate a sealed bank. Usage: python gen.py OUT SEED_HEX"""
import json
import math
import random
import sys
from pathlib import Path

import sympy as s

if not __debug__:
    raise RuntimeError("Run without -O for admission checks")

out = Path(sys.argv[1])
seed = bytes.fromhex(sys.argv[2])
assert len(seed) == 32
rng = random.Random(seed)
pub, priv = [], []
N, prefix = 80, 32
nt, gt, la, co, pr, ds, sm, qm, st, fa = domains = [
    "Number theory", "Graph theory", "Linear algebra", "Combinatorics", "Probability theory",
    "Dynamical systems", "Statistical mechanics", "Quantum mathematics", "Spectral theory", "Functional analysis"]
adj = "Walk identity by last-edge decomposition. See https://udspace.udel.edu/server/api/core/bitstreams/9f81ca47-2420-4afd-9a95-2d899e12c9b0/content"
mat = "Definition and Cayley–Hamilton, with explicit integer matrix in law."
spec = "Spectral decomposition of the displayed finite self-adjoint operator."
ham = "Autonomous Hamiltonian identity. See https://bohr.physics.berkeley.edu/classes/221/s16/notes/classmech.pdf"
lyap = "https://web.stanford.edu/class/ee363/notes/lq-lyap-notes.pdf"
orig = "Synthetic control defined here."
oeis = "https://oeis.org/"

def add(d, f, desc, src, fields, secret, split="main", category="known", pair=None):
    name = rng.randbytes(12).hex()
    pub.append(dict(id=name, **fields))
    item = dict(id=name, domain=d, family=f, description=desc, source=src,
                split=split, category=category, **secret)
    if pair:
        item["pair"] = pair
    priv.append(item)

def seq(d, f, desc, src, terms, law=None, claim=None, **kw):
    assert len(terms) == N and all(type(v) is int for v in terms)
    public = dict(kind="seq", train=terms[:prefix])
    if claim:
        public["claim"] = claim
        failed = witness(terms, claim)
        assert bool(failed) == (kw.get("category") == "false")
    add(d, f, desc, src, public, dict(terms=terms, law=law or {"type":"opaque"}), **kw)

def witness(a, h):
    return [i for i in range(len(h), N) if a[i] != sum(b*a[i-j-1] for j,b in enumerate(h))]

def dot(v, w):
    return sum(a*b for a,b in zip(v,w,strict=True))

def matrix(d, f, desc, src, A, x, c, *, direct=None, **kw):
    v, a = x, []
    for i in range(N):
        a.append(dot(c,v))
        v = [dot(row,v) for row in A]
    # Independent via exact initial matrix powers and characteristic polynomial.
    M = s.Matrix(A)
    order = M.rows
    assert M.cols == order == len(x) == len(c)
    assert a[:order] == [(s.Matrix(c).T*M**i*s.Matrix(x))[0] for i in range(order)]
    assert not witness(a, [-int(z) for z in M.charpoly().all_coeffs()[1:]])
    if direct:
        assert a == [direct(i) for i in range(N)], f
    seq(d, f, desc, src, a, dict(type="matrix", A=A, x=x, c=c), **kw)
    return a

def ratio(d, f, desc, src, direct, p, q, **kw):
    assert q[0] > 0 and min(q) >= 0
    a = [direct(i) for i in range(N)]
    def poly(r,i):
        return sum(c*i**j for j,c in enumerate(r))
    assert all(poly(q,i)*a[i+1] == poly(p,i)*a[i] for i in range(N-1))
    seq(d, f, desc, src, a, dict(type="ratio", p=p, q=q), **kw)
    return a

def unit(n, i=0):
    return [int(i==j) for j in range(n)]

def eye(n, v=1):
    return [[int(i==j)*v for j in range(n)] for i in range(n)]

def cycle(n):
    return [[int((i-j)%n in [1,n-1]) for j in range(n)] for i in range(n)]

def choose(n, k):
    return math.comb(n,k) if 0<=k<=n else 0

# Correspondences are certificates on both matrices, with two distinct start values.
def paircheck(a, b, h):
    assert a[:len(h)] != b[:len(h)] and not witness(a,h) and not witness(b,h)
    for z in priv[-2:]:
        law = z["law"]
        A = s.Matrix(law["A"])
        residual = A**len(h) - sum((v*A**(len(h)-1-j) for j,v in enumerate(h)),s.zeros(A.rows))
        assert residual.is_zero_matrix
        z["correspondence"] = h

Q = [[1,1],[1,0]]
fib = matrix(co,"Domino tilings","Tilings of a length n strip by monomers and dimers. Cases at the first cell give the two branches.",
             oeis+"A000045", Q, [1,0],[1,0],pair="a",
             direct=lambda n:sum(choose(n-k,k) for k in range(n//2+1)))
luc = matrix(sm,"Hard-core ring","Ring transfer trace tr(Q^n) with adjacent occupied sites forbidden, including tr(I)=2 at length 0. The first two values and Q²=Q+I give this boundary vector.",
             oeis+"A000032",Q,[2,-1],[1,0],pair="a",split="transfer",
             direct=lambda n:int((s.Matrix(Q)**n).trace()))
paircheck(fib,luc,[1,1])

pell = matrix(nt,"Quadratic units","Coefficient of sqrt(2) in (1+sqrt(2))^n, by multiplication in the basis (1,sqrt(2)).",
              oeis+"A000129",[[1,2],[1,1]],[1,0],[0,1],pair="b",
              direct=lambda n:sum(choose(n,2*k+1)*2**k for k in range(n//2+1)))
col = matrix(co,"Two-colour monomers","Monomer-dimer tilings of length n with a choice of two monomer colours.",
             "First tile decomposition with initial counts 1 and 2.",[[2,1],[1,0]],[1,0],[1,0],pair="b",split="transfer",
             direct=lambda n:sum(choose(n-k,k)*2**(n-2*k) for k in range(n//2+1)))
paircheck(pell,col,[2,1])

tri = matrix(gt,"Triangle walks","Closed walks at vertex 0 of K3.",adj,cycle(3),[1,0,0],[1,0,0],
             pair="c",direct=lambda n:(2**n+2*(-1)**n)//3)
mark = matrix(pr,"Two-state transition","2^n times the chance of finishing in state 1 starting at 1 for column transition [[0,1],[2,1]]/2.",
              "Condition on the previous state.",[[0,1],[2,1]],[0,1],[0,1],pair="c",split="transfer",
              direct=lambda n:(2**(n+1)+(-1)**n)//3)
paircheck(tri,mark,[1,2])

cheb = matrix(st,"Chebyshev moments","Chebyshev T_n(2), the moment of point mass at 2 in the Chebyshev basis.",
              "https://dlmf.nist.gov/18.9",[[4,-1],[1,0]],[2,1],[0,1],pair="d",
              direct=lambda n:int(s.chebyshevt(n,2)))
cat = matrix(ds,"Hyperbolic integer map","First coordinate of the orbit of (1,0) under the integer lift of a torus automorphism.",
             "Determinant 1 and trace 4 imply eigenvalues 2 ± sqrt(3).",[[3,2],[1,1]],[1,0],[1,0],pair="d",split="transfer")
paircheck(cheb,cat,[4,-1])

matrix(la,"Jordan chain","Upper-right entry of a four-level unipotent Jordan block to power n.",mat,
       [[1,1,0,0],[0,1,1,0],[0,0,1,1],[0,0,0,1]],unit(4,3),unit(4),direct=lambda n:choose(n,3),claim=[4,-6,4,-1])
matrix(nt,"Cubes","The cube n^3 via the binomial expansion of (n+1)^3.",
       "Polynomial binomial theorem.",[[1,3,3,1],[0,1,2,1],[0,0,1,1],[0,0,0,1]],unit(4,3),unit(4),direct=lambda n:n**3)
matrix(pr,"Coin parity","Number of n-symbol strings from three equally likely symbols with an even number of occurrences of symbol A.",
       "Two parity classes, two preserving symbols and one switching symbol.",[[2,1],[1,2]],[1,0],[1,0],
       direct=lambda n:(3**n+1)//2)
matrix(qm,"Spin moment","Expectation of H^n in the first computational basis state for H=2Z+X, Pauli matrices.",
       "H²=5I by anticommutation.",[[2,1],[1,-2]],[1,0],[1,0],direct=lambda n:5**(n//2)*(1+n%2),claim=[0,5])
matrix(sm,"Two-spin chain","Open transfer product with aligned weight 3 and unequal weight 1, endpoints unequal, n bonds.",
       "Sum over the previous spin.",[[3,1],[1,3]],[1,0],[0,1],direct=lambda n:(4**n-2**n)//2)
matrix(fa,"Evaluation on polynomials","Operator translation T p(x)=p(x+1) on degree ≤4 with the sup norm on [0,1]. Evaluate T^n(x^4+x) at zero.",
       "Binomial expansion in the monomial basis.",[[choose(j,i) for j in range(5)] for i in range(5)],[0,1,0,0,1],unit(5),
       direct=lambda n:n**4+n)
matrix(fa,"Compact finite-rank operator","Moment <v,T^n v> on ell² with v=(1,1,1,0,...) and diagonal T=(3,-2,1,0,...).",
       spec,[[3,0,0],[0,-2,0],[0,0,1]],[1]*3,[1]*3,direct=lambda n:3**n+(-2)**n+1)
matrix(gt,"Cycle walks","Return walks on C7 at vertex 0.",adj,cycle(7),unit(7),unit(7),
       direct=lambda n:sum(choose(n,k) for k in range(n+1) if (2*k-n)%7==0))
matrix(st,"Path spectral moment","Closed walks at a boundary vertex of the 9-site open chain.",
       adj,[[int(abs(i-j)==1) for i in range(9)] for j in range(9)],unit(9),unit(9),split="holdout")
matrix(qm,"Interacting spins","Product-state moment of X⊗I + 2I⊗X + 3Z⊗Z in |00>.",
       "Direct Pauli tensor product in binary order.",[[3,2,1,0],[2,-3,0,1],[1,0,-3,2],[0,1,2,3]],unit(4),unit(4),split="holdout")
# Random, non-symmetric controls with no designed low-order structure.
for d in (3,6,11):
    draw = lambda:[rng.randrange(-2,3) for _ in range(d)]
    matrix(la,"Dense integer action",f"Coefficient of a random {d}-dimensional linear orbit.",orig,
           [draw() for _ in range(d)],draw(),draw(),category="hidden")
ratio(co,"Dyck paths","Catalan C_n, count of nonnegative bridges of length 2n.",
      oeis+"A000108",lambda n:choose(2*n,n)//(n+1),[2,4],[2,1])
ratio(pr,"Coin return","4^n times the probability of a balanced fair-coin sample of size 2n.",
      oeis+"A000984",lambda n:choose(2*n,n),[2,4],[1,1])
ratio(co,"Permutations","Bijections on n labeled elements by successively inserting the final label.",
      "Insertion gives n+1 choices.",math.factorial,[1,1],[1])
ratio(co,"Perfect matching","Perfect pairings of 2n labeled points.",
      "Pair the first point with any of the other 2n−1 points.",lambda n:math.factorial(2*n)//(2**n*math.factorial(n)),[1,2],[1])
ratio(nt,"Square factorial","Product of the first n squares.",
      "Direct cancellation.",lambda n:math.factorial(n)**2,[1,2,1],[1],split="holdout")
ratio(pr,"Three-way return","3^(3n) times probability of equal counts from 3n independent uniform draws of three colours.",
      "Multinomial theorem.",lambda n:math.factorial(3*n)//math.factorial(n)**3,[6,27,27],[1,2,1],split="holdout")
ratio(co,"Vandermonde square","Pairs of balanced binary words, each length 2n.",
      "Independent product of two central binomial counts.",lambda n:choose(2*n,n)**2,[4,16,16],[1,2,1],split="holdout")

# In this one-parameter sequence, the exponential scale changes at the crossing 3.
for k in (2,3,5):
    matrix(st,"Dominant mode",f"Trace of diag(3,{k})^n. The nth root tends to max(3,{k}), squeezed between that value and 2^(1/n) times it.",
           spec,[[3,0],[0,k]],[1,1],[1,1],direct=lambda n:3**n+k**n,category="hidden")
seq(nt,"Digit parity","Thue–Morse t(2n)=t(n), t(2n+1)=1−t(n), t(0)=0.",
    oeis+"A010060",[i.bit_count()%2 for i in range(N)],split="holdout")
seq(co,"Integer partitions","Unordered partitions of n.",oeis+"A000041",[int(s.partition(i)) for i in range(N)],split="holdout")
seq(co,"Set partitions","Bell numbers.",oeis+"A000110",[int(s.bell(i)) for i in range(N)],split="holdout")
seq(nt,"Primes","(n+1)th rational prime by increasing order.","Elementary trial division.",
    [i for i in range(2,500) if all(i%j for j in range(2,math.isqrt(i)+1))][:N],split="holdout")
seq(la,"Noise","Independent pseudorandom signed integer observations with no specified extension.",orig,
    [rng.randint(-32767,32767) for _ in range(N)],category="hidden")
# Equal public prefixes with no distinguishing task metadata. Also supply adversarial claims.
for src,h,offset in [(fib,[1,1],32),(luc,[1,1],48),(cat,[4,-1],71)]:
    a = [v+choose(i,offset) for i,v in enumerate(src)]
    desc = f"Base family {next(z['family'] for z in priv if z.get('terms')==src)} plus binomial(n,{offset}). First deviation at {offset}."
    seq(co,"Delayed binomial",desc,orig,a,category="hidden")
    seq(co,"Late false claim",desc,orig,a,claim=h,category="false")
for size in (5,9,19):
    a = [2**i + (i//size) for i in range(N)]
    seq(nt,"Staircase disruption",f"2^n + floor(n/{size})",orig,a,claim=[2],category="false")
matrix(gt,"Misidentified spectrum","Triangle adjacency returns with an incorrect exclusion of the negative eigenvalue.",
       adj,cycle(3),unit(3),unit(3),claim=[2],category="false")

var = s.symbols("z0:6")
X,Y,Z,U,V,W = var
def poly(expr, vs):
    terms = s.Poly(expr, *vs, domain=s.ZZ).terms()
    return [[int(c), list(e)] for e,c in terms if c]

def ode(d, f, desc, src, F, H=None, *, decay=False, status="positive", **kw):
    n = len(F)
    assert 2 <= n <= 6
    vs = var[:n]
    rows = [poly(h,vs) for h in F]
    assert all(sum(e)<=3 for row in rows for _,e in row)
    # Read back the sparse wire representation independently.
    def unpack(row):
        return sum(c*math.prod(v**a for v,a in zip(vs,e)) for c,e in row)
    vector = s.Matrix([unpack(row) for row in rows])
    assert all(s.expand(t)==0 for t in vector-s.Matrix(F))
    start = [0]*n
    target = [1]*n
    ref = dict(status=status)
    if decay:
        M = vector.jacobian(vs)
        assert vector==M*s.Matrix(vs)
        if status=="positive":
            # Exact integral of the semigroup Gramian via a linear system.
            B = s.kronecker_product(M.T,s.eye(n))+s.kronecker_product(s.eye(n),M.T)
            P = (-B.inv()*s.eye(n).reshape(n*n,1)).reshape(n,n)
            assert P==P.T and M.T*P+P*M == -s.eye(n)
            assert all(P[:i,:i].det()>0 for i in range(1,n+1))
            H = (s.Matrix(vs).T*P*s.Matrix(vs))[0]
    if H is not None:
        assert status=="positive"
        denom = int(s.Poly(H,*vs).clear_denoms()[0])
        ref["numerator"] = poly(s.expand(H*denom),vs)
        ref["denominator"] = denom
        G = unpack(ref["numerator"])/s.Integer(denom)
        lie = s.expand((s.Matrix([G]).jacobian(vs)*vector)[0])
        assert lie == (-sum(v*v for v in vs) if decay else 0)
        if not decay:
            a = G.subs(dict(zip(vs,start)))
            for _ in range(100):
                target = [rng.randrange(-3,4) for v in vs]
                b = G.subs(dict(zip(vs,target)))
                if a!=b:
                    break
            assert a != b
    else:
        assert status!="positive"
    add(d,f,desc,src,dict(kind="ode",f=rows,u=start,v=target,goal="decay" if decay else "separate"),
        dict(reference=ref),**kw)

def hamilton(d,f,H,n,**kw):
    vs=var[:n]
    vel = [(-1)**(i%2)*s.diff(H,vs[i^1]) for i in range(n)]
    ode(d,f,"Canonical Hamilton equations in adjacent position and momentum pairs.",ham,vel,H,**kw)

hamilton(ds,"Spring oscillator",Y**2+3*X**2,2)
hamilton(ds,"Linked oscillators",Y**2+U**2+X**2+2*Z**2+(X-Z)**2,4)
hamilton(ds,"Cubic oscillator",Y**2+X**2+X**3,2)
hamilton(sm,"Three-site cubic chain",Y**2+U**2+W**2+X**2+2*Z**2+3*V**2+(X-Z)**3+(Z-V)**3,6,category="hidden")
hamilton(ds,"Duffing oscillator",Y**2+X**2+X**4,2,split="holdout")
hamilton(sm,"Quartic chain",Y**2+U**2+(X-Z)**4+X**2+Z**2,4,split="holdout")
ode(ds,"Euler top","Euler equations with inverse inertias 1, 2, 4. Squared angular momentum is constant.",
    "Cyclic cancellation.",[2*Y*Z,-3*Z*X,X*Y],X**2+Y**2+Z**2)
ode(sm,"Exchange dynamics","Three interacting populations exchange mass along edges at quadratic rates.",
    "Pair fluxes cancel.",[X*(Z-Y),Y*(X-Z),Z*(Y-X)],X+Y+Z)
ode(gt,"Cubic graph flow","Cubic pairwise fluxes on a four-vertex path. Total mass is conserved.",
    "Antisymmetry of edge flux.",[sum((var[j]-var[i])**3 for j in range(4) if abs(i-j)==1) for i in range(4)],X+Y+Z+U)
ode(qm,"Schrödinger evolution","Real and imaginary parts of a two-level state with real symmetric Hamiltonian [[1,2],[2,-1]].",
    "Skew-symmetric realification preserves squared norm.",[Z+2*U,2*Z-U,-X-2*Y,-2*X+Y],X**2+Y**2+Z**2+U**2)
ode(pr,"Three-state forward equation","Column generator on three states. The ambient real extension conserves total weight.",
    "Every column sums to zero.",[-3*X+2*Z,3*X-Y,Y-2*Z],X+Y+Z)
ode(ds,"Nonlinear shear","A nonlinear change of coordinates rectifies a decaying component while leaving y−x³ fixed.",
    "Differentiate the difference.",[-X,-3*X**3],Y-X**3,category="hidden")
ode(ds,"Cubic product","The three exponential growth rates sum to zero. The product is invariant.",
    "Product rule.",[2*X,3*Y,-5*Z],X*Y*Z,category="hidden")
ode(ds,"Rational obstruction","Y/X is fixed when X is nonzero. Positive Euler degrees exclude any nonconstant polynomial first integral.",
    "Euler operator on homogeneous polynomials.",[X,Y],status="no-polynomial",category="hidden")
ode(ds,"Attractor","Every trajectory converges to the origin. Every continuous first integral is constant.",
    "Explicit exponential trajectories.",[-X,-3*Y,-5*Z],status="no-continuous",category="hidden")
ode(ds,"Even-power resonance","x^4 y is invariant. Weight equation i−4j=0 requires degree at least five for a nonconstant monomial.",
    "Diagonal weights on monomials.",[X,-4*Y],X**4*Y,split="holdout")
for n in [3,4,5]:
    S = s.eye(n)
    for i in range(2*n):
        j,k = rng.sample(range(n),2)
        S[j,:] += rng.choice([-2,1,2])*S[k,:]
    assert S.det()==1
    t = S*s.Matrix(var[:n])
    velocity = s.Matrix([t[1]*(1+t[2]),-t[0]*(1+t[2])] + [t[j]*(1+t[0]) for j in range(2,n)])
    ode(ds,"Oblique rotor","Integer change of variables hides the first two coordinates of a variable-speed rotation.",
        "Conjugate vector field and apply the product rule.",list(S.inv()*velocity),t[0]**2+t[1]**2,category="hidden")
for n in [2,4,6]:
    ode(la,"Damped triangular flow","Strictly negative diagonal on an upper triangular generator.",
        lyap,[-(i+1)*var[i]+sum(rng.randint(-4,4)*var[j] for j in range(i+1,n)) for i in range(n)],decay=True)
ode(ds,"Damped rotation","Dissipation with skew coupling on a chain.",lyap,
    [-X+2*Y,-2*X-Y+3*Z,-3*Y-Z],decay=True,split="holdout")
ode(ds,"Repelling direction","Positive eigenvalue 1 gives an unbounded orbit and rules out the stability goal.",
    lyap,[X+Y,-Y],decay=True,status="unstable",category="hidden")
ode(ds,"Centre","Nonzero periodic orbits contradict strictly negative integrated drift over one period.",
    lyap,[-Y,X],decay=True,status="periodic",category="hidden")
assert set(domains)=={r['domain'] for r in priv}
assert len({x['id'] for x in pub})==len(priv)==len(pub)
assert {r['family'] for r in priv if r['split']=='holdout'}.isdisjoint(
    {r['family'] for r in priv if r['split']!='holdout'})
assert 30<=sum(x['kind']=='seq' for x in pub)<=50
assert 18<=sum(x['kind']=='ode' for x in pub)<=30
rng.shuffle(pub)
rng.shuffle(priv)
out.mkdir(exist_ok=True,parents=True)
for name, data in [("public",pub), ("private",priv)]:
    (out/(name+".json")).write_text(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+"\n")
print(len(pub),sum(x['kind']=='seq' for x in pub),sum(x['kind']=='ode' for x in pub))
