"""Full read-only reproduction. Usage from this directory: python -IB replay.py"""
import csv,json,sys,tempfile,os,shutil,subprocess
from pathlib import Path
if not __debug__:raise RuntimeError('assertions off')
here=Path(__file__).resolve().parent
os.chdir(here)
def run(*args,timeout=120):
    return subprocess.run(list(map(str,args)),check=True,timeout=timeout,stdout=subprocess.PIPE,text=True).stdout
def py(*a):return run(sys.executable,'-IB',*a)
for f in ('PROTOCOL','ACQUIRE','EXTENSION','MIXED','TRACK'):
    print(run('sha256sum','-c',f+'.sha256').strip())
src=here/'evidence'
assert json.loads(py('mixed.py'))==json.loads((src/'mixed.json').read_text())
print(py('verify.py',src))
with tempfile.TemporaryDirectory() as t:
    dest=Path(t)
    print(py('acquire.py',dest))
    for file in ('pair.json','potentials.json','frozen.json','weighted.json'):
        assert (src/file).read_bytes()==(dest/file).read_bytes(),file
    def rows(path):
        with path.open() as f:
            return [{k:v for k,v in row.items() if not k.endswith(('_kib','ns')) or k=='joins'} for row in csv.DictReader(f)]
    for file in ('search.csv','process.csv','explicit.csv','implicit.csv'):
        assert rows(src/file)==rows(dest/file),file
lean=shutil.which('lean') or os.getenv('LEAN')
if lean:
    print(run(lean,'--version'))
    log=run(lean,'-j1','Ring.lean')
    assert 'sorryAx' not in log
    print(log)
else:print('Lean replay skipped. Set LEAN to the Lean 4.35 binary path.')
print('Exact scale witnesses and non-time solver outcomes match.')
