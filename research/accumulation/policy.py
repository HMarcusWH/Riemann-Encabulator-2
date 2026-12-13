"""Prediction-only code. No generator, private file or reference argument."""
from fractions import Fraction as Q
import json,subprocess,os
from verify import canonical
def holds(a,p):
 return p and len(p)>1 and len(p)<=17 and p[-1]==1 and all(sum(x*y for x,y in zip(a[i:],p))==0 for i in range(len(a)+1-len(p)))
def bm(x):
 c=[Q(1)];b=[Q(1)];r=0;m=1;d=Q(1)
 for n in range(len(x)):
  v=sum(c[i]*x[n-i] for i in range(r+1))
  if not v:m+=1;continue
  old=c[:];c+=[Q(0)]*max(0,m+len(b)-len(c))
  for i,w in enumerate(b):c[i+m]-=v*w/d
  if r*2<=n:r=n+1-r;b=old;d=v;m=1
  else:m+=1
 return [int(t) for t in c[::-1]] if all(t.denominator==1 for t in c) else []
def pilot(a):
 # rank only, in a finite field. A bad prime may misroute search. It proves nothing.
 p=2147483647;b={}
 for i in range(16):
  v=[u%p for u in a[i:i+16]]
  for j in range(16):
   if not v[j]:continue
   if j not in b:
    u=pow(v[j],-1,p);b[j]=[k*u%p for k in v];break
   u=v[j];v=[(x-u*y)%p for x,y in zip(v,b[j])]
 return len(b)
class Native:
 def __init__(self):
  self.p=subprocess.Popen([os.getenv('ACC_BIN','engine/target/release/accumulate')],stdin=-1,stdout=-1,text=True)
 def call(self,**v):
  self.p.stdin.write(canonical({'arm':'single','input':v})+'\n');self.p.stdin.flush()
  return json.loads(self.p.stdout.readline())
 def close(self):
  self.p.stdin.close()
  if self.p.wait():raise RuntimeError('worker')
def select(state,rank):
 def priority(q):
  wins,calls=state['policy'].get(q['id'],[0,0])
  return (-(wins+1)/(calls+2),-len(q['value']) if q['kind']=='filter' else len(q['value']),q['id'])
 ps=sorted(state['programs'],key=priority)
 support=[q for q in ps if q['kind']=='support' and q['value'][-1]==rank]
 filters=[q for q in ps if q['kind']=='filter' and len(q['value'])<=rank]
 first=support[:2]+filters[:2]
 return (first+[q for q in support[2:]+filters[2:]])[:4]
def symbolic(a,r,plan):
 import sympy as s
 trace=[]
 for p in plan:
  f=p['value']
  if p['kind']=='filter':
   y=[sum(a[i+j]*x for j,x in enumerate(f)) for i in range(33-len(f))]
   k=r-len(f)+1;mat=s.Matrix([y[i:i+k+1] for i in range(len(y)-k)])
  else:mat=s.Matrix([[a[i+j] for j in f]for i in range(32-r)])
  basis=mat.nullspace();trace.append(p['id'])
  for v in basis[::-1]:
   if not v[-1]:continue
   b=[z/v[-1] for z in v]
   if not all(t.is_Integer for t in b):continue
   h=[0]*(r+1)
   if p['kind']=='filter':
    for i,z in enumerate(f):
     for j,t in enumerate(b):h[i+j]+=z*int(t)
   else:
    for i,z in zip(f,b):h[i]=int(z)
   if holds(a,h):return h,trace
 return [],trace
def predict(a,state,worker,mode):
 out=dict(v=[],via='miss',calls=[],reads=0,ops=0,peak=0,rank=0,kernels=0,trial=[],error=None)
 for fact in state['facts']:
  out['reads']+=1
  if holds(a,fact['v']):
   out.update(v=fact['v'],via=fact['id']);return out
 prog=state['programs']
 r=pilot(a) if prog else 0;out['rank']=r
 plan=select(state,r) if r>8 else []
 if mode in ('D','mirror','BM'):
  b,trace=symbolic(a,r,plan) if plan else ([],[])
  out.update(calls=trace,kernels=len(trace))
  if b:out.update(v=b,via=trace[-1]);return out
  if mode=='mirror' and r>12:return out
  out.update(v=bm(a),via='BM');return out
 v=dict(kind='seq',train=list(map(str,a)))
 if mode=='wide':v.update(kind='machine',wide=True)
 elif prog:
  v.update(kind='machine',rank=max(1,r),programs=[dict(p,value=list(map(str,p['value'])) if p['kind']=='filter' else p['value'])for p in plan])
 z=worker.call(**v);h=z['answer'];tr=z['trials']
 out.update(ops=z['ops'],peak=z['bits'],kernels=len(tr),error=z['error'],trial=[[t['trial'],t['nullity']]for t in tr],calls=[p['id']for p in plan if any(p['id'] in t['trial']for t in tr)])
 if h and h['form']=='rec':out.update(v=list(map(int,h['v'])),via=h.get('via','direct'))
 elif h:out.update(error='ratio-outside-objective',rejected=h)
 return out
