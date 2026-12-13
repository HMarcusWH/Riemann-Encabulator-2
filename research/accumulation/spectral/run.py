"""Compile eligible integer recurrences to a bilateral observable. Optionally save in a new directory."""
import sys,json,hashlib,subprocess,gzip,csv,time
from pathlib import Path
from fractions import Fraction as F
from math import comb
D=Path(__file__).resolve().parent
H=3*10**12
def now():return time.perf_counter_ns()
def pack(x):
 return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def require(b):
 if not b:raise ValueError('failed')
def acquire():
 path=D.parent/'run/original'
 c=json.load(gzip.open(path/'certificates.json.gz'))
 laws=[dict(id='identity',p=[1],g=0),dict(id='difference',p=[-1,1],g=0)]
 for u in json.load(open(path/'G10.json'))['C']['facts']:
  v=c[u['from_case']];require(v['law']==u['v'])
  laws.append(dict(id=u['id'],g=u['admit'],p=u['v'],case=u['from_case'],digest=pack(v)))
 return dict(laws=laws)
def gate(p):
 u=p[:];q=0
 while not sum(u):
  q+=1;v=[];s=0
  for a in u[:-1]:s-=a;v.append(s)
  u=v
 m=abs(sum(u));W=sum(i*abs(v)*(1<<i)//2 for i,v in enumerate(u))
 A=F(0)
 for a in reversed(p):A=A*F(3,2)+abs(a)
 return [q,m,W,str(F(11,50)*A**2),F(q+1)+F(4*W,m)<=F(H,4)]
def taps(p):
 return [sum(v*p[i+j] for i,v in enumerate(p) if 0<=i+j<len(p)) for j in range(1-len(p),len(p))]
class Engine:
 def __init__(self,path):
  self.p=subprocess.Popen([str(path)],stdin=-1,stdout=-1,text=True);self.work=0
 def op(self,v,x):
  self.p.stdin.write(json.dumps(dict(arm='single',input=dict(kind='apply',x=list(map(str,x)),f=list(map(str,v)))))+'\n')
  self.p.stdin.flush()
  b=json.loads(self.p.stdout.readline());require(b['error']==None)
  self.work+=b['ops']
  return list(map(int,b['answer']))
 def run(self,t,v):
  plus=[max(a,0)for a in t];minus=[min(a,0)for a in t]
  l,h=map(list,zip(*v));self.work=0
  def one(a,b):
   return [x+y for x,y in zip(self.op(plus,a),self.op(minus,b))]
  return [list(z) for z in zip(one(l,h),one(h,l))]
 def close(self):
  self.p.stdin.close();require(self.p.wait()==0)
def reference(f,x):
 m=len(x)-len(f)+1
 y=[[0,0] for i in range(m)]
 for j,v in enumerate(f):
  if not v:continue
  for i,(a,b) in enumerate(x[j:j+m]):
   y[i][0]+=v*min(a,b) if v>0 else v*max(a,b)
   y[i][1]+=v*max(a,b) if v>0 else v*min(a,b)
 return y
def interval(law,B,engine,times):
 p=law['p'];a=now()
 g=gate(p);z=dict(gate=g)
 if not g[-1]:return z
 f=taps(p);x=B['bounds'][1:];b=now()
 y=engine.run(f,x);c=now()
 require(y==reference(f,x));e=now()
 mx=max(abs(k)for r in y for k in r)
 times.append([law['id'],law['g'],len(f),len(y),b-a,c-b,e-c,engine.work])
 z.update(taps=f,n=len(y),hash=pack(y),max_abs=mx,within=mx<=F(g[3])*B['den'])
 return z
def row(model,n,d,w=F(1)):
 s,c=model;R=max(a*a+b*b for a,b in c);k=len(c)
 state=[(1,0) for _ in c]
 terms=[];ok=[]
 for h in range(1,(n+k-1)*d+1):
  state=[(a*x-b*y,a*y+b*x)for (a,b),(x,y)in zip(c,state)]
  if h%d or h<n*d:continue
  t=sum(v[0]for v in state);require(sum(v[1]for v in state)==0)
  terms.append(str(w*F(t,s**h)))
  ok.append(t*t*(24*(n+k))**(2*k)>=k**(2*k)*R**h)
 return [ok.index(True),terms[0]=='0',pack(terms)]
def controls(t):
 # |P(z)|² evaluated via bilateral product on z=(3+4i)/5.
 x,y,c=1,0,t[len(t)//2]
 for a in t[len(t)//2+1:]:
  x,y=F(3*x-4*y,5),F(4*x+3*y,5);c+=2*a*x
 require(c>0)
 return row([5,[[3,4],[3,-4]]],4,3,c)
def main():
 src=acquire();B=json.load(open(D/'bounds.json'))
 engine=Engine(sys.argv[1]);times=[]
 laws=[interval(l,B,engine,times)for l in src['laws']]
 engine.close()
 models={k:[row(m,n,d)for n in (1,4,16,64)for d in (1,2,3,8)] for k,m in json.load(open(D/'models.json')).items()}
 u=16*(H+5)**2
 cert=dict(input=pack(src),intervals=pack(B),laws=laws,models=models,filtered=[controls(taps(l['p']))for l in src['laws']],witness=dict(low=[425,-770,409],high=[u+25,-2*(u-15),u+9]))
 if len(sys.argv)>2:
  dest=Path(sys.argv[2]);dest.mkdir()
  for k,v in [('input',src),('cert',cert)]:
   (dest/(k+'.json')).write_text(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
  with open(dest/'timing.csv','w') as f:
   z=csv.writer(f,lineterminator='\n');z.writerow('id generation width outputs compile_ns native_ipc_ns reference_ns tracked'.split());z.writerows(times)
 else:
  require(src==json.load(open(D/'input.json')));require(cert==json.load(open(D/'cert.json')))
 print('gated',len(times),'/',len(laws),'native outputs',sum(t[3]for t in times),'models',sum(map(len,models.values())))
if __name__=='__main__':main()
