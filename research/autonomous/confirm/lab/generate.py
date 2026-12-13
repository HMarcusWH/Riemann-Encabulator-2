"""Rebuild all public and held-out files from two independent seeds. Python 3.12 + SymPy."""
import argparse,hashlib,hmac,json,random,secrets,sys
from math import prod
from pathlib import Path
from itertools import product,combinations
from collections import Counter
import sympy as S
from oracle import exact_rank,word_output,coefficients
BASE=Path(__file__).resolve().parent

def dump(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()

def matrix(n,f):return [[int(f(i,j)) for j in range(n)]for i in range(n)]
def I(n):return matrix(n,lambda i,j:i==j)
def e(n,i):return I(n)[i]
def rand(r,n,lo=-2,hi=2):return matrix(n,lambda i,j:r.randint(lo,hi))
def vec(r,n):return [r.randrange(-4,5) for _ in range(n)]
def mul(A,B):return [[sum(x*y for x,y in zip(row,col)) for col in zip(*B)] for row in A]
def add(A,B):return [[x+y for x,y in zip(a,b)] for a,b in zip(A,B)]
def tensor(A,B):return [[x*y for x in a for y in b] for a in A for b in B]
def kron(*mats):
    v=[[1]]
    for M in mats:v=tensor(v,M)
    return v

def hide(r,A,C,x):
    n=len(x);P=I(n);Q=I(n)
    for _ in range(5*n):
        i,j=r.sample(range(n),2)
        sign=r.choice((-1,1))
        P[i]=[a+sign*b for a,b in zip(P[i],P[j])]
        for row in Q:row[j]-=sign*row[i]
    assert mul(P,Q)==I(n) and P!=I(n)
    return [mul(mul(P,M),Q) for M in A],mul(C,Q),[z[0] for z in mul(P,[[t] for t in x])]

def conserved(r,n):
    M=rand(r,n,-1,1)
    for j in range(n):M[j][j]+=2-sum(row[j] for row in M)
    return M

class Bank:
    def __init__(self,name,seed):
        self.name=name;self.seed=seed;self.entries=[]
    def h(self,*tags):
        return hmac.digest(self.seed,dump(['finite-bank-v1',self.name,*tags]),'sha256')
    def stream(self,*tags):return random.Random(int.from_bytes(self.h('content',*tags),'big'))
    def add(self,family,name,A,C,x,**extra):
        idx=len(self.entries)
        ident=self.h('identifier',idx)[:16].hex()
        n=len(x)
        assert 4<=n<=60 and A and C and all(len(M)==n for M in A)
        assert all(len(row)==n for M in [*A,C,[x]] for row in M)
        assert all(type(z) is int and abs(z).bit_length()<=512 for M in [*A,C,[x]] for row in M for z in row)
        rank,origins=exact_rank(A,C)
        assert rank==len(origins)
        def convert(M):return [list(map(str,r)) for r in M]
        q=dict(id=ident,n=n,A=[convert(M) for M in A],C=convert(C),x=list(map(str,x)))
        lab=dict(id=ident,family=family,name=name,rank=rank,y8=word_output(A,C,x,8),
                 y16=word_output(A,C,x,16),word_rank_lower_bound=origins,**extra)
        self.entries.append((self.h('shuffle',idx),q,lab))
    def data(self):
        q,l=zip(*[(q,l) for _,q,l in sorted(self.entries)])
        assert len({v['id'] for v in q})==len(q)
        return dump(q),dump(l)

FAMILIES=['Hidden invariant subspaces','Non-obvious symmetries','Coupled linear dynamical systems',
          'High-dimensional Markov processes','Tensor-product systems with heterogeneous components',
          'Graph-based mathematical models','Combinatorial counting problems','Scientific simulation operators',
          'Polynomial dynamical systems','Hierarchical reliability models',
          'Systems containing multiple overlapping structures','Systems for which exact compression is impossible']

def control(B):
    for t,(n,k) in enumerate([(8,1),(12,3),(16,5),(24,8)]):
        r=B.stream(0,t)
        A=[matrix(n,lambda i,j:0 if i<k<=j else r.randint(-1,1)) for _ in range(2)]
        B.add(FAMILIES[0],f'Unimodular mixing of a common lower block, order {n}',
              *hide(r,A,[e(n,0)],vec(r,n)),conjugated=True)
    for t,k in enumerate([3,4,6,8]):
        r=B.stream(1,t);n=2*k;A=[]
        for _ in range(2):
            U=rand(r,k);V=rand(r,k)
            A.append(matrix(n,lambda i,j:(U if i//k==j//k else V)[i%k][j%k]))
        w=vec(r,k);out=w+[(-1)**t*x for x in w]
        B.add(FAMILIES[1],f'Conjugated exchange symmetry on two {k}-component blocks',
              *hide(r,A,[out],vec(r,n)),parity=(-1)**t,conjugated=True)
    for t,k in enumerate([3,5,7,9]):
        r=B.stream(2,t);n=k*2;A=[]
        for d in (1,3):
            M=matrix(n,lambda i,j:0)
            for i in range(k):
                M[i][k+i]=1;M[k+i][i]=-3;M[k+i][k+i]=-d
                M[k+i][(i-1)%k]+=1;M[k+i][(i+1)%k]+=1
            A.append(M)
        C=[e(n,0),e(n,k)] if t%2 else [[1]*k+[0]*k]
        args=A,C,vec(r,n)
        B.add(FAMILIES[2],f'Coupled oscillator ring with {k} sites',*(hide(r,*args) if t>=2 else args),conjugated=t>=2)
    for t,(g,h) in enumerate([(3,9),(6,6),(8,6),(10,6)]):
        r=B.stream(3,t);n=g*h;A=[]
        for d in (1,2):
            M=matrix(n,lambda i,j:0)
            for j in range(n):
                for offset,amount in [(0,3),(d,2),(-1,1)]:
                    for _ in range(amount):
                        M[((j//h+offset)%g)*h+r.randrange(h)][j]+=1
            assert all(sum(c)==6 for c in zip(*M));A.append(M)
        B.add(FAMILIES[3],f'Random within-group dispersal on {g} sectors of {h} states',
              A,[[int(i//h==0) for i in range(n)]],e(n,0),denominator_per_step=6)
    for t,dims in enumerate([(2,3),(3,4),(2,3,4),(3,4,5)]):
        r=B.stream(4,t);n=prod(dims)
        A=[kron(rand(r,dims[0]),*[conserved(r,d) for d in dims[1:]]) for _ in range(2)]
        C=[[int(j<prod(dims[1:])) for j in range(n)]]
        B.add(FAMILIES[4],f'Mixed tensor factors {dims}',A,C,vec(r,n),factor_sizes=dims)
    for t,n in enumerate([8,10,14,18]):
        r=B.stream(5,t)
        M=matrix(n,lambda i,j:int((i-j)%n in (1,n-1))+int((i-j)%n==n//2)*(1+t))
        C=[e(n,0)] if t<2 else [e(n,0),e(n,n//2)]
        B.add(FAMILIES[5],f'Mobius ladder weighted matching, {n} vertices',[M],C,vec(r,n))
    for t,n in enumerate([6,9,12,15]):
        r=B.stream(6,t)
        # Walks on the state set 0..n-1, optionally with level steps.
        M=matrix(n,lambda i,j:int(abs(i-j)==1)+(t%2)*int(i==j))
        C=[e(n,n//2)] if t%2 else [[int(i in (0,n-1)) for i in range(n)]]
        B.add(FAMILIES[6],f'Height-bounded lattice paths on {n} levels',[M],C,e(n,0))
    for t,(a,b) in enumerate([(3,3),(4,4),(4,5),(5,6)]):
        n=a*b
        def tor(dx,dy):
            return matrix(n,lambda i,j:(i//b,i%b)==((j//b+dx)%a,(j%b+dy)%b))
        tor_minus=tor(-1,0)
        L=add(add(tor(1,0),tor(-1,0)),add(tor(0,1),tor(0,-1)))
        A=[add(L,I(n))] if t<2 else [L,add(tor(1,0),matrix(n,lambda i,j:-tor_minus[i][j]))]
        C=[e(n,0)] if t%2 else [[int(i//b==0) for i in range(n)]]
        B.add(FAMILIES[7],f'Periodic finite-difference grid {a} by {b}',A,C,e(n,1))
    for t,n in enumerate([4,6,8,10]):
        r=B.stream(8,t);terms=[]
        for i in range(n):
            j=(i+1)%n
            terms.extend([(i,-1,[i]),(j,1,[i]),(i,-1,[i,i]),(j,1,[i,i])])
            if t>=2:terms.append((i,2,[j]))
        A,tag=coefficients(n,terms)
        C=[[1]*n] if t%2==0 else [e(n,0)]
        B.add(FAMILIES[8],f'Quadratic conservative ring plus linear coupling, order {n}',A,C,vec(r,n),**tag)
    for t,k in enumerate([3,4,4,5]):
        n=1<<k
        def service(bits,gate):
            if len(bits)==1:return bits[0]
            s=len(bits)//2
            a=service(bits[:s],not gate);b=service(bits[s:],not gate)
            return a*b if gate else int(bool(a or b))
        A=[matrix(n,lambda i,j:(u**i.bit_count()*(u+1)**(k-j.bit_count())) if (i&j)==i else 0) for u in (1,2)]
        C=[[service([(i>>j)&1 for j in range(k)],bool(t%2)) for i in range(n)]]
        B.add(FAMILIES[9],f'Alternating service gates on {k} components, variant {t}',A,C,e(n,n-1),
              denominators_per_step=[2**k,3**k])
    r=B.stream(10);a=3;b=4;n=a*b
    A=[tensor(conserved(r,a),I(b)),tensor(I(a),conserved(r,b))]
    C=[[int(i//b==0) for i in range(n)],[int(i%b==0) for i in range(n)],e(n,0)]
    A,C,x=hide(r,A,C,vec(r,n))
    for j,(nops,nrows) in enumerate([(1,1),(2,1),(2,2),(2,3)]):
        B.add(FAMILIES[10],f'Overlapping conjugated marginals, prefix {j}',A[:nops],C[:nrows],x,
              nested_group='marginals',prefix=j)
    for t,n in enumerate([8,11,15,20]):
        r=B.stream(11,t)
        if t==0:A=[matrix(n,lambda i,j:(i+1)*int(i==j))];C=[[1]*n]
        elif t==1:A=[matrix(n,lambda i,j:int(j==i+1))];C=[e(n,0)]
        else:A=[rand(r,n) for _ in range(t-1)];C=[vec(r,n)]
        B.add(FAMILIES[11],f'Full-observation stress case {t}',A,C,vec(r,n))
    # A single coefficient connects two cyclic blocks. Each pair uses the same state.
    r=B.stream(12);n=8;x=vec(r,n)
    for width in [0,20,80,384]:
        for delta in [0,1]:
            M=matrix(n,lambda i,j:(1<<width)*int(j==4*(i//4)+(i+1)%4))
            M[3][4]+=delta
            B.add(FAMILIES[0] if not delta else FAMILIES[11],f'Paired one-entry coupling, exponent {width}, offset {delta}',
                  [M],[e(n,0)],x,paired_exponent=width,perturbation=delta)
    assert all(Counter(t[2]['family'] for t in B.entries)[f]>=4 for f in FAMILIES)

def science(B):
    f='Statistical mechanics'
    # A strip step counts matched bonds on the new ring and across the join.
    n=16
    def update(i,j):
        internal=sum(((i>>a)&1)==((i>>((a+1)%4))&1) for a in range(4))
        return 2**(internal+4-(i^j).bit_count())
    B.add(f,'Zero-field Ising cylinder, circumference four',[matrix(n,update)],[[1]*n],e(n,0),source='S1')
    masks=[j for j in range(64) if j&(j<<1)==0];n=len(masks)
    B.add(f,'Hard squares, open strip of width six',
          [matrix(n,lambda i,j:(masks[i]&masks[j])==0)],[[1]*n],e(n,0),source='S2')
    f='Quantum-system simulation'
    n=32
    H=matrix(n,lambda i,j:0)
    for i in range(n):
        for a in range(5):
            b=(a+1)%5
            swap=i if (i>>a)&1==(i>>b)&1 else i^(1<<a)^(1<<b)
            H[swap][i]+=2;H[i][i]-=1
    assert H==[list(row) for row in zip(*H)]
    B.add(f,'Periodic spin-half XXX chain, five sites',[H],[e(n,3)],e(n,3),source='Q1')
    W=matrix(16,lambda i,j:(i^j).bit_count()==1)
    B.add(f,'Continuous-time quantum walk on the four-cube, real form',
          [tensor([[0,1],[-1,0]],W)],[e(32,0),e(32,16)],e(32,0),source='Q2')
    f='Network reliability'
    def canonical(labels):
        return tuple(labels.index(t) for t in labels)
    parts=sorted(set(canonical(v) for v in product(range(4),repeat=4)))
    n=len(parts);A=[]
    for a,b in combinations(range(4),2):
        M=I(n)
        for j,p in enumerate(parts):
            joined=canonical(tuple(p[a] if y==p[b] else y for y in p))
            M[parts.index(joined)][j]+=1
        assert all(sum(col)==2 for col in zip(*M));A.append(M)
    B.add(f,'All-terminal reliability on four vertices by component partitions',
          A,[e(n,parts.index((0,0,0,0)))],e(n,parts.index((0,1,2,3))),source='R1',
          denominator_per_step=2)
    edges=[(a,(a+step)%4) for a in range(4) for step in (0,1)]
    n=16;M=matrix(n,lambda i,j:0)
    for active in range(n):
        for mask in range(1<<len(edges)):
            reach=0
            for q,(u,v) in enumerate(edges):
                if (mask>>q)&1 and (active>>u)&1:reach|=1<<v
            M[reach][active]+=1
    assert all(sum(col)==256 for col in zip(*M))
    B.add(f,'Layered directed reliability with a source and a terminal bus',
          [M],[[0]+[1]*15],e(16,1),source='R2',denominator_per_step=256)
    f='Graph theory'
    arcs=[(i,j) for i in range(6) for j in range(6) if (i<3)!=(j<3)]
    n=len(arcs)
    H=matrix(n,lambda i,j:arcs[i][1]==arcs[j][0] and arcs[i][0]!=arcs[j][1])
    B.add(f,'Hashimoto nonbacktracking operator for K(3,3)',[H],[e(n,0)],e(n,0),source='G1')
    subsets=list(map(set,combinations(range(7),3)));n=len(subsets)
    B.add(f,'Johnson graph J(7,3) rooted word counts',[matrix(n,lambda i,j:len(subsets[i]&subsets[j])==2)],
          [e(n,0)],e(n,0),source='G2')
    f='Dynamical systems'
    k=5;n=2*k-1;terms=[]
    for j in range(k-1):
        a=k+j
        terms.extend([(j,2,[a,a]),(j+1,-2,[a,a]),(a,1,[a,j+1]),(a,-1,[a,j])])
    A,tag=coefficients(n,terms)
    B.add(f,'Open finite Toda lattice in Flaschka coordinates',
          A,[[1]*k+[0]*(k-1)],[1,-2,2,1,1]+[1]*(k-1),source='D1',**tag)
    k=5;n=2*k;terms=[]
    for j in range(k):
        terms.append((j,1,[k+j]))
        b=(j+1)%k
        for a,idx in [(1,[b]),(-1,[j]),(1,[b,b,b]),(-3,[b,b,j]),(3,[b,j,j]),(-1,[j,j,j])]:
            terms.extend([(k+j,a,idx),(k+b,-a,idx)])
    A,tag=coefficients(n,terms)
    B.add(f,'Periodic Fermi-Pasta-Ulam-Tsingou beta chain with five particles',
          A,[[1,-1]+[0]*(n-2)],e(n,0),source='D2',**tag)
    f='Combinatorial mathematics'
    def domino(i,j):
        if i&j:return 0
        free=15^(i|j)
        while free:
            low=free&(-free)
            if not (free&(low<<1)):return 0
            free^=3*low
        return 1
    T=matrix(16,domino)
    B.add(f,'Domino tilings of a strip of width four',[T],[e(16,0)],e(16,0),source='C1')
    def partitions(m,cap):
        if m==0:yield ();return
        for t in range(min(m,cap),0,-1):
            for tail in partitions(m-t,t):yield (t,)+tail
    shapes=[p+(0,)*(6-len(p)) for m in range(7) for p in partitions(m,6)]
    n=len(shapes)
    U=matrix(n,lambda i,j:sum(abs(a-b) for a,b in zip(shapes[i],shapes[j]))==1)
    B.add(f,'Up-down walks on Young lattice through weight six',[U],[e(n,0)],e(n,0),source='C2')
    f='Spectral theory'
    n=31;D=matrix(n,lambda i,j:2*int(i==j)-int(abs(i-j)==1))
    B.add(f,'Discrete Dirichlet Laplacian on an interval, central spectral moments',
          [D],[e(n,15)],e(n,15),source='P1')
    n=28;H=matrix(n,lambda i,j:int((i-j)%n in (1,n-1))+int(i==j)*[2,0,-2,0][i%4])
    B.add(f,'Periodic Harper operator at frequency one quarter',[H],[e(n,0)],e(n,0),source='P2')
    f='Number theory'
    n=30
    c=[sum(d*int(S.mobius(n//d)) for d in S.divisors(n) if t%d==0) for t in range(n)]
    R=matrix(n,lambda i,j:c[(i-j)%n])
    assert mul(R,R)==matrix(n,lambda i,j:n*R[i][j])
    B.add(f,'Ramanujan-sum circulant on period thirty',[R],[e(n,0)],e(n,0),source='N1')
    n=48;Z=matrix(n,lambda i,j:(i+1)%(j+1)==0)
    M=matrix(n,lambda i,j:int(S.mobius((i+1)//(j+1))) if Z[i][j] else 0)
    assert mul(Z,M)==mul(M,Z)==I(n)
    B.add(f,'Divisor zeta and Moebius inversion through forty-eight',[Z,M],[e(n,n-1)],[1]*n,source='N2')
    assert len(B.entries)==16 and set(Counter(t[2]['family'] for t in B.entries).values())=={2}

def main():
    if not __debug__:raise RuntimeError('use standard Python, without -O')
    p=argparse.ArgumentParser()
    p.add_argument('--public',type=Path,required=True)
    p.add_argument('--private',type=Path,required=True)
    p.add_argument('--seed-dir',type=Path)
    args=p.parse_args()
    assert args.public.resolve()!=args.private.resolve()
    assert hashlib.sha256((BASE/'PROTOCOL.md').read_bytes()).hexdigest()==(BASE/'PROTOCOL.sha256').read_text().split()[0]
    blobs={}
    for name,fill in [('control',control),('science',science)]:
        seedname='seed-'+name+'.hex'
        seed=secrets.token_bytes(32) if args.seed_dir is None else bytes.fromhex((args.seed_dir/seedname).read_text().strip())
        assert len(seed)==32
        B=Bank(name,seed)
        fill(B)
        requests,labels=B.data()
        blobs[args.private/seedname]=(seed.hex()+'\n').encode('ascii')
        blobs[args.public/(name+'.json')]=requests
        blobs[args.private/('answers-'+name+'.json')]=labels
    assert len({q['id'] for name in ['control','science'] for q in json.loads(blobs[args.public/(name+'.json')])})==72
    for file in ['generate.py','oracle.py','audit.py','PROTOCOL.md','PROTOCOL.sha256','SOURCES.md','README.md']:
        raw=(BASE/file).read_bytes()
        blobs[args.private/file]=raw
    checks={path.name:hashlib.sha256(d).hexdigest() for path,d in blobs.items()}
    blobs[args.private/'commitments.json']=dump(checks)
    for path,data in blobs.items():
        if path.exists() and not (path.parent.resolve()==BASE and path.name in ['generate.py','oracle.py','audit.py','PROTOCOL.md','PROTOCOL.sha256','SOURCES.md','README.md']):
            raise FileExistsError(path)
    for path,data in blobs.items():
        if path.exists():
            assert data==path.read_bytes()
            continue
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(data)
    print('Reference and public files committed.')

if __name__=='__main__':main()
