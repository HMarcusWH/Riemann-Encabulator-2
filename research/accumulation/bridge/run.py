import sys,os,random,json,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import check,witness
import collections
os.chdir(Path(__file__).parent)
def run(bin):
 table=json.load(open('../ca/classes.json'));rand=random.Random(140023)
 inputs=[];cases=[]
 for k in range(256):
  for r in range(2,7):
   q=table[k*3+r-2]['cutoff'] if r<=4 else -1
   p=[rand.randrange(-4,5)for i in range(1<<(r-1))]
   for name,f in [('run',[int(i>>(r-2)==2) for i in range(1<<r)]),('random',[rand.randrange(-4,5)for i in range(1<<r)]),('boundary',[p[i>>1]-p[i%len(p)] for i in range(1<<r)])]:
    for test in [q,4]:inputs.append(' '.join(map(str,[k,r,test]+f)))
    cases.append([k,r,name,q,f])
 lines=subprocess.check_output([bin],input='\n'.join(inputs)+'\n',text=True).splitlines()
 assert len(lines)==len(inputs)
 times=[];v=[]
 for (k,r,n,q,f),strong,weak in zip(cases,lines[::2],lines[1::2]):
  ok=check(k,r,f);answers=[]
  for row in (strong,weak):
   size,x,c,t=map(int,row.split());times.append(t)
   w=format(x,'0%db'%size)[::-1] if size else None
   if w:assert witness(k,r,f,w)
   answers.extend([w,c])
  v.append([k,r,n,q,ok]+answers)
 return v,times
if not __debug__:raise RuntimeError('assertions required')
with tempfile.TemporaryDirectory()as d:
 path=d+'/sector'
 subprocess.run(['rustc','--edition=2021','-C','overflow-checks=on','-O','sector.rs','-o',path],check=True)
 v,t=run(path)
 if 'write' in sys.argv:
  for key,data in [('results',v),('ns',t)]:Path(key+'.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
 else:assert json.load(open('results.json'))==v
 print(len(v),'tested',sum(r[4]for r in v),'invariants',sum((not r[5])!=r[4] for r in v),'new disagreements',sum((not r[7])!=r[4] for r in v),'weak disagreements')
