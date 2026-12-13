"""Compare fresh native builds with the archived matrices. Use Python 3.12."""
from pathlib import Path
import statistics as st
import csv
d=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('assertions required')
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def stable(r):return {k:v for k,v in r.items() if not k.endswith('_ns')}
n=0
for series in ['primary','confirm']:
    for bank in ['control','science']:
        a,b=[p/'evidence'/bank for p in [d/series,d.parent/('' if series=='primary' else series)]]
        assert (a/'certificates.json').read_bytes()==(b/'certificates.json').read_bytes()
        left,right=([stable(r) for r in rows(p/'raw.csv')] for p in [a,b])
        assert left==right
        n+=len(left)
        print(series,bank,len(left),'exact deterministic records')
assert n==6048
for filename in ['cases.csv','order-results.json']:
    assert (d/filename).read_bytes()==(d.parent/filename).read_bytes()
for lane in (d.parent,d):
    ratios=[]
    for run in ['1','2']:
        z={(q['id'],q['method']):q for q in rows(lane/'timings.csv') if q['bank']=='confirm-control' and q['run']==run}
        rr={i:int(t['whole_ns'])/min(int(z[i,m]['whole_ns']) for m in ['plain','partition'] if z[i,m]['status']=='ok') for (i,f),t in z.items() if f=='portfolio'}
        assert len(rr)==56
        ratios.append(rr)
    wins=sum(max(x[i] for x in ratios)<1 for i in ratios[0])
    print('original' if lane==d.parent else 'fresh', [st.median(x.values()) for x in ratios],'paired wins',wins)
