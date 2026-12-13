"""Independent exact checker. Python integers, fractions and symbolic differentiation.
No invocation of the discovery executable or its search algorithm.
"""
from fractions import Fraction
from math import prod
import json
def require(b):
 if not b:raise ValueError("rejected")
def integer(s):
 require(type(s)==str and s==str(int(s)) and len(s)<=5000)
 return int(s)
def vector(a):
 require(type(a)==list)
 return [integer(i) for i in a]
def horner(v,n):
 y=0
 for a in reversed(v):y=y*n+a
 return y
def residuals(a,h):
 v=vector(h['v']);require(set(h)=={'form','v'})
 if h['form']=='rec':
  require(2<=len(v)<=33 and v[-1]!=0)
  for i in range(len(a)-len(v)+1):yield i+len(v)-1,sum(x*y for x,y in zip(v,a[i:]))
 elif h['form']=='ratio':
  d=len(v)//2;require(2*d==len(v) and 1<=d<=4 and v[d]>0 and min(v[d:])>=0)
  for n in range(len(a)-1):yield n+1,horner(v[:d],n)*a[n]+horner(v[d:],n)*a[n+1]
 else:raise ValueError('form')
def failure(a,h):
 return next(([n,str(r)] for n,r in residuals(a,h) if r),None)
def scalar(A,x,c,s):
 for _ in range(s):
  yield sum(u*v for u,v in zip(c,x))
  x=[sum(u*v for u,v in zip(r,x)) for r in A]
def product(v,b):
 return [sum(x*y for i,x in enumerate(v) for j,y in enumerate(b) if i+j==k) for k in range(len(v)+len(b)-1)]
def check_seq(x,y,h,proof):
 a=y['terms'];require(len(a)==80 and x['train']==a[:32] and all(type(z)==int for z in a))
 require(not failure(a,h))
 v=vector(h['v']);law=y['law']
 if proof['rule']=='Cayley-Hamilton':
  require(law['type']=='matrix' and h['form']=='rec')
  A,b,c=law['A'],law['x'],law['c'];d=len(A);r=len(v)-1
  require(0<d<=120 and all(len(z)==d and all(type(w)==int for w in z) for z in [b,c]+A))
  witness=list(scalar(A,b,c,d+r))
  require(proof==dict(rule='Cayley-Hamilton',orbit=list(map(str,witness))))
  require(failure(witness,h) is None and witness[:80]==a[:d+r])
 elif proof['rule']=='polynomial':
  require(law['type']=='ratio' and h['form']=='ratio')
  p,q=law['p'],law['q'];k=len(v)//2
  require(p and q and q[0]>0 and min(q)>=0 and all(type(i)==int for i in p+q))
  require(all(horner(q,i)*z==horner(p,i)*t for i,(t,z) in enumerate(zip(a,a[1:]))))
  s=product(v[:k],q);t=product(v[k:],p)
  require(all((s+[0]*len(t))[i]+(t+[0]*len(s))[i]==0 for i in range(max(len(s),len(t)))))
  require(proof==dict(rule='polynomial',left=list(map(str,s)),right=list(map(str,t))))
 else:raise ValueError('unproved')
def check_ode(x,h,proof):
 import sympy as s
 n=len(x['f']);X=s.symbols('x:'+str(n))
 require(h['form']=='poly' and set(h)=={'form','terms','den'})
 b=integer(h['den']);require(b>0)
 def mon(e):
  require(len(e)==n and all(type(d)==int and 0<=d<=3 for d in e) and sum(e)<=3)
  return prod(z**k for z,k in zip(X,e))
 F=[sum(c*mon(e) for c,e in row) for row in x['f']]
 p=sum(integer(c)*mon(e) for c,e in h['terms'])
 q=s.Poly(p,*X)
 require(q.total_degree()>=1)
 d=s.expand(sum(g*s.diff(p,z) for z,g in zip(X,F)))
 if x['goal']=='separate':
  z=[int(p.subs(dict(zip(X,x[k])))) for k in ['u','v']]
  require(d==0 and z[0]!=z[1] and proof==dict(rule='first-integral',numerators=list(map(str,z))))
 elif x['goal']=='decay':
  require(all(sum(e)==2 for e in q.monoms()) and s.expand(d+b*sum(z*z for z in X))==0)
  H=s.hessian(p,X)
  minors=[H[:i,:i].det() for i in range(1,n+1)]
  require(min(minors)>0 and proof==dict(rule='Lyapunov',minors=list(map(str,minors))))
  require(all(g.subs({z:0 for z in X})==0 for g in F))
 else:raise ValueError('unknown goal')
def check(x,y,h,proof):
 require(x['id']==y['id'])
 if x['kind']=='seq':check_seq(x,y,h,proof)
 elif x['kind']=='ode':check_ode(x,h,proof)
 else:raise ValueError('unknown task')
class Replay:
 """Only successful immutable, type-preserving canonical transcripts are cached."""
 def __init__(self):self.seen=set()
 def verify(self,*args):
  t=json.dumps(args,sort_keys=True,separators=(',',':'),allow_nan=False)
  if t not in self.seen:check(*args);self.seen.add(t)
  return True
