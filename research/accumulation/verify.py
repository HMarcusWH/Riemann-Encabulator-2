"""Trusted check of integer-orbit problems. No generator, registry, discovery or CAS import."""
import hashlib,json
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def need(x):
 if not x:raise ValueError('rejected')
def vector(x,n):
 need(type(x)==list and len(x)==n and all(type(t)==int and t.bit_length()<=16384 for t in x))
def det(a):
 a=[r[:] for r in a];prev=sign=1
 for i in range(len(a)-1):
  k=next((k for k in range(i,len(a)) if a[k][i]),None)
  if k==None:return 0
  if k!=i:a[k],a[i]=a[i],a[k];sign=-sign
  p=a[i][i]
  for k in range(i+1,len(a)):
   for j in range(i+1,len(a)):
    a[k][j],rem=divmod(a[k][j]*p-a[i][j]*a[k][i],prev);need(rem==0)
  prev=p
 return sign*a[-1][-1]
def validate(x,v,proof):
 A=x['A'];d=len(A);need(0<d<=16)
 for row in [x['x'],x['c']]+A:vector(row,d)
 vector(x['train'],32)
 r=len(v)-1;need(1<=r<=d);vector(v,r+1);need(v[-1]==1)
 c=x['c'];s=[]
 for _ in range(32):
  s.append(sum(a*b for a,b in zip(c,x['x'])))
  c=[sum(p*q for p,q in zip(c,col)) for col in zip(*A)]
 need(x['train']==s)
 need(all(sum(v[i]*s[i+j] for i in range(r+1))==0 for j in range(d)))
 D=det([s[i:i+r] for i in range(r)]);need(D!=0)
 expected=dict(id=x['id'],problem=digest([x['id'],A,x['x'],x['c'],s]),law=v,det=str(D),residuals=[0]*d)
 need(canonical(proof)==canonical(expected))
 return True
def program(p,sources):
 # Only derived instructions from a proved source. Verify semantics again at call sites.
 need(set(p)=={'kind','id','source','value','scale'})
 v=sources[p['source']];need(type(p['scale'])==int)
 if p['kind']=='filter':need(p['scale']==1);value=v
 elif p['kind']=='support':
  need(1<=p['scale']<=16)
  value=[i*p['scale'] for i,a in enumerate(v) if a]
  need(2<=len(value)<value[-1]+1 and value[-1]<=16)
 else:raise ValueError('kind')
 need(canonical(value)==canonical(p['value']))
 need(p['id']==digest([p['kind'],p['source'],value,p['scale']])[:16])
 return True
