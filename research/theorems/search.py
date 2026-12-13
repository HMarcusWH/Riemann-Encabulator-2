"""Blind search driver. This module has no answer loader."""
from pathlib import Path
from time import perf_counter_ns as clock
import json,os,subprocess,sys,copy,resource,hashlib
from math import gcd,lcm
from functools import reduce
from itertools import product
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(encode(x).encode()).hexdigest()
def dump(f,x):Path(f).write_text(encode(x)+'\n')
def load(f):return json.loads(Path(f).read_text())
def wire(x):
 x=copy.deepcopy(x)
 for k in ['train','x','c','u','v']:
  if k in x: x[k]=list(map(str,x[k]))
 for k in ['rows','A']:
  if k in x:x[k]=[list(map(str,r)) for r in x[k]]
 if 'f' in x:x['f']=[[[str(c),e] for c,e in line] for line in x['f']]
 return x
class Engine:
 def __init__(self):
  self.p=subprocess.Popen([os.environ.get('THEOREM_BIN','engine/target/release/theorem-lab')],stdin=-1,stdout=-1,text=True)
 def run(self,x,arm='native'):
  self.p.stdin.write(encode(dict(input=wire(x),arm=arm))+'\n');self.p.stdin.flush()
  return json.loads(self.p.stdout.readline())
 def close(self):
  self.p.stdin.close();assert self.p.wait()==0
def primitive(v):
 a=[int(x*lcm(*(int(t.q) for t in v))) for x in v];d=gcd(*a);return [x//d for x in a]
def sym(x):
 import sympy as s
 tr=[]
 def null(A,name):
  B=A.nullspace()
  tr.append([name,A.rows,A.cols,len(B)])
  return [primitive(y) for y in B]
 def seq(a):
  def lag(a,r,tag):
   b=null(s.Matrix([a[i:i+r+1] for i in range(len(a)-r)]),tag+str(r))
   return next((v for v in b[::-1] if v[-1]),None)
  def rec(v):return dict(form='rec',v=list(map(str,v)))
  def mult(v,w):
   p=[0]*(len(v)+len(w)-1)
   for i,u in enumerate(v):
    for j,z in enumerate(w):p[i+j]+=u*z
   return [i//gcd(*p) for i in p]
  for r in range(1,9):
   v=lag(a,r,'shift')
   if v:return rec(v)
  for d in range(1,5):
   A=s.Matrix([[k*i**j for k in a[i:i+2] for j in range(d)] for i in range(len(a)-1)])
   for v in null(A,'ratio'+str(d-1)):
    if v[d]>0 and min(v[d:])>=0:return dict(form='ratio',v=list(map(str,v)))
  y=a;p=[1]
  for _ in range(2):
   y=[z-w for z,w in zip(y[1:],y)];p=mult(p,[-1,1])
   v=lag(y,8,'difference')
   if v:return rec(mult(v,p))
  u=lag(a[::2],7,'even');v=lag(a[1::2],7,'odd')
  if u and v:return rec([q for h in (u if u==v else mult(u,v)) for q in [h,0]][:-1])
 def ode():
  n=len(x['f']);X=s.symbols('x:'+str(n))
  def mon(e):return s.prod(z**i for z,i in zip(X,e))
  f=[sum(c*mon(e) for c,e in row) for row in x['f']]
  decay=x['goal']=='decay'
  for d in ([2] if decay else [1,2,3]):
   E=sorted([e for e in product(range(d+1),repeat=n) if (sum(e)==2 if decay else 0<sum(e)<=d)],key=lambda e:(sum(e),e[::-1]))
   ms=[mon(e) for e in E]
   D=[s.Poly(sum(g*s.diff(p,z) for z,g in zip(X,f)),*X).as_dict() for p in ms+[]]
   if decay:D.append(s.Poly(sum(z*z for z in X),*X).as_dict())
   A=s.Matrix([[g.get(e,0) for g in D] for e in sorted(set().union(*D))])
   if not A.rows:A=s.zeros(1,len(D))
   for v in null(A,'lie'+str(d)):
    p=sum(a*z for a,z in zip(v,ms))
    if (v[-1]!=0 if decay else p.subs(dict(zip(X,x['u'])))!=p.subs(dict(zip(X,x['v'])))):
     return dict(form='poly',terms=[[str(c),list(e)] for c,e in zip(v,E) if c],den=str(v[-1] if decay else 1))
 start=clock();a=seq(x['train']) if x['kind']=='seq' else ode()
 return dict(answer=a,trials=tr,error=None,ns=clock()-start)
def hybrid(x,e):
 # Escalate abstentions to exact symbolic rational generating function guessing.
 z=e.run(x)
 if z['answer'] or x['kind']!='seq':return z
 import sympy as s
 from sympy.concrete.guess import guess_generating_function_rational
 start=clock();t=s.Symbol('t')
 try:
  h=guess_generating_function_rational(x['train'],t)
  if h is not None:
   p,q=map(lambda v:s.Poly(v,t),s.fraction(s.cancel(h)))
   r=max(int(p.degree())+1,int(q.degree()))
   if 0<r<=16:
    v=primitive([q.nth(i) for i in reversed(range(r+1))])
    z['answer']=dict(form='rec',v=list(map(str,v)))
 except Exception as a:z['error']=str(a)
 z['trials'].append({'trial':'guess_generating_function_rational'})
 z['ns']+=clock()-start
 return z
def run(pub,out):
 import sympy
 out=Path(out);out.mkdir(exist_ok=True)
 xs=load(pub);e=Engine();arms=['native','single','plain','sympy','hybrid']
 rows=[];results={}
 for rep in range(3):
  for x in xs[::1 if rep%2==0 else -1]:
   for arm in arms[rep:]+arms[:rep]:
    start=clock()
    r=sym(x) if arm=='sympy' else hybrid(x,e) if arm=='hybrid' else e.run(x,arm)
    wall=clock()-start
    rows.append(dict(id=x['id'],arm=arm,rep=rep,wall=wall,core=r.pop('ns')))
    key=x['id']+'/'+arm
    if key in results:assert r==results[key]
    else:results[key]=r
 e.close()
 assert len(results)==len(xs)*len(arms)
 dump(out/'predictions.json',results);dump(out/'search-times.json',rows)
 dump(out/'memory.json',dict(driver_kib=resource.getrusage(0).ru_maxrss,worker_kib=resource.getrusage(-1).ru_maxrss,sympy=sympy.__version__))
 subset=sum([sorted((x for x in xs if x['kind']==k),key=lambda x:x['id'])[:n] for k,n in [('seq',6),('ode',2)]],[])
 dump(out/'subset.json',subset);dump(out/'hints.json',{x['id']:results[x['id']+'/native']['answer'] for x in subset})
 print(len(xs),sha(results))
if __name__=='__main__':run(*sys.argv[1:])
