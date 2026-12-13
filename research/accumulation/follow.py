from study import *
def fit(a,st,e,arm,fix):
 if fix=='guard':
  r=pilot(a);st=dict(st,facts=[f for f in st['facts'] if len(f['v'])==1+r])
 if fix=='even':
  r=pilot(a)
  if r>8 and r%2==0:
   st=dict(st,programs=[dict(kind='support',value=list(range(0,r+1,2)),id='even',scale=2,source='prior')])
 return predict(a,st,e,arm)
def history(directory,raw='run/original'):
 b=Path('bank/data');raw=Path(raw);directory=Path(directory);directory.mkdir(exist_ok=True)
 x=read(raw/'G10.json')['C'];z=read(raw/'final.frozen.json.gz')['f10-C']
 used={h['via']for h in z.values()};progs={p['id']:p for p in x['programs']};facts={f['id']:f for f in x['facts']}
 def parents(q):
  if q not in progs:return set()
  return {q}|parents(facts[progs[q]['source']]['via'])
 active=sorted(set().union(*(parents(q) for q in used)))
 tasks=[('C','block-'+j)for j in active]+[('C','shape-'+j)for j in active if progs[j]['kind']=='support']+[('C','omit-'+m)for m in ['support','filter','policy']]+[(m,'guard')for m in 'BCD']+[('C','even')]
 bank=[read(b/f'{j:02}.json') for j in range(1,11)]+[read(b/'final.json')]
 out={};timing={};eng=Native()
 for arm,fix in tasks:
  name=arm+'-'+fix;st=initial();development=[];frozen=[];cost=[]
  for g,rows in enumerate(bank,1):
   if fix=='even' and g<11:continue
   t=clock()
   batch={x['id']:fit(x['train'],st,eng,arm,fix)for x in rows}
   frozen.append(digest(batch));res={}
   for x in rows:
    k=x['id'];r,_=judge(x,batch[k])
    if r['ok']:need(x['reference']==batch[k]['v'])
    res[k]=dict(**batch[k],ok=r['ok'])
   if g<=10:
    st,records=evolve(st,arm,g,res,eng)
    def keep(p):
     if fix=='block-'+p['id'] or fix=='omit-'+p['kind']:return False
     if fix.startswith('shape-') and p['kind']=='support' and p['value']==progs[fix[6:]]['value']:return False
     return True
    st['programs']=[p for p in st['programs']if keep(p)]
    st['policy']={p['id']:[0,0] if fix=='omit-policy' else st['policy'][p['id']] for p in st['programs']}
    development.append(dict(ok=sum(v['ok'] for v in res.values()),config=digest(st),source={k:v['via'] for k,v in res.items()}))
   cost.append(clock()-t);need(cost[-1]<((90 if g==11 else 30)*10**9))
  base=read(raw/'scores.json')['f10-'+arm]
  out[name]=dict(verified=sum(q['ok']for q in res.values()),lost=[i for i,v in res.items()if base[i] and not v['ok']],gained=[i for i,v in res.items()if not base[i] and v['ok']],dev=development,hashes=frozen,final=res)
  timing[name]=cost
  print(name,out[name]['verified'],len(out[name]['lost']),len(out[name]['gained']),flush=True)
 eng.close()
 write(directory/'history.json.gz',out);write(directory/'cost.json',timing)
if __name__=='__main__':history(*sys.argv[1:])
