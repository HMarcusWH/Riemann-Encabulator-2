"""Only CPython, git and the pinned RE2 Python sources are needed. No solver."""
import json, sys, tempfile, subprocess
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
repo=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
qs=json.loads((here/'target_requests.json').read_bytes())
data=json.loads((here/'targets.json').read_bytes())
assert subprocess.check_output(['git','-C',repo,'rev-parse','HEAD']).decode().strip()==data['pin']
assert len(qs)==3 and set(qs)==set(data['cases'])
with tempfile.TemporaryDirectory() as d:
    req,proof=Path(d)/'request.json',Path(d)/'proof.json'
    for k,row in data['cases'].items():
        proof.write_text(json.dumps(row['proof']))
        for label,q in qs.items():
            req.write_text(json.dumps(q))
            r=subprocess.run([sys.executable,'-IBS',repo/'companions/discovery/composition.py','check','--request',req,'--proof',proof],capture_output=True,timeout=60,cwd=repo)
            if k==label:
                assert r.returncode==0 and json.loads(r.stdout)==row['review']
                assert row['review']['conclusion']['strong_convergence']==(k=='product_colimit')
                print(k, 'verified', row['review']['conclusion'].get('reason','strong'))
            else:
                assert r.returncode>0 and r.stderr.decode().strip()==row['swaps'][label]
print('All six mismatched combinations rejected.')
