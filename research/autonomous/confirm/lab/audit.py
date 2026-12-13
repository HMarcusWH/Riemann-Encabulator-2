"""Offline answer replay. No imports of the generator, original oracle or discovery code."""
import sys, hashlib, json
from pathlib import Path
from collections import Counter
from math import prod
import sympy as S
from sympy.polys.matrices import DomainMatrix


def rank(M):
    return DomainMatrix.from_list_sympy(M.rows,M.cols,M.tolist()).to_field().rank()


def field(n,lab,M):
    symbols=S.symbols('z0:'+str(n))
    expr=[0]*n
    for j,c,mon in lab['field_terms']:
        expr[j]+=c*prod(symbols[i] for i in mon)
    J=S.Matrix(expr).jacobian(symbols)
    alt=S.zeros(n,n)
    for T,w in zip(M,lab['jacobian_monomials'],strict=True):
        alt+=T*prod(symbols[i] for i in w)
    assert J.applyfunc(S.expand)==alt.applyfunc(S.expand)


def run(pub,lab):
    def raw(p):return json.loads(p.read_bytes())
    checks=raw(lab/'commitments.json')
    for name,digest in checks.items():
        p=(pub if name in ['control.json','science.json'] else lab)/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    ids=set()
    for bank,expected in [('control',56),('science',16)]:
        Q=raw(pub/(bank+'.json'));L=raw(lab/('answers-'+bank+'.json'))
        assert len(Q)==len(L)==expected
        assert len(set(l['family'] for l in L))==(12 if bank=='control' else 8)
        for q,a in zip(Q,L,strict=True):
            k=q['id'];n=q['n']
            assert k not in ids and k==a['id'] and len(bytes.fromhex(k))==16
            ids.add(k)
            assert set(q)=={'id','n','A','C','x'} and type(n)==int and 4<=n<=60
            assert all(type(t)==str and str(int(t))==t and abs(int(t)).bit_length()<=512 for m in [*q['A'],q['C'],[q['x']]] for row in m for t in row)
            nums=lambda r:list(map(int,r))
            A=[S.Matrix(list(map(nums,T))) for T in q['A']]
            C=S.Matrix(list(map(nums,q['C'])));x=S.Matrix(nums(q['x']))
            assert C.cols==x.rows==n and all(m.shape==(n,n) for m in A)
            if 'field_terms' in a:field(n,a,A)
            for length in (8,16):
                v=C
                for j in range(length):v=v*A[0 if length==8 else j%len(A)]
                assert list(map(str,v*x))==a['y'+str(length)]
            basis=[]
            for i,w in a['word_rank_lower_bound']:
                v=C.row(i)
                for j in w:v=v*A[j]
                basis.append(v)
            D=S.Matrix.vstack(*basis)
            assert rank(D)==len(basis)==a['rank']
            assert rank(S.Matrix.vstack(D,C,*(D*m for m in A)))==a['rank']
    print('All commitments, dimensions, exact outputs, coefficient identities and rank witnesses passed.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use Python without -O')
    run(*map(Path,sys.argv[1:]))
