"""Recreate and cross-check three questions from the prior Alpha 12 comparison."""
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
qs=json.loads(Path(__file__).with_name('target_requests.json').read_text())
def problem(k):return qs[k]['objects']['problem']
assert problem('product_limit')['source']==problem('product_colimit')['source']
assert dict(problem('direct_sum_colimit')['source'],assembly='product')==problem('product_colimit')['source']
with tempfile.TemporaryDirectory() as td:
    for label,q in qs.items():
        d=Path(td)/label
        d.mkdir()
        req=d/'request.json';req.write_text(json.dumps(q))
        r=run('solve','--request',req,'--out',d/'case','--solver',solver)
        proof=d/'case/proof.json'
        check=run('check','--request',req,'--proof',proof)
        assert r==check and r['status']=='verified'
        c=check['conclusion']
        assert c['strong_convergence']==(label=='product_colimit')
        assert (c['head_free'],c['torsion'])==(2,['2'])
        out[label]=dict(review=check,swaps={},proof=json.loads(proof.read_bytes()))
    for a in qs:
        for b in qs:
            if a!=b:out[a]['swaps'][b]=run('check','--request',Path(td)/b/'request.json','--proof',Path(td)/a/'case/proof.json',expect=True)
print(json.dumps(dict(pin=pin,solver_sha256=hashlib.sha256(solver.read_bytes()).hexdigest(),cases=out),indent=2))
