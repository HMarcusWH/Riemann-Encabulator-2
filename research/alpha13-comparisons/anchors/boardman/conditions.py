"""Evaluate different mathematical questions while preserving all other inputs. No formal compiler."""
import sys,subprocess,tempfile,json,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
repo,solver=[Path(x).resolve() for x in sys.argv[1:]]
pin='312cd70ce7b1c7e50c802fd6eb198ad41b45606b'
def git(*a):return subprocess.check_output(['git','-C',repo,*a])
assert git('rev-parse','HEAD').decode().strip()==pin
coordinator=repo/'companions/discovery/composition.py'
out={}
def run(*a,expect=False):
    p=subprocess.run([sys.executable,'-IBS',coordinator,*a],cwd=repo,capture_output=True,timeout=60)
    if expect:
        assert p.returncode>0 and p.stderr.strip() and b'Traceback' not in p.stderr,p
        return p.stderr.decode().strip()[:130]
    if p.returncode:raise ValueError(p.stderr.decode()[:500])
    return json.loads(p.stdout)
with tempfile.TemporaryDirectory() as td:
    for label in ('sum','product','integral_schur','repaired_rhs'):
        d=Path(td)/label
        d.mkdir()
        param=label in ('sum','product')
        kind='parametric' if param else 'integral_schur'
        q=json.loads(git('show',pin+':companions/solver/examples/composition/'+kind+'.json'))
        subj=q['objects'][q['subject']]
        if param:subj['assembly']=label
        elif label=='repaired_rhs':subj['rhs']=['0','2']
        req=d/'request.json';req.write_text(json.dumps(q))
        r=run('solve','--request',req,'--out',d/'case','--solver',solver)
        proof=d/'case/proof.json'
        check=run('check','--request',req,'--proof',proof)
        assert r==check and r['status']=='verified'
        row=dict(question=q,review=check)
        if param:
            p=d/'point.json';p.write_text('{"a":1,"b":1}')
            row['at_1_1']=run('specialize','--request',req,'--proof',proof,'--assignment',p)
        out[label]=row
    for a,b in [('sum','product'),('product','sum'),('integral_schur','repaired_rhs'),('repaired_rhs','integral_schur')]:
        out[a]['against_other_question']=run('check','--request',Path(td)/b/'request.json','--proof',Path(td)/a/'case/proof.json',expect=True)
print(json.dumps(dict(pin=pin,solver_sha256=hashlib.sha256(solver.read_bytes()).hexdigest(),cases=out),indent=2))
