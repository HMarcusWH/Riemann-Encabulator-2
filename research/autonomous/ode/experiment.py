"""Optional CLUE timing run. Use a local clean, pinned checkout. No downloads."""
import json,sys,hashlib,os,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REV='0576e9b8477bc511e3fea29a3c296c5d30b688aa'
def require(ok,s):
    if not ok:raise ValueError(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):
    with p.open('x')as f:json.dump(v,f,sort_keys=True,separators=(',',':'))
def get(p):return json.loads(p.read_bytes())
def sources():
    for bank in ('science','control'):
        yield HERE.parent/'blind'/(bank+'.json'),HERE.parent/'lab'/('answers-'+bank+'.json')
def inputs():
    projected={}
    for bp,ap in sources():
        byid={p['id']:p for p in get(bp)}
        for a in get(ap):
            if 'field_terms' in a:
                sid=a['id'];p=byid[sid]
                require(sid not in projected,'duplicate')
                projected[sid]=dict(field_terms=a['field_terms'],C=[list(map(int,r))for r in p['C']],x=list(map(int,p['x'])))
    require(len(projected)==6,'selection')
    return projected
def commit(out):
    protocol=sha(HERE/'PROTOCOL.md')
    require(protocol==(HERE/'PROTOCOL.sha256').read_text().split()[0],'protocol')
    return dict(revision=REV,protocol=protocol,input=sha(out/'inputs.json'),source={str(p.relative_to(HERE.parent)):sha(p)for pair in sources()for p in pair},
                adapter={name:sha(HERE/name)for name in ('experiment.py','worker.py')})
def freezes(out):
    return {f:sha(out/f)for f in ('commit.json','pass1.json','pass2.json')}
def measure(out,root,extras):
    def git(*args):return subprocess.check_output(['git','-C',root,*args],text=True).strip()
    require(git('rev-parse','HEAD')==REV and not git('status','--porcelain','--','clue'),'pin or modified clue')
    out.mkdir(exist_ok=False,parents=True)
    put(out/'inputs.json',inputs())
    put(out/'commit.json',commit(out))
    print('commit',sha(out/'commit.json'),flush=True)
    for rep in (1,2):
        with tempfile.TemporaryDirectory(dir='/tmp') as td:
            env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLCONFIGDIR=td,MPLBACKEND='Agg')
            raw=subprocess.check_output([sys.executable,'-IB',HERE/'worker.py',root,str(rep),*extras],
                 cwd=td,env=env,input=(out/'inputs.json').read_bytes(),timeout=120)
            result=json.loads(raw)
            put(out/f'pass{rep}.json',result)
            print('pass',rep,'failures',[r['error']for r in result['results'].values()if 'error'in r],flush=True)
    put(out/'freeze.json',freezes(out))
    print('frozen',sha(out/'freeze.json'))
if __name__=='__main__':
    out,root,*extras=map(lambda p:Path(p).resolve(),sys.argv[1:])
    measure(out,root,extras)
