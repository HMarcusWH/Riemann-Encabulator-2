from search import *
from collections import Counter
from statistics import median as m
import csv
R=load('data/registry.json');P=load('data/predictions.json');S=load('data/search-times.json');T={q['key']:q for q in load('data/proof-times.json')};F=load('data/followup.json')
U={x['id']:x for x in load('data/public.json')};V={x['id']:x for x in load('data/private.json')}
rows=[];select=lambda a:[q for q in R.values() if q['arm']==a]
for k,v in R.items():
 a=v['arm'];i=v['id'];y=V[i]
 u={j:v[j] for j in ['arm','id','kind','domain','family','split','category','status','copied','hit','bytes']}
 u['description']=y['description']
 for field in ['construction','verify','cache']:u[field]=m(T[k][field]) if T[k][field] else None
 for field in ['wall','core']:
  q=[r[field] for r in S if r['id']==i and r['arm']==a];u[field]=m(q) if q else None
 for field in ['ops','bits']:u[field]=P.get(k,{}).get(field)
 u['attempts']=len(P[k]['trials']) if k in P else None
 u['time']=sum(u[z]or 0 for z in ['wall','construction','verify']) if u['wall'] else None
 rows.append(u)
with open('data/outcomes.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for a in ['native','single','plain','sympy','hybrid','claim','cold','assisted','transfer']:
 r=[q for q in rows if q['arm']==a];print(a,Counter(q['status']for q in r),[(z,m([q[z] for q in r if q[z]is not None]or [0])) for z in ['core','wall','ops','bits','attempts','bytes','construction','verify','cache','time']])
b=load('data/bm.json');print('BM',Counter(q['status'] for q in b.values()),m(j[1]for j in load('data/bm-times.json')))
n=[q for q in rows if q['arm']=='native'];print('time by kind')
for kind in ['ode','seq','any']:
 q=[r for r in n if (r['kind']==kind or kind=='any')and r['status']=='proved']
 print(kind,len(q),[m([r[j] for r in q])for j in ['bytes','construction','verify','cache','wall','time']])
print('peak',*[max(q[j]for q in n)for j in ['ops','bits','time','bytes']])
print('wins',[(a,sum(t['time']<next(z['time'] for z in rows if z['arm']==a and z['id']==t['id']) for t in n))for a in ['single','plain','sympy','hybrid']])
print('transfer')
for t in load('data/transfer.json'):
 i=t['id'];z=next(q for q in n if q['id']==i);print(i[:4],t['attempts'],m(t['ns']),z['attempts'],z['wall'],z['core'])
print('mutants',len(load('data/mutations.json')),len(load('data/dependencies.json')),len(load('data/counterexamples.json')))
print('ode timing',[m([z['ns'] for z in load('data/followup-times.json') if z['mode']==k]) for k in ['sparse','sympy']])
print('error',[(k,q['error'])for k,q in P.items() if q.get('error')])
print('ratios',Counter(str(q['proof']['rule'])for q in select('native') if q['proof']))
print('phase',[(a['id'][:4],a['status'],a['copied'])for a in select('native') if a['id']in load('data/cold.json')])
print('excl',[(d,q['id'][:4])for q in select('claim') if (d:=q['witness'])])
print('spectral',load('spectral/evidence/cert.json').keys())
