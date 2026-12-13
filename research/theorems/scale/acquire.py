import os,sys,json,subprocess,tempfile,pathlib,hashlib,time,resource,csv,platform,shutil
P=pathlib.Path
HERE=P(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE))
import kernel
out=P(sys.argv[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
def put(n,data):
    (out/n).write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def go(*args):
    start=time.perf_counter_ns()
    try:
        q=subprocess.run(list(map(str,args)),capture_output=True,text=True,check=True,timeout=120)
    except (subprocess.TimeoutExpired,subprocess.CalledProcessError) as e:
        (out/'failures.txt').open('a').write(str(e)+' '+str(e.stderr))
        raise
    return q.stdout,time.perf_counter_ns()-start,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
def savecsv(n,rows):
    with (out/n).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run():
    rc=shutil.which('rustc') or str(P.home()/'.cargo/bin/rustc')
    assert go('sha256sum','-c','PROTOCOL.sha256')[0].endswith('OK\n')
    put('host.json',dict(system=platform.platform(),rust=go(rc,'--version')[0].strip(),python=sys.version,compiler='-C opt-level=3 -C overflow-checks=on --edition=2021',clock=time.get_clock_info('perf_counter').implementation))
    with tempfile.TemporaryDirectory() as t:
        exe=P(t)/'rings'
        go(rc,'--edition=2021','-C','opt-level=3','-C','overflow-checks=on','rings.rs','-o',exe)
        output={}; raw=[];certs=[];cost=[]
        for turn in (1,2):
            for k in (['local','finite','prefix'][::1 if turn==1 else -1]):
                s,wall,rss=go(exe,k); tab={}
                for line in s.splitlines():
                    i,w,ns,rows,v=json.loads(line);tab[i,w]=v
                    raw.append(dict(pass_id=turn,method=k,rule=i,width=w,rows=rows,ns=ns,rank_loss=len(v)))
                assert len(tab)==768
                if k in output:assert output[k]==tab
                else:output[k]=tab
                cost.append(dict(pass_id=turn,method=k,wall_ns=wall))
        savecsv('search.csv',raw);savecsv('process.csv',cost)
        assert output['local']==output['finite']
        for (i,w),vs in output['local'].items():
            certs.append(dict(rule=i,width=w,kernel=vs,prefix=output['prefix'][i,w]))
        put('frozen.json',certs)
        start=time.perf_counter_ns()
        put('potentials.json',[[kernel.build(c['rule'],c['width'],v) for v in c['kernel']] for c in certs])
        elapsed=time.perf_counter_ns()-start
        pair=kernel.choose(output['local'])
        pair['frozen_sha256']=sha(out/'frozen.json')
        put('pair.json',pair)
        print('Pair',pair,flush=True)
        ab=pair['v'][:2]
        timings=[];tensors=[]
        for turn in (1,2):
            for e in range(8,29,4):
                checks=[]
                for k in ['generate','scan','reverse','direct'][::1 if turn==1 else -1]:
                    # Fresh Python wrapper isolates the maximum RSS of a single child.
                    result,wall,rss=go(sys.executable,'-IB','measure.py',exe,k,pair['a'],pair['b'],*ab,e)
                    ans,ns,child=json.loads(result)
                    timings.append(dict(pass_id=turn,p=e,method=k,value=ans,ns=ns,child_rss_kib=child))
                    if k!='generate':checks.append(ans)
                assert len(set(checks))==1
                savecsv('explicit.csv',timings)
            result,wall,rss=go(sys.executable,'-IB','transfer.py',*ab,turn)
            d=json.loads(result);tensors.extend(d['rows'])
            if turn==1:put('weighted.json',d['answers'])
            else:assert d['answers']==json.loads((out/'weighted.json').read_text())
        savecsv('implicit.csv',tensors)
        put('build.json',dict(potential_ns=elapsed,peak_process_rss_incl_rustc_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss))
if __name__=='__main__':run()
