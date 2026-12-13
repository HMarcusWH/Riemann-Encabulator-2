"""Rebuild in a temporary directory. Native hooks may invoke query from verify.py directly."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,shutil,subprocess,os
home=Path(__file__).resolve().parent;os.chdir(home)
def run(*cmd,cwd=home):
    return subprocess.run(list(map(str,cmd)),check=True,cwd=cwd,stdout=subprocess.PIPE,text=True,timeout=180).stdout
def py(*args,cwd=home):return run(sys.executable,'-IB',*args,cwd=cwd)
def need(b):
    if not b:raise ValueError('nonreproducible')
for mask in ['PROTOCOL','GENERATOR','SEARCH','VERIFIER','ONE','FOLLOWUP']:
    print(run('sha256sum','-c',mask+'.sha256').strip())
print(py('verify.py').strip())
print(py('one.py').strip())
print(py('extra.py').strip())
def load(f):return json.loads(Path(f).read_text())
seq=load('certificates.json')
expected=[(14,r,m)for r in [2,3,4]for m in ['anchored','best']]+[(k,r,m)for k in [84,43]for r in [2,3]for m in ['anchored','best']]
need([(e['rule'],e['r'],e['mode'])for e in seq]==expected)
for n in [14,84,43]:
    for r in [2,3]:
        need(json.loads(py('verify.py','query',n,r))==load('classes.json')[3*n+r-2])
if '--check' not in sys.argv:
    with TemporaryDirectory() as folder:
        d=Path(folder)
        print(py(home/'classify.py',cwd=d).strip())
        print(py(home/'discover.py',cwd=d).strip())
        for f in ('classes.json','certificates.json'):
            need(load(f)==load(d/f))
        print('All exact fit records and proof objects are identical.')
