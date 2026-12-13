"""Post-reveal prover and registry builder. Requires frozen predictions."""
from search import *
from verify import require,check,Replay,failure,vector
from itertools import permutations
from math import prod
from statistics import median
import sympy as s,csv
def det(A):
 n=len(A)
 return sum((-1)**sum(a>b for i,a in enumerate(p) for b in p[i+1:])*prod(A[i][j] for i,j in enumerate(p)) for p in permutations(range(n)))
def mul(a,b):
 v=[0]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):v[i+j]+=x*y
 return v
def construct(x,y,h,e):
 if x['kind']=='ode':
  terms=h['terms'];n=len(x['u'])
  if x['goal']=='separate':
   def at(p):return str(sum(int(a)*prod(t**j for t,j in zip(p,r)) for a,r in terms))
   return dict(rule='first-integral',numerators=[at(x[p]) for p in ('u','v')])
  H=[[0]*n for _ in range(n)]
  for c,v in terms:
   i,j=[k for k,u in enumerate(v) for _ in range(u)]
   H[i][j]+=int(c);H[j][i]+=int(c)
  return dict(rule='Lyapunov',minors=[str(det([r[:m] for r in H[:m]])) for m in range(1,n+1)])
 l=y['law'];v=vector(h['v'])
 if l['type']=='matrix' and h['form']=='rec':
  orbit=e.run(dict(kind='orbit',steps=len(l['x'])+len(v)-1,A=l['A'],x=l['x'],c=l['c']))
  if orbit['error']:raise ValueError(orbit['error'])
  return dict(rule='Cayley-Hamilton',orbit=orbit['answer'])
 if l['type']=='ratio' and h['form']=='ratio':
  k=len(v)//2
  return dict(rule='polynomial',left=list(map(str,mul(l['q'],v[:k]))),right=list(map(str,mul(l['p'],v[k:]))))
 return None
def claim(x):return dict(form='rec',v=[str(-z) for z in reversed(x['claim'])]+['1'])
def eq(a,b):
 if not a or a['form']!=b['form'] or len(a['v'])!=len(b['v']):return False
 v=vector(a['v']);w=vector(b['v'])
 return all(i*w[-1]==j*v[-1] for i,j in zip(v,w))
def mutate(h):
 h=copy.deepcopy(h)
 if h['form']=='poly':
  for z in h['terms']:z[0]='0'
 else:h['v'][-1]='0' if h['form']=='rec' else h['v'][-1];h['v']=['0']*len(h['v'])
 return h
def validate_dag(graph):
 seen=set()
 for key,deps in graph:
  require(key not in seen and all(t in seen for t in deps))
  seen.add(key)
def score(folder,root='data'):
 F=Path(folder);F.mkdir(exist_ok=True);root=Path(root)
 U={x['id']:x for x in load(root/'public.json')};V={x['id']:x for x in load(root/'private.json')}
 P=load(root/'predictions.json')
 for a in ['cold','assisted']:
  ai=load(root/(a+'.json'));assert set(ai)=={x['id'] for x in load(root/'subset.json')}
  for k,h in ai.items():P[k+'/'+a]=dict(answer=h)
 for k,x in U.items():
  if 'claim' in x:P[k+'/claim']=dict(answer=claim(x))
 assert set(U)==set(V)
 e=Engine();rows={};times=[];reject=[];witness={};DAG=[];rep=Replay()
 for k in U:DAG.extend([(k+'/input',[]),(k+'/law',[])])
 def add(key,h,src=None):
  k,arm=key.split('/');x=U[k];y=V[k];pr=None
  t0=clock();out='unresolved';err=None;fail=None;hit=False;vt=[];ct=[];hot=[]
  if h:
   try:
    if x['kind']=='seq':fail=failure(y['terms'],h)
    if fail:out='falsified';witness[key]=fail
    else:
     if x['kind']=='seq':hit=True;out='supported'
     for _ in range(3):
      t=clock();pr=construct(x,y,h,e);ct.append(clock()-t)
      if pr is None:break
      t=clock();check(x,y,h,pr);vt.append(clock()-t)
     if pr:
      out='proved';rep.verify(x,y,h,pr)
      for _ in range(3):
       t=clock();rep.verify(x,y,h,pr);hot.append(clock()-t)
   except (ValueError,KeyError,TypeError,IndexError,AttributeError) as ex:
    err=repr(ex)
  elapsed=clock()-t0
  if out=='proved':
   for typo,a,b,c,d in [('answer',x,y,mutate(h),pr),('proof',x,y,h,dict(pr,rule='invalid')),('input',dict(x,id='unbound'),y,h,pr)]:
    try:rep.verify(a,b,c,d)
    except (ValueError,KeyError,TypeError,IndexError):reject.append([key,typo]);continue
    raise AssertionError(key)
  row=dict(id=k,arm=arm,kind=x['kind'],domain=y['domain'],family=y['family'],split=y['split'],category=y['category'],candidate=h,status=out,hit=hit,witness=fail,error=err,proof=pr,bytes=len(encode(dict(h=h,proof=pr)).encode()) if pr else 0,copied='claim' in x and eq(h,claim(x)))
  rows[key]=row
  times.append(dict(key=key,construction=ct,verify=vt,cache=hot,total3=elapsed))
  DAG.append((key+'/proposal',[k+'/input']+([src+'/result'] if src else [])))
  DAG.append((key+'/result',[key+'/proposal',k+'/law']))
  if out=='proved' and h['form']=='rec':
   den=vector(h['v'])[::-1];r=len(den)-1
   num=mul(den,x['train'][:r])[:r]
   row['ogf']=dict(num=list(map(str,num)),den=list(map(str,den)))
   DAG.append((key+'/ogf',[key+'/result']))
 for key in sorted(P):add(key,P[key]['answer'])
 transfer=[]
 lib={}
 for k in sorted(U):
  z=rows[k+'/native']
  if z['status']=='proved' and z['kind']=='seq' and z['split']=='main':
   lib.setdefault(encode(z['candidate']),k)
 for k,y in V.items():
  if y['split']!='transfer' or U[k]['kind']!='seq':continue
  trials=[];choice=None;source=None
  for _ in range(3):
   start=clock();n=0
   for b,j in lib.items():
    n+=1;h=json.loads(b)
    if not failure(U[k]['train'],h):
     choice=h;source=j+'/native';break
   trials.append(clock()-start)
  add(k+'/transfer',choice,source)
  transfer.append(dict(id=k,source=source,attempts=n,ns=trials,library=len(lib)))
 validate_dag(DAG)
 try:validate_dag(DAG+[['cycle',['cycle']]])
 except ValueError:reject.append(['dag','cycle'])
 else:raise AssertionError('cycle accepted')
 for name,obj in [('registry',rows),('proof-times',times),('counterexamples',witness),('dependencies',DAG),('mutations',reject),('transfer',transfer)]:dump(F/(name+'.json'),obj)
 e.close()
if __name__=='__main__':score(*sys.argv[1:])
