"""Verify files, rebuild exact streams and evaluate compact claims independently."""
from pathlib import Path
import hashlib,json,subprocess
import bench as B

def require(ok,what):
    if not ok:raise ValueError(what)

def audit(exe,out):
    read=lambda f:json.loads((out/f).read_bytes())
    c=read('commitment.json')
    frozen=read('freeze.json')
    require(set(frozen)=={'commitment.json','generation.csv','hosts.csv','probes.csv','proofs1.json','proofs2.json','timings.csv'},'manifest')
    for f,h in frozen.items():require(B.sha((out/f).read_bytes())==h,f)
    for f,h in c['source'].items():require(B.sha((B.HERE/f).read_bytes())==h,f)
    require(B.sha((B.HERE/'PROTOCOL.md').read_bytes())==c['protocol']==(B.HERE/'PROTOCOL.sha256').read_text().split()[0],'protocol')
    revealed=read('reveal.json')
    expected=revealed['cases']
    key=revealed['seed']
    require(B.sha(B.encode(expected))==c['reference'] and B.sha(key.encode())==c['seed'],'reference')
    specs=dict(B.suite(key))
    require(specs=={sid:r['command']for sid,r in expected.items()},'schedule')
    proofs=read('proofs1.json')
    require(proofs==read('proofs2.json') and set(proofs)==set(specs)==set(c['inputs']),'coverage')
    for sid,spec in sorted(specs.items(),key=lambda item:-int(item[1][1])):
        p=proofs[sid]
        oracle=expected[sid]['oracle']
        require(all(t=='-' or int(t)==x for t,x in zip(oracle.split(),[p[0],*p[3:]],strict=True)),sid)
        gen=B.generate(exe,spec)
        proc=subprocess.Popen([exe/'audit',spec[1],*map(str,p)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,preexec_fn=B.cap)
        digest=hashlib.sha256()
        total=0
        while block:=gen.stdout.read(1<<20):
            digest.update(block)
            proc.stdin.write(block)
            total+=len(block)
        proc.stdin.close()
        result=proc.stdout.read()
        require(proc.wait(timeout=180)==0 and result.strip()==b'7',sid)
        require(gen.wait(timeout=180)==0 and gen.stderr.read().strip().decode()==oracle,sid)
        require(total==1<<int(spec[1]) and c['inputs'][sid]==dict(e=int(spec[1]),sha256=digest.hexdigest()),sid)
        print('verified',sid,'n',total,flush=True)
    print('Verified',len(specs),'streams, all claims and',7*len(specs),'negative controls.',flush=True)
