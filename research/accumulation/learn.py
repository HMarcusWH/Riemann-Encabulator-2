"""Independent state per arm. No dependency on private reference polynomials."""
from policy import *
from verify import program,need,digest,validate
from time import perf_counter_ns as clock
import sympy as s,copy,itertools
def initial():return dict(facts=[],programs=[],policy={},sources={})
def construct(x,v):
 b=x['x'][:];A=x['A'];c=x['c'];d=len(c);r=len(v)-1
 s0=[]
 for i in range(32):
  s0.append(sum(a*j for a,j in zip(c,b)));b=[sum(u*z for u,z in zip(row,b))for row in A]
 D=s.Matrix([s0[i:i+r] for i in range(r)]).det(method='domain-ge')
 return dict(id=x['id'],problem=digest([x['id'],A,x['x'],x['c'],s0]),law=v,det=str(D),
   residuals=[sum(q*j for q,j in zip(v,s0[i:])) for i in range(d)])
def judge(x,proposal):
 v=proposal['v'];pr=None;ok=False;err=None;start=clock()
 if v:
  try:pr=construct(x,v)
  except Exception as e:err=str(e)
 mid=clock()
 if pr:
  try:ok=validate(x,v,pr)
  except ValueError:err='certificate'
 return dict(ok=ok,proof=pr,reason=err),[mid-start,clock()-mid]
def induced(fid,v):
 def emit(kind,value,scale):return dict(id=digest([kind,fid,value,scale])[:16],kind=kind,value=value,scale=scale,source=fid)
 r=len(v)-1
 if r<16:yield emit('filter',v,1)
 for k in range(1,16//r+1):
  support=[i*k for i,w in enumerate(v) if w]
  if 2<=len(support)<r*k+1:yield emit('support',support,k)
def qualify(p,st,eng,arm):
 # A nonzero monic q defines an infinite integer orbit with companion update.
 # Check the actual instruction on a fresh impulse orbit before admitting it.
 program(p,st['sources'])
 v=p['value']
 if p['kind']=='support':
  q=[0]*(v[-1]+1)
  for j in v:q[j]=1
 else:
  q=[-2*v[0]]+[v[i-1]-2*v[i] for i in range(1,len(v))]+[v[-1]]
 r=len(q)-1;a=[0]*(r-1)+[1]
 for _ in range(32-r):a.append(-sum(x*y for x,y in zip(q,a[-r:])))
 if arm=='D':g,trace=symbolic(a,r,[p])
 else:
  v=list(map(str,v)) if p['kind']=='filter' else v
  o=eng.call(kind='machine',train=list(map(str,a)),rank=r,programs=[dict(p,value=v)],probe=True)
  g=list(map(int,(o['answer'] or {}).get('v',[])));trace=[(o['answer']or{}).get('via')]
 need(g==q and trace==[p['id']])
 return digest([a,q])
def evolve(st,arm,g,results,eng):
 t=copy.deepcopy(st);log=[]
 if arm=='A':return initial(),log
 for k,z in results.items():
  for key in z['calls']:
   a=t['policy'][key];a[1]+=1
   if z['ok'] and z['via']==key:a[0]+=1
  if not z['ok']:continue
  v=z['v'];source=arm+'-'+k
  if any(f['v']==v for f in t['facts']):continue
  fid='L'+digest([arm,source,v])[:15];t['sources'][fid]=v
  t['facts'].append(dict(id=fid,v=v,from_case=k,via=z['via'],admit=g))
  log.append(dict(registered=fid,origin=source))
  if arm not in ('C','D'):continue
  for p in induced(fid,v):
   group=[w for w in t['programs']if w['kind']==p['kind']]
   if len(group)>=128 or any(w['value']==p['value'] for w in group):
    log.append(dict(skipped=p['id'],cause='capacity' if len(group)>=128 else 'duplicate',source=fid));continue
   try:test=qualify(p,t,eng,arm)
   except (ValueError,KeyError,TypeError) as e:
    log.append(dict(failed=p,reason=str(e)));continue
   log.append(dict(admitted=p['id'],source=fid,test=test))
   t['programs'].append(p);t['policy'][p['id']]=[0,0]
 for p in t['programs']:program(p,t['sources'])
 return t,log
def amputate(st,code):
 t=copy.deepcopy(st)
 if code=='no-policy':t['policy']={p['id']:[0,0]for p in t['programs']}
 elif code=='no-lookup':t['facts']=[]
 elif code=='no-knowledge':return initial()
 elif code.startswith('ancestor-'):
  banned={code[9:]}
  for f in t['facts']:
   if f['via'] in banned:banned.add(f['id'])
   if f['id'] in banned:banned.update(p['id'] for p in t['programs'] if p['source']==f['id'])
  t['facts']=[f for f in t['facts'] if f['id'] not in banned]
  t['programs']=[p for p in t['programs'] if p['id'] not in banned]
  t['sources']={f['id']:f['v'] for f in t['facts']}
 elif code.startswith('drop-'):t['programs']=[p for p in t['programs'] if p['id']!=code[5:]]
 else:t['programs']=[p for p in t['programs']if p['kind']!=code[3:] and code!='no-programs']
 t['policy']={p['id']:t['policy'][p['id']] for p in t['programs']}
 return t
