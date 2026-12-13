"""Exact field and minimum subspace checks. Imports no CLUE code."""
import sys,math,statistics,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from experiment import HERE,require,inputs,commit,freezes,sources,put,get
import sympy as S

def basis(M):
    reduced,pivots=M.rref()
    return reduced[:len(pivots),:]

def reconstruct(q):
    n=len(q['x'])
    X=S.Matrix(S.symbols('u:'+str(n)))
    F=S.zeros(n,1)
    for j,a,indices in q['field_terms']:
        F[j]+=a*math.prod(X[k]for k in indices)
    # No Jacobian data read from the original banks.
    J=F.jacobian(X)
    D={}
    for (i,j),e in J.todok().items():
        for m,c in S.Poly(e,*X,domain='QQ').terms():
            if m not in D:D[m]=S.zeros(n)
            D[m][i,j]=c
    C=S.Matrix(q['C'])
    W=basis(C);path=[W.rows]
    while True:
        T=basis(S.Matrix.vstack(W,*(W*D[m]for m in sorted(D))))
        if T==W:break
        require(T.rows>W.rows,'closure stalled')
        W=T;path.append(W.rows)
    return X,F,C,W,path,len(D)

def rational(v):
    require(isinstance(v,str)and re.fullmatch('-?[0-9]+(/[1-9][0-9]*)?',v),'rational')
    return S.Rational(v)

def decode(p,V):
    e=S.S.Zero
    for m,c in p:
        require(len(V)==len(m) and all(type(a)==int and a>=0 for a in m),'monomial')
        e+=rational(c)*math.prod(x**a for x,a in zip(V,m))
    return e

def certify(q,guess):
    X,F,C,W,path,count=reconstruct(q)
    report=dict(rank=W.rows,closure_path=path,coefficients=count)
    if 'error' in guess:return dict(**report,error=guess['error'])
    # Recover the actual CLUE map and check it is homogeneous linear.
    forms=S.Matrix([decode(p,X)for p in guess['linear']])
    L=forms.jacobian(X)
    require(not L.free_symbols and forms==L*X,'map')
    require(L.rows==W.rows and basis(L)==W,'minimum')
    p=L.rref()[1]
    H=S.zeros(L.cols,L.rows)
    inv=L[:,list(p)].inv()
    for i,j in enumerate(p):H[j,:]=inv[i,:]
    require(L*H==S.eye(L.rows),'right inverse')
    require(C*H*L==C,'observable')
    Y=S.Matrix(S.symbols('z:'+str(W.rows)))
    g=S.Matrix([decode(row,Y)for row in guess['field']])
    y0=S.Matrix([rational(v)for v in guess['init']])
    # Check full multivariate identities, never numerically sample points.
    def field_ok(G):
        substituted=G.xreplace(dict(zip(Y,L*X)))
        return G.rows==L.rows and all(S.expand(e)==0 for e in L*F-substituted)
    def state_ok(y):return y==L*S.Matrix(q['x'])
    require(field_ok(g) and state_ok(y0),'field or initial condition')
    require(all(S.expand(e)==0 for e in g-L*F.xreplace(dict(zip(X,H*Y)))),'reduced field')
    altered=g.copy();altered[0]+=1
    bad=y0.copy();bad[0]+=1
    require(not field_ok(altered)and not state_ok(bad),'negative control')
    return dict(**report,observable_recovery=(C*H).tolist(),zero_field=all(x==0 for x in g),
               field_verified=True,initial_verified=True,mutations_rejected=2)

def audit(out):
    require(get(out/'freeze.json')==freezes(out),'frozen results')
    require(get(out/'commit.json')==commit(out),'input commitment')
    projected=get(out/'inputs.json')
    require(projected==inputs(),'extraction')
    passes=[get(out/f'pass{i}.json')for i in (1,2)]
    require(passes[0]['results']==passes[1]['results'],'pass agreement')
    require(set(passes[0]['results'])==set(projected),'coverage')
    for rep,p in enumerate(passes,1):
        require(p['run']==rep and len(p['timings'])==30,'run')
        require([v['id']for v in p['timings']]==[k for k in sorted(projected,reverse=rep==2)for _ in range(5)],'order')
    checks={k:certify(q,passes[0]['results'][k])for k,q in projected.items()}
    # Consult rank labels only after checking independently.
    labels={a['id']:(bank.stem,a['name'],a['rank'])for bank,f in sources()for a in get(f)if a['id']in checks}
    report={}
    for k,q in sorted(projected.items(),key=lambda z:len(z[1]['x'])):
        bank,name,expected=labels[k]
        require(checks[k]['rank']==expected,'label')
        rec=dict(bank=bank,name=name,n=len(q['x']),**checks[k])
        if 'error'not in rec:
            rec['observable_recovery']=[list(map(str,r))for r in rec['observable_recovery']]
            rec['medians_ns']=[]
            for p in passes:
                values=[v for v in p['timings']if v['id']==k]
                require([v['trial']for v in values]==[1,2,3,4,5],'trial coverage')
                for v in values:
                    require(v['cache_entries']==1,'unexpected cache state')
                    require(v['build_ns']+v['lump_ns']+v['extract_ns']==v['total_ns'],'phase sum')
                rec['medians_ns'].append({m:statistics.median(v[m]for v in values)for m in ('build_ns','lump_ns','extract_ns','total_ns')})
        print(name,rec['n'],'->',expected,rec.get('error',rec.get('zero_field')),rec['closure_path'],rec.get('medians_ns'))
        report[k]=rec
    return dict(cases=report,peak_kib=[p['peak_kib']for p in passes])

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    summary=audit(out)
    if len(sys.argv)==3 and sys.argv[2]=='--save':put(out/'summary.json',summary)
    if (out/'summary.json').exists():require(get(out/'summary.json')==summary,'summary')
    print('Verified',len(summary['cases']),'symbolic ranks,',sum(r.get('field_verified',False)for r in summary['cases'].values()),'reduced fields and initial states.')
