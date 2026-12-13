"""Proof-only path. Neither stream generator nor auditor depends on the solver crate."""
import sys,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import audit,summarize
if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    with tempfile.TemporaryDirectory()as tmp:
        t=Path(tmp)
        for name in ('generate','audit'):
            subprocess.run(['rustc','+1.85.1','--edition=2021','-O','-C','overflow-checks=yes',HERE/'src/bin'/(name+'.rs'),'-o',t/name],check=True,timeout=120)
        audit(t,HERE/'evidence')
        summarize(HERE/'evidence')
