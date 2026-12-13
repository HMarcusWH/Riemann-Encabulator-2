"""Offline replay or fresh rerun of the complete explicit experiment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bench as B
from check import audit,require
import argparse,csv,json,secrets,statistics,tempfile,io

def summarize(out,write=False):
    def table(name):
        with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))
    proofs=json.loads((out/'proofs1.json').read_bytes())
    cases=json.loads((out/'reveal.json').read_bytes())['cases']
    timing,probe,hosts=map(table,['timings','probes','hosts'])
    result=[]
    for sid,r in cases.items():
        _,e,kind=r['command']
        n=1<<int(e)
        expected=1 if int(e)==28 else 5
        for rep in (1,2):
            def select(rows):return [v for v in rows if v['case']==sid and v['e']==e and int(v['run'])==rep]
            def med(rows,field):
                require(sorted(int(v['round']) for v in rows)==list(range(1,expected+1)),sid)
                return statistics.median(int(v[field]) for v in rows)
            host,=select(hosts)
            row=dict(case=sid,family=kind,n=n,run=rep,rank=proofs[sid][0],claim_B=len(B.encode(proofs[sid])),
                     peak_kib=int(host['peak_kib']),stream_ns=int(host['stream_ns']))
            for method in ('enc','ordinary'):
                chosen=[v for v in select(timing) if v['method']==method]
                for v in chosen:require(sum(int(v[k+'_ns']) for k in ('discover','verify_project','answer'))==int(v['total_ns']),sid)
                for metric in ('discover_ns','verify_project_ns','answer_ns','total_ns','batch4096_ns'):
                    row[method+'_'+metric]=med(chosen,metric)
            for metric in ('direct3_ns','verify_only_ns','project_only_ns'):
                row[metric]=med(select(probe),metric)
            row['enc_over_ordinary']=row['enc_total_ns']/row['ordinary_total_ns']
            result.append(row)
    result.sort(key=lambda r:(r['n'],r['family'],r['run']))
    require(len(timing)==312 and len(probe)==156 and len(hosts)==36,'round count')
    low=[r for r in result if r['family']=='low' and r['n']<1<<28]
    def byrun(metric):
        return [statistics.geometric_mean(metric(r)for r in low if r['run']==rep)for rep in(1,2)]
    summary=dict(eligible_per_run=len(low)//2,enc_over_ordinary_geo=byrun(lambda r:r['enc_over_ordinary']),
        prepared4096_ratio_geo=byrun(lambda r:r['enc_batch4096_ns']/r['ordinary_batch4096_ns']),
        enc_lower_both_n=[n for n in sorted({r['n']for r in low}) if all(r['enc_over_ordinary']<1 for r in low if r['n']==n)],
        peak_kib=max(r['peak_kib']for r in result),claim_bytes=[f(r['claim_B']for r in result)for f in(min,max)],
        explicit_bytes_per_pass=sum(r['n']for r in result)//2)
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(result[0]),lineterminator='\n')
    w.writeheader();w.writerows(result)
    for name,payload in [('cases.csv',buf.getvalue().encode()),('summary.json',B.encode(summary))]:
        if write:
            with (out/name).open('xb') as f:f.write(payload)
        else:
            if name=='summary.json':
                observed=json.loads((out/name).read_bytes())
                for k in ('enc_over_ordinary_geo','prepared4096_ratio_geo'):
                    require(all(abs(a-b)<1e-10 for a,b in zip(observed.pop(k),summary[k],strict=True)),name)
                require(observed=={k:v for k,v in summary.items() if k in observed} and len(observed)==len(summary)-2,name)
            else:require((out/name).read_bytes()==payload,name)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['check','run','fresh'])
    parser.add_argument('path',type=Path)
    args=parser.parse_args()
    out=args.path.resolve()
    generate=args.action!='check'
    if generate:out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='explicit-') as temp:
        exe=B.build(temp,check=not generate)
        if generate:
            seed=secrets.token_hex(32) if args.action=='fresh' else json.loads((B.HERE/'evidence/reveal.json').read_bytes())['seed']
            B.run(exe,out,seed)
        audit(exe,out)
        summarize(out,write=generate)
