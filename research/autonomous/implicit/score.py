"""Post-commit scoring and independent checks."""
from common import *
import check
from collections import Counter,defaultdict
from math import prod
from statistics import median

def cases(path):
    for stamp in ('seal.json','freeze.json'):
        for name,h in read(path/stamp).items():assert digest(path/name)==h
    x=read(path/'public.json.gz')
    a=read(path/'1/predictions.json.gz')
    b=read(path/'2/predictions.json.gz')
    assert a==b
    ref=read(path/'sealed.json.gz')
    assert a.keys()==x.keys()==ref.keys()
    out=[]
    for cid,rows in x.items():
        cert,rank,y=a[cid]
        y=int(y,16)
        assert rank==ref[cid]['rank'] and y==int(ref[cid]['value'],16)
        verify=lambda c,r,v:check.verify(rows,c,r,v)
        assert verify(cert,rank,y)
        for i in range(4):
            z=[*cert]
            z[0]=list(z[0])
            z[0][i]+=1
            assert not verify(z,rank,y)
        assert not verify(cert,rank+1,y)
        assert not verify(cert,rank,y+1)
        assert not verify(cert[:-1],rank,y)
        degree=Counter()
        for p,e,u,v in cert:degree[p]+=e
        out.append(dict(id=cid,label=ref[cid]['label'],m=len(rows),rank=rank,
          input_B=len(encode(rows)),input_bits=sum(abs(t).bit_length()+1 for z in rows for t in z),
          proof_B=len(encode([cert,rank])),answer_bits=y.bit_length(),prime_axes=len(degree),
          polynomial_slots=sum(degree.values())+len(degree),group_slots=len(set(map(tuple,cert))),
          no_factor_bound=prod(c+1 for c in Counter(p**e for p,e,u,v in cert).values()),
          raw_bound=prod(c+1 for c in Counter(tuple(z[:4]) for z in rows).values())))
    out.sort(key=lambda r:(r['m'],r['label']))
    csvout(path/'cases.csv',out)
    print(len(out),'cases correct,',7*len(out),'mutants rejected')
    return out

def score(path):
    data=cases(path)
    agg=[];wins=[]
    for i in (1,2):
        d=path/str(i)
        cols=('id','engine','kind')
        key=lambda z:tuple(z[k] for k in cols)
        peaks={key(r):r['peak_B'] for r in csvin(d/'memory.csv')}
        rows=defaultdict(list)
        for r in csvin(d/'times.csv'):rows[key(r)].append(r)
        assert len(rows)==360
        for k,rs in sorted(rows.items()):
            assert len(rs)==5
            vals={c:median(int(z[c]) for z in rs) for c in ('discovery','init','query','verify','whole')}
            agg.append(dict(run=i,**dict(zip(cols,k)),**vals,min_ns=min(int(z['whole']) for z in rs),
                 max_ns=max(int(z['whole']) for z in rs),peak_B=peaks[k]))
    csvout(path/'summary.csv',agg)
    for r in data:
        row=dict(id=r['id'],m=r['m'],label=r['label'])
        for i in (1,2):
            items=[z for z in agg if z['run']==i and z['id']==r['id']]
            for tag,pred in [('enc',True),('conv',False)]:
                best=min((z for z in items if (z['engine']=='enc')==pred),key=lambda z:z['whole'])
                row[f'{tag}{i}_ns']=best['whole']
                row[f'{tag}{i}']=best['engine']+'_'+best['kind']
            row[f'ratio{i}']=row[f'enc{i}_ns']/row[f'conv{i}_ns']
        row['both']=int(max(row['ratio1'],row['ratio2'])<1)
        wins.append(row)
    csvout(path/'comparison.csv',wins)
    print('Both-run wins',sum(z['both'] for z in wins),'of',len(wins))
if __name__=='__main__':score(Path(sys.argv[1]))
