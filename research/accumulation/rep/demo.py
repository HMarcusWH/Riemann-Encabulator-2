import sys,os,subprocess,copy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from learn import *
from check import check
def words(A,C):
 Q=[];tags=[];ranks=[];todo=[(C[i,:],i,[])for i in range(C.rows)]
 while todo:
  continuations=[]
  for v,i,w in todo:
   new=s.Matrix.vstack(*(Q+[v]))
   if new.rank()==len(Q):continue
   tags.append([i,w]);Q.append(v)
   for j,T in enumerate(A):continuations.append((v*T,i,w+[j]))
  ranks.append(len(Q));todo=continuations
 return tags,ranks,s.Matrix.vstack(*Q)
def run():
 e=Native();root=Path(__file__).resolve().parent
 st=json.loads((root/'../run/original/G10.json').read_text())['C']
 out=[];times=[]
 for n in range(3,7):
  x=s.Matrix(s.symbols('x:'+str(n)));B=[x[i]*x[j]for j in range(n)for i in range(j+1)]
  coef=lambda h:[s.Poly(h,*x).coeff_monomial(b)for b in B]
  P=s.eye(n)[[n-1]+list(range(n-1)),:];D=s.eye(n);D[0,0]=-1
  T=s.eye(n);T[0,1]=1
  for typ,pair,fs in [('energy',[P,D],[sum(z**2 for z in x)]),('position',[P,D],[x[0]**2]),('coupled',[P,T],[x[0]**2]),('simultaneous',[P,D],[sum(z**2 for z in x),x[0]*x[1]])]:
   assert pair[0]*pair[1]!=pair[1]*pair[0]
   a=clock()
   A=[s.Matrix([coef(b.xreplace(dict(zip(x,M*x))))for b in B])for M in pair];C=s.Matrix([coef(f)for f in fs])
   # Independently confirm the lift as a symbolic identity.
   for M,N in zip(pair,A):
    need(all(s.expand(y-b.subs(dict(zip(x,M*x)),simultaneous=True))==0 for b,y in zip(B,N*s.Matrix(B))))
   cast=lambda M:[[str(z)for z in r]for r in M.tolist()]
   obj=dict(n=len(B),bits=16384,route='krylov',x=['1']*len(B),C=cast(C),A=list(map(cast,A)))
   b=clock();r=json.loads(subprocess.check_output([os.environ.get('PR22','rep/core/target/release/blind-quotient')],input=(canonical(obj)+'\n').encode()))
   c=clock();tags,ranks,Q=words(A,C);d=clock()
   cert=r['cert'];minor=check(A,C,cert,tags)
   bad=copy.deepcopy(cert);bad['G'][0][0][1][0]=str(int(bad['G'][0][0][1][0])+1)
   try:check(A,C,bad,tags);raise RuntimeError('mutation accepted')
   except ValueError:pass
   # Hessian rows generate the gradients of the entire word family.
   H=s.Matrix.vstack(*(s.hessian(y,x)for y in Q*s.Matrix(B)))
   grad=H.rank()
   v=s.Matrix([b.subs(dict(zip(x,range(1,n+1))))for b in B]);seq=[]
   for j in range(32):seq.append(int((C*v)[0]));v=A[0]*v
   raw=predict(seq,st,e,'C');g=predict(seq,dict(st,facts=[f for f in st['facts'] if len(f['v'])==pilot(seq)+1]),e,'C');need(holds(seq,g['v']) and len(g['v'])-1<=n and s.Matrix([seq[i:i+len(g['v'])-1] for i in range(len(g['v'])-1)]).det()!=0)
   # P^n=I proves every tested residual repeats, so the restriction is universal.
   need(A[0]**n==s.eye(len(B)))
   out.append(dict(n=n,kind=typ,lift=len(B),basis=cert,minor=minor,rank=ranks[-1],gradient_rank=grad,horizons=ranks,words=tags,unguarded=raw,receipt=g))
   times.append([n,typ,b-a,c-b,r['closure_ns'],d-c,clock()-d])
 e.close()
 return out,times
if __name__=='__main__':
 R,T=run();root=Path(__file__).parent
 if 'write' in sys.argv:
  for name,v in [('results',R),('times',T)]:(root/(name+'.json')).write_text(canonical(v)+'\n')
 else:need(json.loads((root/'results.json').read_text())==R)
 print([(r['kind'],r['n'],r['rank'],r['gradient_rank'])for r in R])
