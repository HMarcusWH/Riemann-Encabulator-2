"""Recreate the original, isolated dependency paths from a project checkout."""
from pathlib import Path
import hashlib,shutil
ROOT=Path(__file__).resolve().parent
def stage():
    local=ROOT/'native'
    source=ROOT.parent.parent
    for line in (ROOT/'NATIVE.sha256').read_text().splitlines():
        h,p=line.split('  ',1)
        if Path(p).is_absolute() or '..'in Path(p).parts:raise ValueError(p)
        target=local/p
        if not target.exists():
            if not (source/p).is_file():raise FileNotFoundError('Use a full repository checkout or the standalone evidence bundle.')
            if hashlib.sha256((source/p).read_bytes()).hexdigest()!=h:raise ValueError('Native revision differs for '+p)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source/p,target)
        if hashlib.sha256(target.read_bytes()).hexdigest()!=h:raise ValueError('Local dependency differs for '+p)
    print('Verified the local native build dependencies.')
if __name__=='__main__':stage()
