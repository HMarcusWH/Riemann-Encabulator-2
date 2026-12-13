"""Generate the complete sealed draw. Usage: python -B gen.py DIRECTORY SEED_HEX."""
from hashlib import sha256
from math import comb
from pathlib import Path
import json,random,sys
import sympy as s
sys.path.insert(0,str(Path(__file__).resolve().parent))
from admission import batchcheck,must

DOMAINS=['Graph theory','Combinatorics','Quantum-system simulation','Probability theory',
         'Statistical mechanics','Functional analysis','Number theory','Spectral theory',
         'Dynamical systems','Linear algebra']
SOURCES=['https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-spring-2015/mit6_042js15_textbook.pdf',
         'Bank README, finite automaton transition counts',
         'https://qiskit.qotlabs.org/learning/courses/basics-of-quantum-information/multiple-systems/quantum-information',
         'https://math.mit.edu/~sheffield/175/Lecture30.pdf',
         'https://archive.nptel.ac.in/content/storage2/courses/115103028/module6/lec1/2.html',
         'Bank README, finite-rank operators on square-summable sequences',
         'Bank README, integer-unit multiplication and modular convolution',
         'Bank README, finite symmetric spectral measure',
         'Bank README, discrete linear trajectories',
         'Bank README, controls']
Z=s.symbols('z')
def make(f,t,R,final):
    d=([2,4,6,8,10,12,14,16][(t+3*f)%8] if not final else [5,8,13,15,16][t])
    def vec(d,positive=False):
        return s.Matrix([R.randint(1,5) if positive else R.randint(-4,4) for _ in range(d)])
    def signed(d,sign=1):
        A=s.zeros(d)
        for j in range(d):A[(j+1)%d,j]=1 if j!=d-1 else sign
        return A
    def path(d):
        return s.Matrix(d,d,lambda i,j:int(abs(i-j)==1))
    def dense(d):
        return s.Matrix(d,d,lambda i,j:R.randint(-2,2))
    def potts(d,q):
        return s.ones(d)+(q-1)*s.eye(d)
    def jordan(d,q):
        return s.diag(*([q]*d))+s.Matrix(d,d,lambda i,j:int(j==i+1))
    def mix(A,x,c):
        d=A.rows
        for _ in range(2*d):
            i,j=R.sample(range(d),2)
            U=s.eye(d)
            U[i,j]=R.choice([-1,1])
            V=2*s.eye(d)-U
            A,x,c=U*A*V,U*x,V.T*c
        return A,x,c
    if f==0:
        if final:
            a,b=[(2,3),(3,3),(3,4),(3,5),(4,4)][t]
            A=s.kronecker_product(path(a),s.eye(b))+s.kronecker_product(s.eye(a),path(b))
            family='Cartesian grid walks'
            text=f'Walks on P{a} square P{b}, moving exactly one component along one edge per step.'
        else:
            family='Path walks'
            A=path(d)
            text=f'Walks on a simple open path of {d} vertices.'
        x,c=vec(A.rows,True),vec(A.rows,True)
        text+=' Starting and ending multiplicities are x and c.'
    elif f==1:
        if final:
            m=[2,3,5,7,8][t]
            v=R.randint(1,4)
            A=s.zeros(2*m)
            A[m:,:m]=s.eye(m)
            A[0,m:]=s.ones(1,m)
            for j in range(m-1):A[j+1,j+m]=v
            x=s.eye(2*m)[:,0]
            c=vec(2*m,True)
            family='Alternating coloured language'
            text=f'On odd steps append one spacer. On even steps append a reset or one of {v} marked letters, allowing at most {m-1} successive marked choices. Final-state multiplicities c.'
        else:
            A=s.zeros(d)
            A[0,:]=s.ones(1,d)
            for j in range(d-1):A[j+1,j]=1
            x=s.eye(d)[:,0]
            c=vec(d,True)
            family='Forbidden consecutive ones'
            text=f'Binary strings with no run of {d} ones counted with multiplicity c for each terminal run length.'
    elif f==2:
        if final:
            a,b=[(2,3),(3,4),(2,7),(3,5),(4,4)][t]
            A=s.kronecker_product(signed(a,-1),signed(b,1))
            family='Tensor phase shift'
            text=f'Unitary tensor shift on dimensions {a} and {b}, minus sign at the first wrap.'
        else:
            sign=(-1)**t
            A=signed(d,sign)
            family='Quantum rotor'
            text=f'Unitary cyclic shift with boundary phase {sign}.'
        must(A.T*A==s.eye(A.rows))
        x,c=vec(A.rows),vec(A.rows)
        text+=' Transition amplitude numerator. Divide by the product of the two Euclidean norms for normalized states.'
    elif f==3:
        if final:
            A=s.zeros(d)
            for j in range(d):
                A[j,j]+=d-1
                if j>0:A[j-1,j]+=j
                if j<d-1:A[j+1,j]+=d-1-j
            h=2*(d-1)
            family='Lazy Ehrenfest chain'
            text=f'Count of marked balls among {d-1}. Stay with probability one half or toggle one uniformly chosen ball.'
        else:
            A=path(d)
            A[0,0]=A[-1,-1]=1
            h=2
            family='Reflected random walk'
            text='Move left or right equiprobably, staying when a wall blocks the chosen direction.'
        must(all(sum(A[:,j])==h for j in range(d)))
        x,c=vec(d,True),vec(d,True)
        text+=f' Divide by sum(x) times {h}^n to obtain the expected reward c after n steps.'
    elif f==4:
        if final:
            a,b=[(2,2),(2,4),(3,3),(3,5),(4,4)][t]
            p,q=R.randint(2,5),R.randint(2,5)
            A=s.kronecker_product(potts(a,p),potts(b,q))
            family='Two-layer spin weights'
            text=f'Pairs of {a}- and {b}-state spins. Equal neighbours get weights {p} and {q} respectively, otherwise 1. Multiply the two bond weights.'
        else:
            q=R.randint(2,5)
            A=potts(d,q)
            family='Ferromagnetic Potts chain'
            text=f'{d}-state spins with equal-neighbour weight {q} and unequal-neighbour weight 1.'
        x,c=vec(A.rows,True),vec(A.rows,True)
        text+=' Open partition sum on n bonds with terminal weights x and c.'
    elif f==5:
        if final:
            A=s.Matrix(d,d,lambda i,j:comb(int(j),int(i)) if i<=j else 0)
            family='Translation on polynomial coefficients'
            text=f'Pull back by t maps to t+1 on degree below {d} in the monomial basis. Project away all higher coordinates on ℓ².'
        else:
            A=s.Matrix(d,d,lambda i,j:int(bool(i>j)))
            family='Finite Volterra summation'
            text=f'Sum preceding coordinates among the first {d} positions and set all later outputs to zero on ℓ².'
        x,c=vec(d),vec(d)
        x[-1]=R.randint(1,4);c[0]=R.randint(1,4);x[0]=R.randint(1,4);c[-1]=R.randint(1,4)
        text+=' Both vectors are extended by zeros. The measured quantity is the matrix coefficient of the nth power.'
    elif f==6:
        if final:
            A=s.zeros(d)
            residue=R.randint(1,d-1)
            for j in range(d):
                for h in [0,1,residue]:A[(j+h)%d,j]+=1
            x=s.eye(d)[:,0]
            c=vec(d,True)
            family='Residue convolution'
            text=f'Sums modulo {d} of n choices from the labelled multiset [0,1,{residue}], weighted by the terminal residue using c.'
        else:
            blocks=[s.Matrix([[0,1],[1,i+1]]) for i in range(d//2)]
            A=s.diag(*blocks)
            x,c=vec(d),vec(d)
            family='Quadratic unit moments'
            text='Multiply in each integer quadratic order by the unit u with u²=1+ju, j=1,...,d/2, using basis (1,u). Sum the coefficient functionals after n powers.'
    elif f==7:
        if final:
            A=s.zeros(d)
            A[0,0]=R.randint(1,4)
            for j in range(1,d):
                A[0,j]=A[j,0]=R.randint(1,3)
                A[j,j]=1
            family='Weighted star moments'
            text='Symmetric weighted arrowhead operator, constant diagonal on the leaves.'
        else:
            A=path(d)+s.diag(*(R.randint(-2,2) for _ in range(d)))
            family='Jacobi moments'
            text='Symmetric tridiagonal Jacobi operator with diagonal site potentials and unit nearest-neighbour couplings.'
        x=vec(d)
        c=x.copy()
        text+=' Moment of its spectral measure at x, with total mass squared norm of x.'
    elif f==8:
        if final:
            a,b=[(2,3),(3,4),(6,7),(7,8),(7,9)][t]
            A=s.diag(signed(a,1),signed(b,-1))
            x,c=vec(A.rows),vec(A.rows)
            family='Coupled delay coordinates'
            text=f'Hidden integer similarity of two delay loops of lengths {a} and {b}, one with sign reversal at wrap.'
        else:
            a=d//2
            A=s.diag(jordan(a,1),jordan(d-a,-1))
            x,c=vec(d),vec(d)
            x[a-1]=x[-1]=c[0]=c[a]=1
            family='Two hidden Jordan blocks'
            text=f'Hidden integer similarity of two Jordan blocks of size {a} with multipliers +1 and −1.'
        A,x,c=mix(A,x,c)
        text+=' Read c on the nth iterate starting at x.'
    else:
        if final:
            w=[-3,-2,1,2,5][t]
            A=signed(16,w)
            x=s.eye(16)[:,0]; c=s.eye(16)[:,15]
            family='Late feedback'
            text=f'Adversarial 16-stage feedback with wrap multiplier {w}. All first 31 samples agree across the five controls, with the last differing.'
        else:
            A=dense(d)
            x,c=vec(d),vec(d)
            family='Dense integer control'
            text='Independent uniformly sampled entries in [−2,2]. Integer row and start vector. No imposed symmetry or decomposition.'
    return A,x,c,family,text

def canon(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def draw(seed):
    def stream(*args):
        return random.Random(sha256(seed+canon(args).encode()).digest())
    seen=set()
    batches=[]
    position=[0]*10
    for g in range(11):
        final=(g==10)
        batch=[]
        schedule=([(j,t) for j in range(10) for t in range(5)] if final else [((g+i)%10,position[(g+i)%10]) for i in range(8)])
        for f,t in schedule:
            position[f]+=1
            for attempt in range(100):
                R=stream('model',g,f,t,attempt)
                A,x,c,family,statement=make(f,t,R,final)
                state=x; moments=[]
                for _ in range(32):
                    moments.append(int(c.dot(state)))
                    state=A*state
                if any(moments) and tuple(moments) not in seen:
                    seen.add(tuple(moments))
                    break
                print('Retry of zero or duplicate model',g,f,t,attempt)
            else:raise ValueError('No fresh instance')
            # Scalar resolvent at infinity. Polynomial part of det(zI-A) times the Laurent series.
            asc=[int(y) for y in A.charpoly().all_coeffs()[::-1]]
            p=s.Poly.from_list(asc[::-1],Z,domain=s.ZZ)
            q=s.Poly.from_list([sum(asc[j]*moments[j-i-1] for j in range(i+1,len(asc))) for i in reversed(range(A.rows))],Z,domain=s.ZZ)
            v=list(map(int,p.exquo(p.gcd(q)).all_coeffs()[::-1]))
            batch.append(dict(id=stream('id',g,f,t).randbytes(12).hex(),train=moments,
                A=[list(map(int,row)) for row in A.tolist()],x=list(map(int,x)),c=list(map(int,c)),
                domain=DOMAINS[f],family=family,source=SOURCES[f],statement=statement,reference=v))
        stream('order',g).shuffle(batch)
        batches.append(batch)
    batchcheck(batches)
    return batches
if __name__=='__main__':
    out=Path(sys.argv[1]);seed=bytes.fromhex(sys.argv[2]);must(len(seed)==32)
    out.mkdir(parents=True,exist_ok=True)
    bank=draw(seed)
    names=['%02d'%g for g in range(1,11)]+['final']
    blobs={name+'.json':canon(rows)+'\n' for name,rows in zip(names,bank)}
    blobs['seed']=seed.hex()+'\n'
    manifest=''
    for name,contents in blobs.items():
        (out/name).write_bytes(contents.encode())
        manifest+=sha256(contents.encode()).hexdigest()+'  '+name+'\n'
    (out/'SHA256SUMS').write_bytes(manifest.encode())
    print('Admitted all 130 challenge models.')
