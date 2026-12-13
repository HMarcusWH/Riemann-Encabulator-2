"""Stage a solver-only directory. Reverse execution order for written products on confirmation."""
import shutil,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def change(p,a,b,num):
    s=p.read_text()
    if s.count(a)!=num:raise RuntimeError('Unexpected source')
    p.write_text(s.replace(a,b))
def stage(target,confirm):
    target.mkdir(parents=True)
    for f in ['core','native']:
        shutil.copytree(ROOT/f,target/f,ignore=shutil.ignore_patterns('target','__pycache__','.git'))
    for f in ['solver.py','verify.py','PROTOCOL.md','SEARCH.sha256','ORDER.md','stage_order.py']:
        shutil.copy2(ROOT/f,target/f)
    shutil.copytree((ROOT/'confirm' if confirm else ROOT)/'blind',target/'blind')
    for line in (target/'SEARCH.sha256').read_text().splitlines():
        value,name=line.split('  ')
        if hashlib.sha256((target/name).read_bytes()).hexdigest()!=value:raise ValueError(name)
    if confirm:
        change(target/'core/src/main.rs','for j in 0..len {','for j in (0..len).rev() {',2)
        change(target/'solver.py','for j in range(length):','for j in reversed(range(length)):',1)
        change(target/'verify.py','for j in range(t):','for j in reversed(range(t)):',1)
if __name__=='__main__':stage(Path(sys.argv[1]).resolve(),sys.argv[2]=='confirm')
