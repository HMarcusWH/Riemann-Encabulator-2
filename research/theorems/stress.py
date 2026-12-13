"""Exploratory confirmation, one complete call from resident JSON to final decision."""
from score import *
from collections import Counter
def main(out='data'):
 out=Path(out)
 X=load('data/public.json');V={x['id']:x for x in load('data/private.json')};R=load('data/registry.json');e=Engine();rows=[];fails=[]
 for repnum in range(3):
  for x in X[::(-1)**repnum]:
   k=x['id'];y=V[k]
   for a in ['plain','native','single','hybrid','sympy'][::(-1)**repnum]:
    start=clock()
    z=sym(x) if a=='sympy' else hybrid(x,e) if a=='hybrid' else e.run(x,a)
    t=clock();h=z['answer'];pr=None;w=None
    state='unresolved'
    if h:
     if x['kind']=='seq':w=failure(y['terms'],h)
     if w:state='falsified'
     else:
      pr=construct(x,y,h,e)
      if pr:check(x,y,h,pr);state='proved'
      else:state='supported'
    end=clock()
    require(R[k+'/'+a]['status']==state and R[k+'/'+a]['candidate']==h)
    rows.append([k,a,repnum,t-start,end-t,end-start])
 for v in [dict(kind='kernel',rows=[['1']],cols=121),dict(kind='seq',train=['00']*32),dict(kind='seq',train=['1'+'0'*5000]*32),dict(kind='ode',goal='forecast',f=[[]],u=[1],v=[0]),dict(kind='orbit',A=[[1]],x=[0],c=[1],steps=257),dict(kind='symbolic-general')]:
  r=e.run(v);require(r['error'] and not r['answer']);fails.append([v['kind'],r['error']])
 e.close()
 dump(out/'unsupported.json',fails)
 with open(out/'endpoint.csv','w') as f:
  w=csv.writer(f);w.writerow(['id','arm','rep','search','decision','elapsed']);w.writerows(rows)
 for arm in ('native','single','plain','sympy','hybrid'):
  print(arm,median(median(r[-1] for r in rows if r[1]==arm and r[0]==x['id']) for x in X))
 print(fails)
if __name__=='__main__':main(*sys.argv[1:])
