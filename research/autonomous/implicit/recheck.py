"""Fast untimed replay of archived witnesses plus a supplemental coefficient check."""
import sys,os,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import run
from collections import defaultdict
import solver
from math import prod

def convolution(proof):
    out=defaultdict(lambda:[1])
    for p,e,u,v in proof:
        old=out[p]
        new=[u*a for a in old]+[0]*e
        for i,a in enumerate(old):new[i+e]+=v*a
        out[p]=new
    return dict(out)

def main():
    path=Path(__file__).resolve().parent/'evidence'
    os.chdir(run.HERE)
    if not __debug__:raise ValueError('requires Python assertions enabled')
    run.check_code()
    for stamp in ('seal.json','freeze.json'):
        for name,h in read(path/stamp).items():assert digest(path/name)==h
    a=read(path/'1/predictions.json.gz')
    assert a==read(path/'2/predictions.json.gz')
    x=read(path/'public.json.gz')
    ref=read(path/'sealed.json.gz')
    assert a.keys()==x.keys()==ref.keys()
    if '--build' in sys.argv:
        os.environ['PATH']=str(Path.home()/'.cargo/bin')+os.pathsep+os.environ['PATH']
        avail=sorted(os.sched_getaffinity(0))
        os.sched_setaffinity(0,{6 if 6 in avail else avail[0]})
        with tempfile.TemporaryDirectory(prefix='implicit_test_') as tmp:
            lib=Path(tmp)/'release/liblocal_pencils.so'
            subprocess.run(['cargo','build','--release','--offline','--locked','--target-dir',tmp],check=True)
            run.command('generate.py',tmp,read(path/'reveal.json')['seed'])
            assert read(Path(tmp)/'public.json.gz')==x and read(Path(tmp)/'sealed.json.gz')==ref
            run.command('controls.py',lib)
            solver.load(lib)
            for engine in ('enc','formula','python'):
                for form in ('contract','group','poly'):
                    for cid,records in x.items():
                        proof,rank,y,_=solver.solve(records,engine,form)
                        assert [list(map(list,proof)),rank,hex(y)]==a[cid]
            print('All nine representations and engines reproduced each exact prediction.')
    slots=0
    for cid,(cert,rank,y) in a.items():
        proof=[tuple(z) for z in cert]
        assert y==ref[cid]['value'] and rank==ref[cid]['rank']
        assert solver.check.verify(x[cid],proof,rank,int(y,16))
        poly=convolution(proof)
        assert poly==solver.initialize(proof,'poly')
        assert prod(len(row) for row in poly.values())==rank
        slots+=sum(map(len,poly.values()))
    print('Direct coefficient convolution confirmed',slots,'coefficients across',len(a),'cases.')
if __name__=='__main__':main()
