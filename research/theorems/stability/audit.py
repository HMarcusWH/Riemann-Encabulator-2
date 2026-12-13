"""Replay the critical defect certificate using integer vectors on binary windows."""
from collections import Counter
from itertools import product
import hashlib,json,sys
from pathlib import Path
def check(b):
 if not b:raise ValueError('identity failed')
def B(x):
 y=x[-1:]+x+x[:1]
 return ''.join(str((14>>int(y[i:i+3],2))&1) for i in range(len(x)))
def S(x):return (x+x[:1]).count('10')
def H(x,r):
 u=x*((r+len(x)-2)//len(x)+1)
 return Counter(u[i:i+r] for i in range(len(x)))
def linear(*pairs):
 c=Counter()
 for a,v in pairs:
  for k,z in v.items():c[k]+=a*z
 return Counter({k:a for k,a in c.items() if a})
def calc(r):
 a=H('0',r);b=H('01',r);c=H('0011',r)
 paths={};bad=0;cost=0
 def critical(x):
  if x in paths:return paths[x]
  n=len(x);check(n<=36*r and 4*S(x)==n)
  y=x
  for i in range(n//2+1):
   if y=='0011'*(n//4) or y=='0110'*(n//4) or y=='1100'*(n//4) or y=='1001'*(n//4):break
   y=B(y)
  check(H(y,r)==linear((n//4,c)) and i<=n//2)
  paths[x]=(linear((1,H(x,r)),(-1,H(y,r))),n*i)
  return paths[x]
 def d(x):
  n=len(x);k=S(x);check(n>=r)
  i=x.find('0')
  if i>=0:x=x[i:]+x[:i]
  def pad(m):return x*m+'0'*(m*(n+4*k))+'01'*(m*n)
  u,p=critical(pad(1));v,q=critical(pad(2))
  return linear((1,v),(-1,u)),p+q
 def G(x):
  n=len(x);k=S(x)
  # d(0^n)=n(2a+2b-4c) in average-density notation
  u,p=d(x);z,q=d('0'*n)
  g=linear((n,u),(-n-k,z))
  check(g==linear((n,H(x,r)),(n*(2*k-n),a),(-n*k,b)))
  check(p*n+(n+k)*q<=150*n**3)
  return g
 def combine(x):
  u=x*((len(x)+2*r-2)//len(x)+1);z=Counter()
  for i in range(len(x)):
   z=linear((1,z),(2,G(u[i:i+2*r]+'0'*r)),(-3,G(u[i:i+r]+'0'*r)))
  n=len(x);k=S(x)
  ref=linear((6*r*r,H(x,r)),(6*r*r*(2*k-n),a),(-6*r*r*k,b))
  check(z==ref)
  z['0'*r]+=1
  check(z!=ref)
  return sorted(ref.items())
 words=[''.join(w) for n in range(1,7) for w in product('01',repeat=n)]+['01'*r,'1'*r+'0'*r,'01101100000101110110100']
 z=[combine(x) for x in words]
 try:critical('00110')
 except ValueError:bad+=1
 check(bad==1)
 T=(r+1)//2
 def mean(x):
  tot=0
  for _ in range(T):tot+=x.count('1');x=B(x)
  return tot
 for x in words:
  y=x
  for _ in range(T):y=B(y)
  check(mean(B(x))-mean(x)==y.count('1')-x.count('1'))
 check([mean(x) for x in ('0','01','0011')]==[0,T,2*T])
 return dict(width=r,words=len(words),paths=len(paths),longest=max(map(len,paths)),max_cost=max(q for u,q in paths.values()),rejected=len(words)+bad,sha256=hashlib.sha256(json.dumps(z).encode()).hexdigest())
if __name__=='__main__':
 rows=[calc(r) for r in range(2,9)]
 if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(rows,indent=2)+'\n')
 else:check(rows==json.loads(Path('receipts.json').read_text()))
 print('Checked',sum(r['words'] for r in rows),'vector identities,',sum(r['paths'] for r in rows),'paths per-width deduplicated')
