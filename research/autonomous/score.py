"""Score only complete frozen banks, independently evaluating both word conventions."""
import sys,json,csv,hashlib,collections,statistics as st,math,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import verify as V
sys.set_int_max_str_digits(6000)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,rows):
    # The archived CSV byte contract is LF on every platform.
    with path.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def direct(src,written):
    a,c,x=V.source(src);v=x
    order=list(range(16))
    for i in (order[::-1] if written else order):
        v=V.matvec(a[i%len(a)],v)
    return list(map(str,V.matvec(c,v)))
def use_proof(src,p,written):
    b=p['cert'];y=V.matvec([list(map(int,r))for r in b['W']],list(map(int,src['x'])))
    h=[[V.scaled(row,b['rank']) for row in m]for m in b['G']]
    for j in (reversed(range(16)) if written else range(16)):
        y=V.mul(h[j%len(h)],y)
    return list(map(str,V.mul([V.scaled(v,b['rank']) for v in b['R']],y)))
def recheck(d,bank,confirm,cert,src):
    # The source-order variant is reconstructed only from the frozen checker.
    # Both mathematical conventions are checked again through direct multiplication.
    import types
    module=V
    if confirm:
        module=types.ModuleType('written')
        code=Path(V.__file__).read_text().replace('for j in range(t):','for j in reversed(range(t)):')
        exec(compile(code,'verified_word_order','exec'),module.__dict__)
    neg=0;proofs=0
    for i,rr in cert.items():
        for method,p in rr.items():
            if 'cert' in p:
                module.check(src[i],p,method=='partition');proofs+=1
                if method=='portfolio':neg+=module.corrupt(src[i],p,False)
    print(bank,'proofs',proofs,'rejected',neg,flush=True)
def resolve(root,out,checks=True):
    cases=[];times=[];paired=[]
    for prefix in ['','confirm-']:
        base=root/('confirm' if prefix else '.')
        V.require(all((base/'evidence'/v/'freeze.json').is_file() for v in ('control','science')))
        for f,h in V.load(base/'lab/commitments.json').items():
            p=base/('blind' if f in ['control.json','science.json'] else 'lab')/f
            V.require(sha(p)==h)
        for b in ['control','science']:
            bank=prefix+b;d=base/'evidence'/b
            freeze=V.load(d/'freeze.json');inp=base/'blind'/(b+'.json')
            for p,k in [(inp,'input'),(d/'certificates.json','certificates'),(d/'raw.csv','raw')]:V.require(sha(p)==freeze[k])
            cert=V.load(d/'certificates.json');src={v['id']:v for v in V.load(inp)}
            truth={a['id']:a for a in V.load(base/'lab'/('answers-'+b+'.json'))}
            V.require(set(cert)==set(src)==set(truth))
            if checks:recheck(d,bank,bool(prefix),cert,src)
            raw=collections.defaultdict(list)
            for r in csv.DictReader((d/'raw.csv').open()):raw[r['id'],r['method'],r['run']].append(r)
            for (i,m,run),rr in raw.items():
                V.require(len(rr)==3)
                med={k:int(st.median([int(a[k] or 0)for a in rr])) for k in ('whole_ns','call_ns','verify_ns','prep_ns','closure_ns','refine_ns','assemble_ns','project_ns','eval_ns')}
                times.append(dict(bank=bank,id=i,method=m,run=run,**med,status=rr[0]['status'],r=rr[0]['r'],min_ns=min(int(z['whole_ns'])for z in rr),max_ns=max(int(z['whole_ns'])for z in rr)))
            for i,g in src.items():
                def row(method):return raw[i,method,'1'][0]
                rr=cert[i];z=rr['portfolio'];a=truth[i];u=row('portfolio')
                s=row('stock');sto='shape' if s['status']=='stock-shape' else 'native' if s['helper']=='constructed'else 'fallback' if s['status']=='ok'else s['status']
                rankok=z['cert']['rank']==a['rank']
                target=[a['y8'],a['y16']]
                correct=z['y']==target
                cyc=direct(g,False);prod=direct(g,True)
                V.require(prod==target[1])
                ok=use_proof(g,z,True)==prod and use_proof(g,z,False)==cyc
                for method,p in rr.items():
                    if 'refused' in p:continue
                    V.require(p['y']==[target[0],prod if prefix else cyc])
                    if method not in ('direct','partition'):V.require(p['cert']['rank']==a['rank'])
                V.require(rankok and ok)
                compressed=a['rank']<g['n']
                cases.append(dict(bank=bank,id=i,name=a['name'],family=a['family'],n=g['n'],rank=a['rank'],chosen=z['cert']['kind'],rank_ok=int(rankok),raw_answers_ok=int(correct),both_orders_ok=int(ok),compressed=int(compressed),strict_success=int(compressed and rankok and correct),proof_B=u['proof_B'],partition_r=row('partition')['r'],stock=sto,cap64=row('cap64')['status'],inputs_B=u['inputs_B'],peak=u['peak'],ops=u['ops']))
                paired.append(dict(bank=bank,id=i,chronological=cyc,written=prod,equal=prod==cyc))
            group=[x for x in cases if x['bank']==bank]
            print(bank,len(group),{k:sum(z[k]for z in group)for k in ('rank_ok','raw_answers_ok','compressed','strict_success','both_orders_ok')},flush=True)
    write(out/'cases.csv',cases);write(out/'timings.csv',times);(out/'order-results.json').write_bytes(V.encode(paired))
if __name__=='__main__':resolve(ROOT,ROOT,'--quick' not in sys.argv)
