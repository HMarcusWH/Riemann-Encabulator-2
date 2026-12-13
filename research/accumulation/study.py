"""Forward-only fit, frozen final predictions, then scoring. Usage python -B study.py bankdir outdir"""
from learn import *
import sys,gzip,hashlib,resource
from pathlib import Path
from collections import Counter
def write(p,x):
 b=(canonical(x)+'\n').encode()
 if str(p).endswith('.gz'):b=gzip.compress(b,compresslevel=6,mtime=0)
 p.write_bytes(b)
def read(p):return json.loads(gzip.decompress(p.read_bytes()) if str(p).endswith('.gz') else p.read_bytes())
def guards(file):
 for line in Path(file).read_text().splitlines():
  h,f=line.split('  ',1);need(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h)
def study(root,out):
 guards('LOCK.sha256');guards('SEARCH.sha256')
 root=Path(root);out=Path(out);out.mkdir(exist_ok=False)
 expected={f:h for h,f in [l.split('  ')for l in Path('bank/BANK.sha256').read_text().splitlines()]}
 heads=[];e=Native();timings=[];timeline=[];decisions={};certs={};snapshots=[]
 def event(kind,g,hash0):
  last=timeline[-1][-1] if timeline else 'start'
  timeline.append([kind,g,hash0,digest([last,kind,g,hash0])])
 def sealed(name):
  # Controller stages prefixes. Search receives neither model, reference nor identifier.
  file=root/(name+'.json')
  need(hashlib.sha256(file.read_bytes()).hexdigest()==expected[file.name])
  return {x['id']:x['train']for x in read(file)}
 def propose(key,mode,st,batch):
  assert key not in decisions
  t=clock();z={}
  for i,a in batch.items():
   t0=clock();v=predict(a,st,e,mode)
   timings.append([key,i,'search',clock()-t0]);z[i]=v
  decisions[key]=z
  timings.append([key,'','proposals',clock()-t])
 def barrier(g,ks,name,batch):
  need(all(set(decisions[k])==set(batch) for k in ks))
  frozen={k:decisions[k] for k in ks}
  write(out/(name+'.frozen.json.gz'),frozen);event('frozen',g,digest(frozen))
  event('reveal',g,expected[name+'.json'])
  opened={x['id']:x for x in read(root/(name+'.json'))}
  return opened
 def score(key,m):
  res={};t=clock()
  for i,w in decisions[key].items():
   z,(c,v)=judge(m[i],w)
   if z['ok']:
    need(w['v']==m[i]['reference'])
    if i in certs:need(z['proof']==certs[i])
    certs[i]=z.pop('proof')
   timings.extend([[key,i,'construct',c],[key,i,'verify',v]])
   res[i]={**w,**z}
  timings.append([key,'','scoring',clock()-t])
  return res
 def cap(key,limit):
  total=sum(v for k,i,m,v in timings if k==key and i=='')
  if total>limit*10**9:
   write(out/'TIMEOUT.json',[key,limit,total]);raise RuntimeError('exhausted')
 def snap(g,z):
  z=copy.deepcopy(z);snapshots.append(z);write(out/f'G{g:02}.json',z);event('snapshot',g,digest(z))
 arms=list('ABCD')
 snap(0,{a:initial() for a in arms})
 log={};scores={}
 for g in range(1,11):
  name=f'{g:02}';batch=sealed(name);prior=snapshots[-1];order=arms[g%4:]+arms[:g%4]
  keys=[f'd{g:02}-{a}' for a in order]
  for a,k in zip(order,keys):propose(k,a,prior[a],batch)
  answers=barrier(g,keys,name,batch)
  z={}
  for a,k in zip(order,keys):
   res=score(k,answers);t=clock();z[a],log[k]=evolve(prior[a],a,g,res,e)
   digest(z[a]);timings.append([k,'','maintenance',clock()-t]);cap(k,30)
   scores[k]={i:bool(w['ok']) for i,w in res.items()}
  snap(g,z)
 write(out/'integrations.json.gz',log)
 # All states immutable at this point. Ablations depend on use, never on reference labels.
 event('lock-all',10,digest(snapshots))
 batch=sealed('final');ks=[]
 for g,states in enumerate(snapshots):
  for arm in arms[g%4:]+arms[:g%4]:
   k=f'f{g:02}-{arm}';ks.append(k);propose(k,arm,states[arm],batch)
 for a in ('wide','BM','mirror'):
  ks.append(a);propose(a,a,snapshots[-1]['C'] if a=='mirror' else initial(),batch)
 st=snapshots[-1]['C'];active={q['via']for q in decisions['f10-C'].values()}
 chosen=[p for p in st['programs']if p['id'] in active]
 abs0=['no-policy','no-knowledge','no-lookup','no-programs','no-support','no-filter']
 abs0+=['drop-'+p['id']for p in chosen]
 abs0+=sorted({'ancestor-'+p['source']for p in chosen}|{'ancestor-'+f['id']for f in st['facts'] if f['id']in active})
 for key in abs0:
  t=clock();ab=amputate(st,key);timings.append([key,'','maintenance',clock()-t]);ks.append(key);propose(key,'C',ab,batch)
 ans=barrier(11,ks,'final',batch)
 for k in ks:
  res=score(k,ans);cap(k,90);scores[k]={i:bool(w['ok']) for i,w in res.items()}
 event('scored',11,digest(scores));e.close()
 for name,x in [('scores.json',scores),('timeline.json',timeline),('certificates.json.gz',certs),('timing.json.gz',timings),('memory.json',dict(controller_kib=resource.getrusage(0).ru_maxrss,worker_kib=resource.getrusage(-1).ru_maxrss))]:write(out/name,x)
 print('FROZEN',len(timeline),digest(scores))
 print([(k,sum(v.values()))for k,v in scores.items() if k.startswith('f') or k in ks[44:]])
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 study(*sys.argv[1:])
