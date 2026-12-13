"""Check bindings, replay all admissions, prove both sides and record dependencies."""
from pathlib import Path
from study import read,write,guards
from verify import *
import csv,copy,sys
from collections import Counter
base=Path('run/original');bank=Path('bank/data')
def load(g):return read(base/(g+'.json'))
def reject(fn,*args):
 try:fn(*args)
 except (ValueError,KeyError,IndexError,TypeError):return
 raise AssertionError('invalid object accepted')
def events(timeline,expect):
 need(len(timeline)==len(expect));head='start'
 for (ev,g,q,h),z in zip(timeline,expect):
  need(z==[ev,g,q] and digest([head,ev,g,q])==h);head=h
def dag(nodes):
 seen={}
 for i,parents in nodes:
  need(i not in seen and all(q in seen for q in parents));seen[i]=max([seen[q]+1 for q in parents]+[0])
 return seen
def certify():
 guards('SEARCH.sha256');guards('LOCK.sha256');guards('FOLLOWUP.sha256')
 for text in Path('bank/BANK.sha256').read_text().splitlines():
  h,name=text.split('  ');need(hashlib.sha256((bank/name).read_bytes()).hexdigest()==h)
 st=[load(f'G{i:02}') for i in range(11)]
 scores=load('scores');cs=read(base/'certificates.json.gz')
 names=[f'{i:02}' for i in range(1,11)]+['final']
 data={x['id']:x for n in names for x in read(bank/(n+'.json'))}
 allz={};expected=[['snapshot',0,digest(st[0])]]
 for g,name in enumerate(names,1):
  if g==11:expected.append(['lock-all',10,digest(st)])
  items=read(base/(name+'.frozen.json.gz'));allz.update(items)
  ids={x['id']for x in read(bank/(name+'.json'))}
  if g<11:need(set(items)=={f'd{g:02}-{a}' for a in 'ABCD'})
  else:need({f'f{i:02}-{a}' for a in 'ABCD' for i in range(11)}.issubset(items))
  need(all(set(z)==ids for z in items.values()))
  expected.extend([['frozen',g,digest(items)],['reveal',g,hashlib.sha256((bank/(name+'.json')).read_bytes()).hexdigest()]])
  if g<11:expected.append(['snapshot',g,digest(st[g])])
 expected.append(['scored',11,digest(scores)])
 tl=load('timeline');events(tl,expected);reject(events,tl[:-1],expected)
 wrong=tl[:];wrong[1],wrong[2]=wrong[2],wrong[1];reject(events,wrong,expected)
 reject(events,tl[:4]+[tl[2]]+tl[4:],expected)
 need(set(allz)==set(scores))
 mutations=[];bad=[];summary=[];graph=[['origin',[]]]
 for i,q in cs.items():
  x=data[i];v=q['law'];validate(x,v,q);need(v==x['reference'])
  for what in ('det','problem','residuals','id','law'):
   a=copy.deepcopy(q)
   if what=='det':a['det']=str(int(a['det'])+1)
   elif what in ('problem','id'):a[what]='mutated'
   else:a[what][0]+=1
   reject(validate,x,v,a);mutations.append([i,what])
  y=copy.deepcopy(x);y['train'][-1]+=1;reject(validate,y,v,q);mutations.append([i,'input'])
 for key,batch in allz.items():
  need(set(batch)==set(scores[key]))
  for i,z in batch.items():
   need(z['kernels']<=16 and z['peak']<=16384 and z['ops']<=75000000)
   if scores[key][i]:validate(data[i],z['v'],cs[i])
   elif z['v']:
    need(z['v']!=data[i]['reference']);reject(validate,data[i],z['v'],cs.get(i,{}))
    bad.append([key,i,z['via'],z['v'],data[i]['reference']])
   else:need(not z['v'])
 catalog={};registered=set()
 for g in range(1,11):
  for arm in 'BCD':
   z=st[g][arm];prior=st[g-1][arm];k=f'd{g:02}-{arm}'
   for f in z['facts']:
    if f['admit']!=g:continue
    i=f['from_case'];j=f['id'];q=allz[k][i];need(scores[k][i] and q['v']==f['v']==z['sources'][j] and q['via']==f['via'])
    p=f['via'];parents=[p] if p not in ('direct','BM') else ['origin']
    graph.append([j,parents]);registered.add(j)
    catalog[j]=dict(kind='mathematical fact',arm=arm,domain=data[i]['domain'],generation=g,from_case=i,statement='For every integer n >= 0, sum_j v[j] a(n+j)=0. No smaller order works on this orbit.',assumptions='Integer A,x,c as committed, a(n)=c A^n x.',v=f['v'],status='independent exact check',dependencies=parents,certificate=i,proof='Cayley-Hamilton plus nonzero Hankel determinant',origin='rediscovery within an established representation class',cost='r+1 integers and one scalar equation per shift')
   for p in z['programs']:
    j=p['id']
    program(p,z['sources']);need(p['source'] in registered)
    if j in registered:continue
    wrong=copy.deepcopy(p);wrong['value'][0]+=1;reject(program,wrong,z['sources']);mutations.append([j,'program'])
    graph.append([j,[p['source']]]);registered.add(j)
    catalog[j]=dict(**p,arm=arm,generation=g,dependencies=[p['source']],status='qualified proposal operator only',certificate='run/original/integrations.json.gz#'+k,executable='engine/src/main.rs::machine' if arm=='C' else 'policy.py::symbolic',origin='specialized by compiler from a verified law',assumptions='32 exact integers, rank pilot 1..16, final verification required',statement='solve the annihilation system on the listed powers' if p['kind']=='support' else 'apply the filter, fit a complementary factor and multiply',cost='one constrained kernel plus finite residual checks')
 for k,z in allz.items():
  if not (len(k)==5 and k[0]in 'df' and k[3]=='-'):continue
  arm=k[-1];g=int(k[1:3])-int(k[0]=='d')
  a=st[g][arm];seen={t['id'] for t in a['programs']+a['facts']}
  for i,v in z.items():
   need(all(p in seen for p in v['calls']))
   via=v['via'];need(via in seen or via in ['direct','miss','BM'])
   graph.append([k+'/'+i,[via]if via in seen else ['origin']])
   if k[0]=='f' and scores[k][i] and via in seen and arm=='C':
    src=catalog[via].get('source',via);o=catalog[src];old=data[o['from_case']];new=data[i]
    # Transfer proof is a common support embedding or a polynomial factor map.
    if via!=src:
     u=catalog[via]
     if u['kind']=='support':need(all(not c or j in u['value']for j,c in enumerate(v['v'])))
     else:
      y=v['v'][:];f=u['value']
      while len(y)>=len(f):
       h=y[-1];y[-len(f):]=[b-h*c for b,c in zip(y[-len(f):],f)];y.pop()
      need(not any(y))
    else:need(old['reference']==new['reference'])
    summary.append([k,i,via,o['from_case'],old['domain'],new['domain'],old['family'],new['family'],old['reference']==new['reference']])
 d=dag(graph);reject(dag,graph+[['loop',['loop']]])
 hist=read(Path('run/interventions/history.json.gz'))
 for q in hist.values():
  for i,w in q['final'].items():
   if w['ok']:validate(data[i],w['v'],cs[i])
 for i,w in catalog.items():w['depth']=d[i]
 return dict(catalog=catalog,graph=graph,rejections=mutations,counterexamples=bad,transfers=summary)
if __name__=='__main__':
 if not __debug__:raise RuntimeError('assertions')
 for k,v in certify().items():
  p=Path('run')/(k+'.json.gz')
  if 'write' in sys.argv:write(p,v)
  else:need(read(p)==v)
  print(k,len(v))
