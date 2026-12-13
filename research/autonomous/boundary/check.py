"""Exact path-count certificate and independent matrix calculations for the boundary experiment."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import csv,sys,hashlib,json
def need(ok):
    if not ok:raise ValueError('bad bound')
def weights(t,b,r):
    visits=t//4
    return [F(comb(visits,j),1<<(b*j))for j in range(r)]
def formula(t,b,r,k):
    return sum(weights(t,b,r)[k:],F(0))
def cert():
    return [dict(blocks=r,bits=b,retained=k,t=t,rank=4*r,horizon_rank=min(t+1,4*r),sharp=str(formula(t,b,r,k)))for r in (1,2,3,4,8,16)for b in (0,20,80,384)for k in sorted({1,max(1,r//2),r})for t in (0,3,4,8,16,32,63,64,2**20,2**80,2**384)]
def exact(rec,observed):
    r=rec['blocks'];b=rec['bits'];t=rec['t'];k=rec['retained'];n=4*r
    need(rec['rank']==n and rec['horizon_rank']==min(t+1,n))
    # Independent recurrence on binomial terms at huge t.
    v=F(1);err=0
    for j in range(r):
        if j>=k:err+=v
        v=v*(t//4-j)/((j+1)*2**b)
    need(str(err)==rec['sharp'])
    if t<=64:
        row=observed[r,b,t]
        need(sum(map(abs,row[4*k:]))==err and sum(row[4*k:])==err)
def replay(records):
    seen={}
    for r in [1,2,3,4,8,16]:
        for b in [0,20,80,384]:
            row=[F(1)]+[F(0)]*(4*r-1)
            for t in range(65):
                seen[r,b,t]=row[:]
                # Each first visit to a new index has nonzero coefficient.
                if t<4*r:need(row[t] and not any(row[t+1:]))
                nxt=[F(0)]*len(row)
                for i,x in enumerate(row):
                    nxt[(i//4)*4+(i+1)%4]+=x
                    if i%4==3 and i+1<len(row):nxt[i+1]+=x/(1<<b)
                row=nxt
    need(records==cert())
    for v in records:
        exact(v,seen)
        try:exact(dict(v,sharp=str(F(v['sharp'])+1)),seen)
        except ValueError:pass
        else:raise ValueError('corrupted bound')
    print('verified',len(records),'bounds and rejected as many mutations')
def pairs(root):
    sols=json.loads((root/'lab/answers-control.json').read_bytes())
    sources={r['id']:r for r in json.loads((root/'blind/control.json').read_bytes())}
    for v in sols:
        if 'perturbation' not in v:continue
        g=sources[v['id']];b=v['paired_exponent'];z=v['perturbation']
        need(v['rank']==4*(1+z) and g['C']==[['1']+['0']*7])
        need(g['A']==[[[str(2**b*(j==4*(i//4)+(i+1)%4)+z*(i==3 and j==4))for j in range(8)]for i in range(8)]])
def dense():
    from sympy import Matrix,eye,zeros
    # Unimodular shear. A scalar shift and conjugation preserve the span of histories.
    out=[]
    for r in [1,2,3,4,8,16]:
        n=64;M=zeros(n)
        for i in range(n):
            M[i,4*(i//4)+(i+1)%4]=1
            if i%4==3 and i<4*r-1:M[i,i+1]=1
        u=Matrix([i+1 for i in range(n)])
        v=Matrix([i+2 if i%2==0 else -i for i in range(n)])
        need((v.T*u)[0]==0)
        S=eye(n)+u*v.T;U=eye(n)-u*v.T;need(S*U==eye(n))
        A=S*(M+eye(n))*U
        # Columns of the similarity inverse give the full histories algebraically.
        need(U*A==(M+eye(n))*U)
        out.append([r,4*r,sum(bool(x)for x in M),sum(bool(x)for x in A),n*n])
    return out
if __name__=='__main__':
    base=Path(__file__).resolve().parent
    target=base/'sharp.json'
    if sys.argv[1:] == ['generate']:
        target.write_text(json.dumps(cert(),separators=(',',':')))
        with (base/'density.csv').open('w')as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('reachable_blocks rank sparse_nnz dense_nnz entries'.split());w.writerows(dense())
    pairs(base.parent);replay(json.loads(target.read_bytes()))
    with (base/'density.csv').open()as f:need([list(map(int,row))for row in list(csv.reader(f))[1:]]==dense())
