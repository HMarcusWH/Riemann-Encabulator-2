"""Recheck all evidence, optionally collect fresh measurements in separate locations."""
from pathlib import Path
import os,sys,subprocess,hashlib,argparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stage import stage
def integrity():
    manifest=HERE/'SHA256SUMS'
    if manifest.exists():
        for s in manifest.read_text().splitlines():
            h,q=s.split('  ',1);p=(HERE/q).resolve()
            if not p.is_relative_to(HERE) or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(q)
        print('Bundle integrity verified',flush=True)
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full',type=Path,metavar='NEW_DIRECTORY')
    ap.add_argument('--quick',action='store_true',help='skip the large native stream and native rebuild')
    a=ap.parse_args()
    if not __debug__ or (a.full and a.quick):raise ValueError('Enable assertions and choose one replay mode.')
    integrity();stage()
    env=os.environ.copy()
    env.update(PATH=str(Path.home()/'.cargo/bin')+os.pathsep+env['PATH'],OPENBLAS_NUM_THREADS='1',CARGO_BUILD_JOBS='1',RUSTUP_TOOLCHAIN='1.85.1',CARGO_NET_OFFLINE='true')
    def call(d,*cmd):
        print(d,*cmd,flush=True)
        subprocess.run([sys.executable,'-IB',*cmd],cwd=HERE/d,env=env,check=True)
    if a.full:
        dest=a.full.resolve();dest.mkdir(parents=True)
        call('.','banks.py','--full',dest/'banks')
    else:call('.','banks.py')
    call('boundary','check.py')
    call('ode','check.py','evidence')
    call('spectral','run.py','check','evidence')
    if a.full:call('spectral','run.py',dest/'spectral')
    if a.quick:call('implicit','recheck.py')
    else:
        if a.full:
            call('wide','run.py','run',dest/'wide')
            call('implicit','run.py')
        else:
            call('wide','standalone.py')
            call('implicit','recheck.py')
    print('Replay finished successfully.',flush=True)
if __name__=='__main__':run()
