"""Offline stream generation, input commitments and two blind measurement passes."""
from pathlib import Path
import csv,hashlib,json,os,platform,resource,secrets,shutil,subprocess,sys,tempfile,time
HERE=Path(__file__).resolve().parent
SIZES=[8,12,16,20,24,28]
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def put(p,v):
    with p.open('xb')as f:f.write(encode(v))
def csvwrite(p,rows):
    with p.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def cap():
    resource.setrlimit(resource.RLIMIT_AS,(512<<20,512<<20))
    resource.setrlimit(resource.RLIMIT_CPU,(180,180))
    if hasattr(os,'sched_getaffinity'):
        cpus=os.sched_getaffinity(0);os.sched_setaffinity(0,{3 if 3 in cpus else min(cpus)})
def suite(secret):
    for e in SIZES:
        for name in ('low','flip','random'):
            sid=sha(f'{secret}/id/{name}/{e}'.encode())[:16]
            seed=int(sha(f'{secret}/seed/{name=="random"}/{e}'.encode())[:16],16)
            yield sid,[str(seed),str(e),name]
def build(target,check=False):
    cargo=Path.home()/'.cargo/bin/cargo'
    cmd=[str(cargo) if cargo.exists()else shutil.which('cargo'),'+1.85.1','build','-j1','--offline','--locked','--release','--target-dir',target]
    if check:cmd+=['--bin','generate','--bin','audit']
    subprocess.run(cmd,cwd=HERE,check=True,timeout=120,preexec_fn=None)
    return Path(target)/'release'
def generate(exe,spec):
    return subprocess.Popen([exe/'generate',*spec],stdout=subprocess.PIPE,stderr=subprocess.PIPE,preexec_fn=cap)
def run(exe,out,key):
    expected={};public={};metadata=[]
    cases=dict(suite(key))
    protocol=sha((HERE/'PROTOCOL.md').read_bytes())
    if protocol!=(HERE/'PROTOCOL.sha256').read_text().split()[0]:raise ValueError('protocol')
    for sid in sorted(cases):
        start=time.perf_counter_ns();gen=generate(exe,cases[sid])
        digest=hashlib.file_digest(gen.stdout,'sha256').hexdigest()
        status=gen.wait(timeout=180);label=gen.stderr.read().strip().decode()
        if status:raise ValueError('generation failed')
        public[sid]=dict(e=int(cases[sid][1]),sha256=digest)
        expected[sid]=dict(command=cases[sid],oracle=label)
        metadata.append(dict(case=sid,generation_and_sha_ns=time.perf_counter_ns()-start))
    files=['src/bin/generate.rs','src/bin/solve.rs','Cargo.toml','Cargo.lock','bench.py','../native/src/numeric.rs','../native/src/elimination.rs']
    commitment=dict(protocol=protocol,reference=sha(encode(expected)),seed=sha(key.encode()),inputs=public,
                    source={f:sha((HERE/f).read_bytes())for f in files})
    put(out/'commitment.json',commitment)
    print('Committed',sha(encode(commitment)),flush=True)
    csvwrite(out/'generation.csv',metadata)
    timing=[];probes=[];hosts=[];freezes=[]
    for repeat in (1,2):
        predictions={}
        for sid in sorted(cases,key=lambda x:sha(f'{x}/{repeat}'.encode())):
            spec=cases[sid];e=spec[1];header=dict(case=sid,e=e,run=repeat)
            start=time.perf_counter_ns()
            gen=generate(exe,spec)
            worker=subprocess.Popen([exe/'solve',e,str(repeat)],stdin=gen.stdout,stdout=subprocess.PIPE,preexec_fn=cap)
            gen.stdout.close()
            result,_=worker.communicate(timeout=180)
            if gen.wait(timeout=180) or worker.returncode:raise ValueError((sid,worker.returncode))
            fields=dict(**header,wall_ns=time.perf_counter_ns()-start)
            for line in result.decode().splitlines():
                kind,*r=line.split(',')
                if kind=='P':predictions[sid]=list(map(int,r))
                elif kind=='I':fields['stream_ns']=int(r[0])
                elif kind=='M':fields['peak_kib']=int(r[0])
                elif kind=='T':timing.append(dict(**header,method=r[0],**dict(zip(('round','discover_ns','verify_project_ns','answer_ns','total_ns','batch4096_ns'),r[1:],strict=True))))
                elif kind=='D':probes.append(dict(**header,**dict(zip(('round','direct3_ns','verify_only_ns','project_only_ns'),r,strict=True))))
                else:raise ValueError(kind)
            hosts.append(fields)
            print('pass',repeat,sid,'e',e,'elapsed s',round(fields['wall_ns']/1e9,2),flush=True)
        put(out/f'proofs{repeat}.json',predictions)
        freezes.append(sha(encode(predictions)))
    if freezes[0]!=freezes[1]:raise ValueError('repeat drift')
    csvwrite(out/'timings.csv',timing);csvwrite(out/'probes.csv',probes);csvwrite(out/'hosts.csv',hosts)
    put(out/'freeze.json',{p.name:sha(p.read_bytes())for p in out.iterdir()})
    put(out/'reveal.json',dict(cases=expected,seed=key))
    print('frozen',freezes,flush=True)
if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    dest.mkdir(parents=True,exist_ok=False)
    seed=(json.loads((HERE/'evidence/reveal.json').read_text())['seed']if len(sys.argv)<3 else secrets.token_hex(32))
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='explicit-')as target:
        run(build(target),dest,seed)
