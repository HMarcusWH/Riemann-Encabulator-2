"""Read plain polynomial fields, emit raw CLUE output and timings."""
import sys,json,time,resource,math,platform,importlib.metadata
from pathlib import Path
from time import perf_counter_ns as clock

def poly(p):
    q=p.to_sympy()
    return [[list(m),str(a)] for m,a in sorted(q.items()) if a]

def evaluate(data):
    la.__CACHE_FSCS.clear()
    t=clock()
    names=['x'+str(i)for i in range(len(data['x']))]
    R,*v=ring(names,QQ)
    f=[R.zero for _ in v]
    for j,a,m in data['field_terms']:
        f[j]=f[j]+math.prod((v[i]for i in m),start=R(a))
    forms=[sum((a*x for a,x in zip(row,v,strict=True)),start=R.zero)for row in data['C']]
    ic=dict(zip(names,data['x'],strict=True))
    system=clue.FODESystem(f,variables=names)
    built=clock()
    L=system.lumping(forms,method='polynomial',initial_conditions=ic)
    lumped=clock()
    ans=dict(linear=[poly(x)for x in L.old_vars],field=[poly(g)for g in L.equations],
             init=[str(L.ic[y])for y in L.variables])
    end=clock()
    return ans,dict(build_ns=built-t,lump_ns=lumped-built,extract_ns=end-lumped,total_ns=end-t,
                    cache_entries=len(la.__CACHE_FSCS))

if __name__=='__main__':
    source=Path(sys.argv[1]);rep=int(sys.argv[2])
    sys.path[:0]=[str(source),*sys.argv[3:]]
    import clue
    import clue.linalg as la
    from sympy import QQ
    from sympy.polys.rings import ring
    if Path(clue.__file__).resolve()!=source/'clue/__init__.py':raise RuntimeError('CLUE path')
    inputs=json.load(sys.stdin)
    results={};timings=[]
    for sid in sorted(inputs,reverse=rep==2):
        for trial in range(6):
            try:
                result,meter=evaluate(inputs[sid])
            except Exception as error:
                result={'error':repr(error)}
                meter={}
            if result!=results.setdefault(sid,result):raise ValueError('unstable result')
            if trial:timings.append(dict(id=sid,trial=trial,**meter))
    environment=dict(python=platform.python_version(),system=platform.platform(),cpu=platform.machine(),
         versions={k:importlib.metadata.version(k)for k in ('sympy','pyparsing','numpy','scipy','matplotlib','natsort','requests','beautifulsoup4')})
    json.dump(dict(run=rep,environment=environment,results=results,timings=timings,
                  peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),sys.stdout,sort_keys=True)
