"""Offline, self-contained generation, acquisition, and replay."""
import os,subprocess,sys,tempfile,secrets,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import write,read,digest

HERE=Path(__file__).resolve().parent
frozen=['PROTOCOL.md','Cargo.lock','Cargo.toml','local.rs','generate.py','solver.py',
        'check.py','controls.py','common.py','bench.py','run.py']
def check_code():
    for path in ('PROTOCOL.sha256','CODE.sha256'):
        for line in Path(path).read_text().splitlines():
            h,name=line.split()
            if digest(name)!=h:raise ValueError('source hash mismatch '+name)
def command(*argv):
    subprocess.run([sys.executable,'-B',*map(str,argv)],check=True,timeout=180)
def stamp(folder,names):
    return {name:digest(folder/name) for name in names}
def main():
    os.chdir(HERE)
    if not __debug__:raise ValueError('requires Python assertions enabled')
    check_code()
    acquire=sys.argv[1:]==['--new']
    if sys.argv[1:] and not acquire:raise SystemExit('Use no arguments for replay')
    os.environ['PATH']=str(Path.home()/'.cargo/bin')+os.pathsep+os.environ['PATH']
    os.environ.pop('PYTHONPATH',None)
    os.environ['PYTHONNOUSERSITE']='1'
    os.environ['PYTHONHASHSEED']='0'
    avail=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{6 if 6 in avail else avail[0]})
    original=Path('evidence')
    with tempfile.TemporaryDirectory(prefix='implicit_') as d:
        tmp=Path(d)
        dest=original if acquire else tmp/'replay'
        dest.mkdir()
        subprocess.run(['cargo','build','--offline','--locked','--release','--target-dir',str(tmp)],check=True)
        lib=tmp/'release/liblocal_pencils.so'
        resource.setrlimit(resource.RLIMIT_AS,(512*2**20,512*2**20))
        command('controls.py',lib)
        seed=secrets.token_hex(32) if acquire else read(original/'reveal.json')['seed']
        command('generate.py',dest,seed)
        names=['public.json.gz','sealed.json.gz']
        seal=stamp(dest,names)
        write(dest/'seal.json',seal)
        print('Pre-solve commitment',seal,flush=True)
        if not acquire:
            for name in names:assert read(dest/name)==read(original/name)
        for i in (1,2):
            path=dest/str(i)
            path.mkdir()
            command('bench.py',dest/names[0],path,lib,i)
            print('Finished run',i,flush=True)
        assert stamp(dest,names)==seal
        locked=stamp(dest,[str(i)+'/'+s for i in (1,2) for s in ('times.csv','memory.csv','predictions.json.gz','meta.json')])
        write(dest/'freeze.json',locked)
        print('Output commitment',digest(dest/'freeze.json'),flush=True)
        write(dest/'reveal.json',dict(seed=seed,rust=subprocess.check_output(['rustc','-V'],text=True).strip()))
        command('score.py',dest)
        if not acquire:
            for i in ('1','2'):
                assert read(dest/i/'predictions.json.gz')==read(original/i/'predictions.json.gz')
            assert (dest/'cases.csv').read_bytes()==(original/'cases.csv').read_bytes()
            print('Replay matches both original prediction sets and all structural summaries.')
if __name__=='__main__':main()
