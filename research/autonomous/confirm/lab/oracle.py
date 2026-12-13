"""Independent integer oracle and two exact cross-checks for anonymous matrix requests."""
from collections import deque
from math import gcd
import sympy as S
from sympy.polys.matrices import DomainMatrix


def action(v,A):
    # Sparse nonzero enumeration of the left factor, without any modular reduction.
    z=[0]*len(A)
    for t,row in zip(v,A,strict=True):
        if t:
            for j,a in enumerate(row):
                z[j]+=t*a
    return z


def primitive(row):
    d=gcd(*row)
    if d>1:return [v//d for v in row]
    return row


def reduce_row(v,basis):
    for pivot,row in basis.items():
        a=v[pivot]
        if a:
            b=row[pivot]
            d=gcd(a,b)
            v=primitive([(b//d)*x-(a//d)*y for x,y in zip(v,row,strict=True)])
    return v


def exact_rank(A,C):
    # The queue contains only actual products, not reduced linear combinations.
    rows=deque((r,source,[]) for source,r in enumerate(C))
    basis={};independent=[];origins=[]
    n=len(A[0])
    while rows and len(basis)<n:
        v,source,word=rows.popleft()
        r=primitive(reduce_row(v,basis))
        if not any(r):continue
        j=next(i for i,x in enumerate(r) if x)
        assert j not in basis
        basis[j]=r
        independent.append(v)
        origins.append([source,word])
        for i,T in enumerate(A):
            rows.append((action(v,T),source,word+[i]))
    # A full row space is already invariant. For proper subspaces independently
    # check containment of all one-step images using a SymPy nullspace.
    if not independent:
        assert all(not any(v) for v in C)
        return 0,origins
    dm=DomainMatrix.from_list_sympy(len(independent),n,independent).to_field()
    assert dm.rank()==len(basis)
    if len(basis)<n:
        null=dm.nullspace().to_Matrix().T
        assert null.shape==(n,n-len(basis))
        W=S.Matrix(independent)
        assert (S.Matrix(C)*null).is_zero_matrix
        assert all((W*S.Matrix(T)*null).is_zero_matrix for T in A)
    return len(basis),origins


def word_output(A,C,x,length):
    word=[i%len(A) if length==16 else 0 for i in range(length)]
    y=x[:]
    for index in reversed(word):
        y=[sum(v*t for v,t in zip(row,y,strict=True)) for row in A[index]]
    result=[sum(v*t for v,t in zip(row,y,strict=True)) for row in C]
    for row,t in zip(C,result,strict=True):
        f=row
        for i in word:f=action(f,A[i])
        assert sum(a*b for a,b in zip(f,x,strict=True))==t
    return list(map(str,result))


def coefficients(n,terms):
    # A term is (output, multiplier, sorted sequence of variable indices).
    terms=[(i,int(a),tuple(sorted(idx))) for i,a,idx in terms if a]
    mats={}
    for i,a,idx in terms:
        for k,j in enumerate(idx):
            mon=idx[:k]+idx[k+1:]
            if mon not in mats:mats[mon]=[[0]*n for _ in range(n)]
            mats[mon][i][j]+=a
    monomials=sorted([w for w in mats if any(any(r) for r in mats[w])],key=lambda w:(len(w),w))
    A=[mats[w] for w in monomials]
    # Symbolic independent re-differentiation includes repeated variables.
    x=S.symbols('x0:'+str(n))
    field=[S.Integer(0)]*n
    for i,a,idx in terms:
        field[i]+=a*S.prod(x[j] for j in idx)
    expected=S.Matrix(field).jacobian(x)
    assembled=S.zeros(n)
    for w,M in zip(monomials,A,strict=True):
        assembled+=S.prod(x[j] for j in w)*S.Matrix(M)
    assert S.expand(expected-assembled)==S.zeros(n)
    return A,dict(field_terms=terms,jacobian_monomials=monomials,decomposition_checked=True)
