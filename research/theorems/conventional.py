from score import *
from fractions import Fraction as F
def bm(x):
 c=[F(1)];b=[F(1)];r=0;m=1;d=F(1)
 for n,y in enumerate(x):
  v=sum(c[i]*x[n-i] for i in range(r+1))
  if not v:m+=1;continue
  old=c[:];c+=[F(0)]*max(0,m+len(b)-len(c))
  for i,w in enumerate(b):c[i+m]-=v*w/d
  if r*2<=n:r=n+1-r;b=old;d=v;m=1
  else:m+=1
 if r==0:return None
 den=lcm(*(p.denominator for p in c))
 return dict(form='rec',v=[str(int(p*den)) for p in c[::-1]])
def run(out='data',bank='data'):
 X=load(Path(bank)/'public.json');Y={y['id']:y for y in load(Path(bank)/'private.json')};R={};T=[];e=Engine()
 for x in X:
  if x['kind']!='seq':continue
  k=x['id'];y=Y[k]
  for _ in range(3):
   start=clock();v=bm(x['train']);T.append([k,clock()-start])
  w=failure(y['terms'],v) if v else None
  p=construct(x,y,v,e) if v and not w else None
  if p:check(x,y,v,p)
  R[k]=dict(candidate=v,witness=w,proof=p,status='proved' if p else 'falsified' if w else 'supported' if v else 'unresolved')
 e.close();dump(Path(out)/'bm.json',R);dump(Path(out)/'bm-times.json',T)
if __name__=='__main__':run(*sys.argv[1:])
