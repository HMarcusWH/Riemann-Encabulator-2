"""Exploratory follow-up. Stand-alone sparse integer Lie checker, representation rank and symbolic refinement."""
from score import *
from collections import defaultdict
def sparse_check(x,h,p,cap=3):
 n=len(x['f']);D=defaultdict(int);H=[[0]*n for _ in range(n)];values=[0,0]
 def term(c,p):
  require(len(p)==n and all(type(i)==int and 0<=i<=cap for i in p) and sum(p)<=cap and type(c)==int)
 from verify import integer
 b=integer(h['den']);require(b>0 and h['form']=='poly' and set(h)=={'form','den','terms'})
 for c,v in h['terms']:
  c=integer(c);term(c,v)
  for j,g in enumerate(x['f']):
   if not v[j]:continue
   for a,e in g:
    term(a,e);z=[l+r for l,r in zip(e,v)];z[j]-=1;D[tuple(z)]+=v[j]*a*c
  if x['goal']=='decay':
   require(sum(v)==2)
   i,j=[k for k,d in enumerate(v) for _ in range(d)]
   H[i][j]+=c;H[j][i]+=c
  else:
   for j,k in enumerate(['u','v']):values[j]+=c*prod(z**d for z,d in zip(x[k],v))
 if x['goal']=='decay':
  for i in range(n):
   e=[0]*n;e[i]=2;D[tuple(e)]+=b
   require(all(sum(v)>0 for c,v in x['f'][i]))
  # fraction-free symmetric elimination, pivots equal successive leading minors
  last=1;M=[]
  for i in range(n):
   b=H[i][i];require(b>0);M.append(str(b))
   for j in range(i+1,n):
    for k in range(i+1,n):
     H[j][k],rem=divmod(b*H[j][k]-H[j][i]*H[i][k],last);require(rem==0)
   last=b
  require(p==dict(rule='Lyapunov',minors=M))
 else:require(x['goal']=='separate' and values[0]!=values[1] and p==dict(rule='first-integral',numerators=list(map(str,values))))
 require(not any(D.values()))
def poly(x,h):
 X=s.symbols('x:'+str(len(x['f'])))
 f=lambda terms:sum(int(c)*prod(z**d for z,d in zip(X,v)) for c,v in terms)
 return X,f(h['terms']),list(map(f,x['f']))
def gradients(x,h):
 X,p,_=poly(x,h)
 g=[s.Poly(s.diff(p,z),*X).as_dict() for z in X]
 A=s.Matrix([[a.get(r,0) for a in g] for r in sorted(set().union(*g))])
 I=A.T.rref()[1];J=A.rref()[1]
 return dict(n=len(X),degree=int(s.total_degree(p)),rank=len(I),rows=A.tolist().__str__(),minor=str(A.extract(I,J).det()),I=I,J=J,formula=str(p))
def search_lie(x,degree):
 X,_,f=poly(x,dict(terms=[]))
 m=sorted([p for p in s.polys.monomials.itermonomials(X,degree) if p!=1],key=lambda p:(s.total_degree(p),str(p)))
 A=[s.Poly(sum(g*s.diff(t,z) for g,z in zip(f,X)),*X).as_dict() for t in m]
 M=s.Matrix([[a.get(r,0) for a in A] for r in sorted(set().union(*A))])
 B=M.nullspace()
 for row in B:
  p=sum(a*t for a,t in zip(primitive(row),m))
  h=dict(form='poly',den='1',terms=[[str(c),list(e)] for e,c in s.Poly(p,*X).terms()])
  pr=construct(x,{},h,None)
  if len(set(pr['numerators']))==2:
   sparse_check(x,h,pr,degree);return dict(candidate=h,proof=pr,columns=len(m),nullity=len(B))
 return dict(columns=len(m),nullity=len(B))
def run(folder='data',bank='data'):
 folder=Path(folder);bank=Path(bank)
 U={x['id']:x for x in load(bank/'public.json')};V={x['id']:x for x in load(bank/'private.json')};P=load(bank/'registry.json')
 e=Engine();R={};T=[];t=s.symbols('t')
 for k,x in U.items():
  z=P[k+'/native'];h=z['candidate'];y=V[k]
  if x['kind']=='ode':
   if z['status']=='proved':
    d=R[k]=gradients(x,h);p=z['proof']
    d['permutations']=[]
    X,F,G=poly(x,h)
    for a in permutations(range(len(X))):
     if all(s.expand(g.xreplace(dict(zip(X,[X[j] for j in a])))-G[a[i]])==0 for i,g in enumerate(G)):
      d['permutations'].append(list(a))
    for trial in range(5):
     for mode in ['sparse','sympy'][::(-1)**trial]:
      now=clock()
      if mode=='sparse':sparse_check(x,h,p)
      else:check(x,y,h,p)
      T.append(dict(id=k,trial=trial,mode=mode,ns=clock()-now))
    try:sparse_check(x,mutate(h),p)
    except ValueError:d['reject']=True
    else:raise ValueError('mutation accepted')
   elif x['goal']=='separate':
    R[k]=[]
    for d in [4,5]:
     result=search_lie(x,d)
     R[k].append(result)
     if 'candidate' in result:break
    if y['family']=='Rational obstruction':
     X,_,G=poly(x,dict(terms=[]));q=X[1]/X[0]
     require(s.cancel(sum(g*s.diff(q,z) for z,g in zip(X,G)))==0 and x['u'][0]==0)
     R[k].append({'quotient':str(q),'decision':'reject-domain'})
  elif z['status']=='proved' and h['form']=='rec':
   p=s.Poly(sum(int(a)*t**j for j,a in enumerate(h['v'])),t);orig=p;tr=[]
   for f,m in s.factor_list(p)[1]:
    for _ in range(m):
     q=p.exquo(f)
     if q.degree()==0:continue
     h1=dict(form='rec',v=list(map(str,q.all_coeffs()[::-1])))
     bad=failure(x['train'],h1);tr.append([str(f.as_expr()),bad])
     if bad:break
     p=q
   h1=dict(form='rec',v=list(map(str,p.all_coeffs()[::-1])))
   proof=construct(x,y,h1,e);check(x,y,h1,proof)
   r=len(y['law']['A'])
   # Every lower-degree scalar recurrence must lie in this Krylov-Hankel kernel.
   rank=s.Matrix([x['train'][i:i+r] for i in range(r)]).rank()
   R[k]=dict(orig=int(orig.degree()),final=int(p.degree()),hankel=rank,trials=tr,candidate=h1,proof=proof)
  elif y['family']=='Staircase disruption':
   a=y['terms'];d=next(j for j in range(1,len(a)) if a[j]!=2**j)
   v=mul(mul([-2,1],[-1,1]),[-1]+[0]*(d-1)+[1]);h1=dict(form='rec',v=list(map(str,v)))
   require(failure(a,h1)==None and all(z==2**i+i//d for i,z in enumerate(a)))
   R[k]=dict(period=d,candidate=h1,assumption='a_n=2^n+floor(n/d)')
 e.close()
 dump(folder/'followup.json',R);dump(folder/'followup-times.json',T)
if __name__=='__main__':run(*sys.argv[1:])
