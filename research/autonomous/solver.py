"""Blinded measurement. Takes only one public input path, an output path, and executable paths."""
import csv,hashlib,json,math,os,random,resource,signal,statistics,sys,subprocess,time
from pathlib import Path
from fractions import Fraction
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify as V
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'native/companions/discovery'))
import discover as D
clock=time.perf_counter_ns
def fracrow(v):
    d=math.lcm(*(x.denominator for x in v))
    return [str(d),[str(int(x*d))for x in v]]
def stock(g,nat):
    n=g['n'];a=g['A'];c=g['C']
    data={'kind':'quotient','dimension':n,'operators':a,'outputs':c}
    if n>24 or len(a)>6 or len(c)>24 or len(V.encode(data))>D.MAX_BYTES:return dict(ok=False,error='stock-shape')
    if any(len(x.lstrip('-'))>256 for m in a+[c] for row in m for x in row):return dict(ok=False,error='stock-width')
    t=clock()
    mat=lambda m:[[Fraction(x) for x in r] for r in m]
    w=D.Work(40_000_000,16384,integer_dots=True,prepared_columns=True);trace=[]
    ca=mat(c);aa=list(map(mat,a));prep=clock()-t;t=clock()
    try:q=D.quotient(ca,aa,n,w,trace,str(nat))
    except (D.LimitReached,ValueError,ArithmeticError)as exc:return dict(ok=False,error='stock-'+str(exc))
    close=clock()-t;t=clock()
    z=dict(kind='stock',W=[[str(x)for x in r] for r in q['basis']],rank=len(q['basis']),G=[[fracrow(r)for r in m]for m in q['actions']],R=[fracrow(r)for r in q['output_map']])
    build=clock()-t;t=clock()
    x=V.matvec([[int(x)for x in r]for r in z['W']],list(map(int,g['x'])))
    project=clock()-t;t=clock();ans=[]
    for length in [8,16]:
        y=x
        for j in range(length):y=V.mul([(int(d),list(map(int,row))) for d,row in z['G'][0 if length==8 else j%len(a)]],y)
        ans.append(list(map(str,V.mul([(int(d),list(map(int,row))) for d,row in z['R']],y))))
    return dict(ok=True,cert=z,y=ans,prep_ns=prep,closure_ns=close,assemble_ns=build,project_ns=project,eval_ns=clock()-t,ops=w.operations,peak=w.peak_bits,helper=next((e['status']for e in trace if e['step']=='native_coordinate_solve'),'none'))
def write(p,r):
    with p.open('w')as f:
        w=csv.DictWriter(f,fieldnames=r[0].keys(),lineterminator='\n');w.writeheader();w.writerows(r)
def freeze(inp,d,exe,nat):
    sys.set_int_max_str_digits(6000)
    d.mkdir(parents=True); bank=V.load(inp)
    assert len(bank)==len({r['id']for r in bank})
    for g in bank:V.source(g)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    def timeout(*_):raise TimeoutError
    signal.signal(signal.SIGALRM,timeout)
    def cap():resource.setrlimit(resource.RLIMIT_AS,(512<<20,512<<20))
    cap(); ledger=[];records={}; summaries=[]
    methods=['portfolio','plain','krylov','partition','stock','direct','cap64']
    for iteration in range(2):
        rng=random.Random(718+iteration);child=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,preexec_fn=cap)
        for g in (bank[::-1]if iteration else bank):
            key=g['id'];bucket=records.setdefault(key,{})
            for epoch in range(4):
                order=methods[:];rng.shuffle(order)
                for name in order:
                    signal.alarm(120)
                    t=clock()
                    if name=='stock':a=stock(g,nat)
                    else:
                        # Keep even opaque identifiers out of the native search.
                        data={k:g[k]for k in ['A','C','n','x']};data.update(route='portfolio' if name=='cap64'else name,bits=64 if name=='cap64' else 16384)
                        child.stdin.write(V.encode(data)+b'\n');child.stdin.flush()
                        line=child.stdout.readline()
                        if not line:raise RuntimeError((key,name,'worker stopped',child.wait()))
                        a=json.loads(line)
                    calc=clock()-t;t2=clock()
                    status='ok';k='';size=rank=minimum=0
                    if not a['ok']:
                        status=a['error'];receipt={'refused':status}
                    elif name=='direct':receipt={'y':a['y']}
                    else:
                        b=a['cert'];rank=b['rank'];k=b['kind']
                        receipt=dict(goal=V.digest(g),cert=b,y=a['y'])
                        wire=V.encode(receipt);size=len(wire)
                        minimum=V.check(g,json.loads(wire),name=='partition')
                        if minimum<rank:status='sufficient-only'
                    end=clock();signal.alarm(0)
                    if name in bucket:assert bucket[name]==receipt
                    else:bucket[name]=receipt
                    if epoch:
                        row=dict(id=key,n=g['n'],inputs_B=len(V.encode(g)),run=iteration+1,round=epoch,method=name,status=status,chosen=k,r=rank,minimum=minimum,proof_B=size,call_ns=calc,verify_ns=end-t2 if size else 0,whole_ns=end-t)
                        for f in ('prep_ns','closure_ns','refine_ns','assemble_ns','project_ns','eval_ns','ops','setup_ops','peak','setup_peak','helper','options'):row[f]=a.get(f,'')
                        ledger.append(row)
            if len(ledger)%210==0:print('completed rows',len(ledger),flush=True)
        child.stdin.close();assert child.wait()==0
        summaries.append(dict(iteration=iteration+1,peak_worker_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,peak_supervisor_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
        (d/'certificates.json').write_bytes(V.encode(records))
        write(d/'raw.csv',ledger);write(d/'memory.csv',summaries)
    h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    freeze={'input':h(inp),'certificates':h(d/'certificates.json'),'raw':h(d/'raw.csv'),'source':{p.name:h(p) for p in [ROOT/'core/src/main.rs',ROOT/'solver.py',ROOT/'verify.py',ROOT/'PROTOCOL.md']},'binary':h(exe),'helper':h(nat)}
    (d/'freeze.json').write_bytes(V.encode(freeze));print('frozen',h(d/'freeze.json'),len(records),flush=True)
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    freeze(*[Path(v).resolve() for v in sys.argv[1:]])
