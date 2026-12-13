"""Replay frozen main and post-hoc simulations, comparing decision files without clocks."""
from pathlib import Path
import os,sys,tempfile,subprocess,json
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path.cwd()))
import gzip
def read(p):return json.loads(gzip.decompress(p.read_bytes()) if str(p).endswith(".gz") else p.read_bytes())
def call(*args,cwd='.',tries=1):
 for i in range(tries):
  r=subprocess.run(list(map(str,args)),cwd=cwd,timeout=600)
  if r.returncode==0:return
  if i==tries-1 or r.returncode not in (-9,101):r.check_returncode()
  print('Process retry',r.returncode,flush=True)
def py(*args,cwd='.'):call(sys.executable,'-B',*args,cwd=cwd,tries=3)
def equal(a,b):
 if read(a)!=read(b):raise ValueError(str(a))
def main():
 if not __debug__:raise RuntimeError('assertions required')
 call('sha256sum','-c','FROZEN.sha256',cwd='bank')
 call('sha256sum','-c','PIN.sha256',cwd='native')
 call('sha256sum','-c','FROZEN.sha256',cwd='rep')
 call('sha256sum','-c','LOCK.sha256',cwd='bridge')
 py('audit.py')
 if '--quick' in sys.argv:return
 with tempfile.TemporaryDirectory() as d:
  temp=Path(d);b=temp/'bank';o=temp/'primary';h=temp/'history'
  py('bank/gen.py',b,Path('bank/data/seed').read_text().strip())
  assert (b/'SHA256SUMS').read_bytes()==Path('bank/BANK.sha256').read_bytes()
  os.environ['CARGO_TARGET_DIR']=str(temp/'target')
  off=['--offline'] if '--offline' in sys.argv else []
  if os.getenv('ACC_PREBUILT'):
   import shutil
   shutil.copytree(os.environ['ACC_PREBUILT'],temp/'target')
  call('sh','build.sh',*off)
  call('cargo','build','--manifest-path','rep/core/Cargo.toml','-j1','--locked','--release',*off,tries=4)
  os.environ['ACC_BIN']=str(temp/'target/release/accumulate')
  os.environ['PR22']=str(temp/'target/release/blind-quotient')
  py('study.py',b,o)
  checked=0
  for f in sorted(Path('run/original').glob('*')):
   if f.name in ('memory.json','timing.json.gz'):continue
   equal(f,o/f.name);checked+=1
  print('Matched',checked,'deterministic output files.',flush=True)
  py('follow.py',h,o);equal(h/'history.json.gz',Path('run/interventions/history.json.gz'))
  print('All interventions replayed.',flush=True)
  py('regression.py');py('rep/demo.py');py('rep/tail.py');py('bridge/run.py')
  py('check.py',cwd='spectral')
  py('run.py',os.environ['ACC_BIN'],cwd='spectral')
  py('replay.py',cwd='ca')
  print('PASS. Run lean replay separately as documented.',flush=True)
if __name__=='__main__':main()
