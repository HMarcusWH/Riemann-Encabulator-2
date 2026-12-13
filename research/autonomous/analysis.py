"""Paired summaries, restricted to cases with both answers and a certified minimal representation."""
from pathlib import Path
import statistics as st,csv,math,json
from collections import Counter
ROOT=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader((ROOT/p).open()))
def write(name,x):
    with (ROOT/name).open('w')as f:
        out=csv.DictWriter(f,fieldnames=list(x[0]),lineterminator='\n');out.writeheader();out.writerows(x)
def main():
    cases=read('cases.csv');times={(r['bank'],r['id'],r['method'],int(r['run'])):r for r in read('timings.csv')}
    results=[];paths=[]
    for b in ['control','science','confirm-control','confirm-science']:
        g=[r for r in cases if r['bank']==b];keep=[r for r in g if r['rank_ok']==r['raw_answers_ok']=='1']
        for method in ['plain','krylov','partition','stock','direct','best']:
            ratios=[[],[]];paired=[]
            for r in keep:
                x=r['id']
                bench=[k for k in (['plain','partition']if method=='best'else [method]) if times[b,x,k,1]['status']=='ok']
                if not bench:continue
                both=[]
                for j in [1,2]:
                    t=lambda key:int(times[b,x,key,j]['whole_ns'])
                    c=min(bench,key=t);rel=t('portfolio')/t(c)
                    ratios[j-1].append(rel);both.append(rel)
                    if method=='best':paths.append(dict(bank=b,id=x,run=j,challenger=c,relative=rel))
                paired.append(max(both)<1)
            results.append(dict(bank=b,challenger=method,count=len(paired),wins_both=sum(paired),median1=round(st.median(ratios[0]),4),median2=round(st.median(ratios[1]),4),geo1=round(st.geometric_mean(ratios[0]),4),geo2=round(st.geometric_mean(ratios[1]),4)))
        print(b,'actual',len(keep),'stock',Counter(r['stock']for r in g),'cap',Counter(r['cap64']for r in g),'choice',Counter(r['chosen']for r in g),'part loss',sum(int(r['partition_r'])>int(r['rank'])for r in g),'max peak',max(int(r['peak'])for r in g))
        print('min-max proof',min(int(r['proof_B'])for r in g),max(int(r['proof_B'])for r in g))
        print('medians whole,verify',[(j,*(st.median(int(times[b,x['id'],'portfolio',j][k])for x in keep)for k in ['whole_ns','verify_ns','closure_ns','refine_ns','project_ns','eval_ns']))for j in [1,2]])
    write('paired.csv',results);write('best.csv',paths)
    for i in (1,2):
        r=read('spectral/evidence/raw'+str(i)+'.csv')
        print('spectral',i,[(m,k,int(st.median(int(t['ns'])for t in r if t['m']==m and t['method']==k)))for m,v in [('0',['search','prove']),('15',['grouped_intervals','ordinary_intervals']),('256',['discovered','analytic','binomial']),('1024',['discovered','analytic'])] for k in v])
if __name__=='__main__':main()
