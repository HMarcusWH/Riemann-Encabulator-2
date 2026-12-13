"""Rebuild and recheck without modifying frozen evidence. Run from this directory."""
import json,subprocess,os,sys,tempfile,hashlib,shutil,resource
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
os.chdir(here)
from search import load
from verify import check,failure,require
if not __debug__:raise RuntimeError('Assertions must be enabled')
def run(*cmd,cwd=here):
 for i in range(6):
  result=subprocess.run(list(map(str,cmd)),cwd=cwd,timeout=240)
  if result.returncode==0:return
  if i==5 or (result.returncode!=-9 and cmd[0]!='cargo'):result.check_returncode()
  print('Retaining failed attempt. Retrying process',cmd[0],i+1,flush=True)
def py(*args,cwd=here):run(sys.executable,'-B',*args,cwd=cwd)
def same(p,q):require(p.read_bytes()==q.read_bytes())
def audit():
 for file in ['BANK','PROTOCOL','SEARCH','PREDICTIONS','FREEZE','EXTENSIONS','BM']:run('sha256sum','-c',file+'.sha256')
 run('sha256sum','-c','PIN.sha256',cwd=here/'native')
 U={x['id']:x for x in load('data/public.json')};V={x['id']:x for x in load('data/private.json')}
 P=load('data/registry.json');w=load('data/counterexamples.json')
 require(len(P)==384 and set(U)==set(V) and len(U)==71)
 for k,z in P.items():
  x=U[z['id']];y=V[z['id']];h=z['candidate']
  if z['status']=='proved':check(x,y,h,z['proof'])
  elif z['status']=='falsified':require(failure(y['terms'],h)==w[k]==z['witness'] and w[k] is not None)
  elif z['status']=='supported':require(failure(y['terms'],h) is None)
  else:require(z['status']=='unresolved' and not h)
 print('Registry replay verified all',len(P),'records including AI and transfer. AI outputs are fixed submissions.',flush=True)
if __name__=='__main__':
 audit()
 if '--quick' in sys.argv:sys.exit(0)
 lean=os.getenv('LEAN','lean')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);d=t/'draw'
  py('lab/gen.py',d,Path('data/seed').read_text().strip())
  for f in ['private','public']:same(d/(f+'.json'),Path('data')/(f+'.json'))
  for arm in ['cold','assisted']:shutil.copyfile('data/'+arm+'.json',d/(arm+'.json'))
  run('cargo','build','--manifest-path','engine/Cargo.toml','--target-dir',t/'target','--release','-j1','--locked',*(['--offline'] if '--offline' in sys.argv else []))
  os.environ['THEOREM_BIN']=str(t/'target/release/theorem-lab')
  py('search.py',d/'public.json',d)
  py('score.py',d,d);py('conventional.py',d,d);py('extensions.py',d,d);py('kernel.py',d/'gap.json')
  for f in ['predictions','subset','hints','registry','mutations','dependencies','counterexamples','followup','bm','gap']:
   same(d/(f+'.json'),Path('data')/(f+'.json'))
  a,b=(load(z/'transfer.json') for z in [d,Path('data')])
  for row in a+b:del row['ns']
  require(a==b)
  py('formalize.py',d,t/'Orbits.lean');same(t/'Orbits.lean',Path('formal/Orbits.lean'))
  py("stress.py",t);same(t/"unsupported.json",Path("data/unsupported.json"))
  shutil.rmtree(t/"target")
  py('leancheck.py',t/'Orbits.lean')
  print('All exact outputs regenerated. Timings and memory are host-dependent.',flush=True)
  py('rule14.py')
  py('audit.py',cwd=here/'stability');run(lean,'-j1','Local.lean',cwd=here/'stability')
  for f in ['run','calibration','ratio']:py(f+'.py',cwd=here/'spectral')
  run(lean,'-j1','Gap.lean',cwd=here/'spectral')
  py('replay.py',cwd=here/'scale')
  print('FULL REPLAY PASS')
