"""Independent finite checker. Only exact Python integers and fractions. No native worker calls."""
from pathlib import Path
import hashlib,json
from fractions import Fraction as F
from math import comb
D=Path(__file__).resolve().parent
H=3*10**12
def need(b):
 if not b:raise ArithmeticError('Invalid spectral certificate')
def pack(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()
def gate(p):
 # Expand P(1+t), remove the t-adic order, translate back.
 need(type(p)==list and 0<len(p)<=17 and all(type(x)==int for x in p) and p[-1]==1)
 t=[sum(comb(k,j)*a for k,a in enumerate(p) if k>=j)for j in range(len(p))]
 q=next(k for k,x in enumerate(t) if x);u=t[q:]
 b=[sum(comb(k,j)*a*(-1)**(k-j) for k,a in enumerate(u) if k>=j)for j in range(len(u))]
 W=sum(i*abs(a)*2**(i-1) for i,a in enumerate(b) if i)
 A=sum(abs(a)*F(3,2)**i for i,a in enumerate(p))
 return [q,abs(u[0]),W,str(F(11,50)*A*A),4*((q+1)*abs(u[0])+4*W)<=H*abs(u[0])]
def check_law(p,rec,B):
 q,m,w,b,ok=gate(p)
 need(rec['gate']==[q,m,w,b,ok])
 if not ok:
  need(rec=={'gate':[q,m,w,b,ok]});return
 f=[0]*(2*len(p)-1)
 for i,a in enumerate(p):
  for j,c in enumerate(p):f[len(p)-1+i-j]+=a*c
 x=B['bounds'][1:]
 y=[[sum(k*t[end^(k<0)] for t,k in zip(x[i:],f)) for end in (0,1)] for i in range(len(x)-len(f)+1)]
 high=max(abs(a) for row in y for a in row)
 expect=dict(gate=[q,m,w,b,ok],taps=f,n=len(y),hash=pack(y),max_abs=high,within=high<=F(b)*B['den'])
 need(pack(rec)==pack(expect))
# Independent Gaussian arithmetic using rational matrices.
def mult(u,v):return(u[0]*v[0]-u[1]*v[1],u[0]*v[1]+u[1]*v[0])
def power(x,a):
 z=(1,0)
 while a:
  if a&1:z=mult(z,x)
  x=mult(x,x);a//=2
 return z
def entry(m,n,d,weights):
 s,points=m;z=[(F(a,s),F(b,s))for a,b in points];R=max(a*a+b*b for a,b in z)
 K=len(points);M=F(24*(n+K),K)**K
 need(R>=1 and len(z)==len(weights) and all(w>0 for w in weights))
 terms=[sum(w*power(site,j*d)[0]for site,w in zip(z,weights)) for j in range(n,n+K)]
 need(all(sum(w*power(site,j*d)[1] for site,w in zip(z,weights))==0 for j in range(n,n+K)))
 ok=[a*a*M*M>=min(weights)**2*R**(j*d) for j,a in enumerate(terms,n)]
 need(any(ok))
 return [ok.index(True),terms[0]==0,pack([str(t) for t in terms])]
def square(p,x):
 a=b=0
 for c in p[::-1]:
  a,b=mult((a,b),x);a+=c
 return a*a+b*b
def controls():
 # One unnormalized Cayley quartet at p = 1/4+5i and its reflections.
 # P(X)=409X²−770X+425 vanishes at both exterior sites.
 p=[425,-770,409]
 a,b=F(385,409),F(160,409)
 need(a*a+b*b>1 and square(p,(a,b))==0 and square(p,(a,-b))==0)
 scale=H+5
 u=16*scale**2
 q=[u+25,-2*(u-15),u+9]
 z=((F(u-15,u+9)),F(32*scale,u+9))
 need(square(q,z)==0 and sum(t*t for t in z)>1)
 # q is nonmonic, the same budget rejects the primitive integer polynomial
 need(4*(1+4*(abs(q[1])+4*abs(q[2]))/F(abs(sum(q))))>H)
 return dict(low=p,high=q)
def main():
 data=json.loads((D/'input.json').read_text())
 cert=json.loads((D/'cert.json').read_text())
 B=json.loads((D/'bounds.json').read_text())
 need(pack(data)==cert['input'] and pack(B)==cert['intervals'])
 bad=0
 for law,z in zip(data['laws'],cert['laws'],strict=True):
  p=law['p'];check_law(p,z,B)
  x=dict(z);x['gate']=list(x['gate']);x['gate'][1]+=1
  try:check_law(p,x,B)
  except ArithmeticError:bad+=1
  else:need(False)
  if not z['gate'][-1]:continue
  y=dict(z);y['taps']=list(z['taps']);y['taps'][len(p)-1]+=1
  try:check_law(p,y,B)
  except ArithmeticError:bad+=1
  else:need(False)
 models=json.loads((D/'models.json').read_text());out={}
 for k,m in models.items():
  out[k]=[entry(m,n,d,[1]*len(m[1])) for n in (1,4,16,64) for d in (1,2,3,8)]
 need(pack(out)==pack(cert['models']) and pack(controls())==pack(cert['witness']))
 z=(F(3,5),F(4,5));rows=[]
 for law in data['laws']:
  weight=square(law['p'],z);need(weight>0)
  rows.append(entry([5,[[3,4],[3,-4]]],4,3,[weight,weight]))
 need(rows==cert['filtered'])
 print('replay PASS',len(cert['laws']),'filters',sum(len(v)for v in out.values()),'power-sum cases',bad,'mutations rejected')
if __name__=='__main__':main()
