"""Post hoc diagnostic of convergence speed against finite-order Prony."""
from pathlib import Path
from fractions import Fraction as F
from math import comb, isqrt
import csv, time, runpy, sys, hashlib

here=Path(__file__).resolve().parent
base=runpy.run_path(str(here/'run.py'))
models,mul,power,add,scale,norm,need=(base[n] for n in 'MODELS mul power add scale norm need'.split())

def observations(sites,d,n,L):
    y=[]
    for j in range(L+2):
        a,b=add(*(mul(weight,power(site,n+j)) for site,weight in sites))
        need(b==0)
        y.append(a*d**(L+1-j))
    return y
def ratios(y,L):
    a=b=c=0
    for i in range(L+2):
        if i<=L:
            a+=comb(L,i)*y[0]**2
            b+=comb(L,i)*y[1]**2
        c+=comb(L+1,i)*y[0]**2
        y=[x-z for x,z in zip(y,y[1:])]
    return F(b,a),F(c,a)
def prony(y,k):
    a=[[*y[i:i+k],-y[i+k]] for i in range(k)]
    # Bareiss elimination with pivoting
    prev=1
    for i in range(k):
        t=next(j for j in range(i,k) if a[j][i])
        a[i],a[t]=a[t],a[i]
        for j in range(i+1,k):
            for s in range(i+1,k+1):
                x,r=divmod(a[j][s]*a[i][i]-a[i][s]*a[j][i],prev)
                need(r==0)
                a[j][s]=x
        prev=a[i][i]
    p=[F(0)]*k
    for i in reversed(range(k)):
        p[i]=F(a[i][-1]-sum(p[j]*a[i][j] for j in range(i+1,k)),a[i][i])
    return p+[F(1)]
def answer(sites,d):
    p=[(1,0)]
    for z,w in sites:
        p=[add(scale(d,u),mul(v,scale(-1,z))) for u,v in zip([(0,0)]+p,p+[(0,0)])]
    need(all(v==0 for u,v in p))
    return [F(u,d**len(sites))for u,v in p]
def main(target=None):
    rows=[];times=[]
    for name,(d,sites) in models.items():
        for n in [16,64,256,1024,4096]:
            L=max(8,isqrt(n))
            y=observations(sites,d,n,L)
            tic=time.perf_counter_ns()
            r,g=ratios(y,L)
            middle=time.perf_counter_ns()
            annihilator=prony(y,len(sites))
            end=time.perf_counter_ns()
            need(annihilator==answer(sites,d))
            rt,gt=max((F(norm(z),d*d),1+F(norm((d-z[0],z[1])),d*d))for z,w in sites)
            er,eg=abs(r-rt),abs(g-gt)
            digest=hashlib.sha256(','.join(format(x,'x') for x in [r.numerator,r.denominator,g.numerator,g.denominator]).encode()).hexdigest()
            rows.append([name,n,L,len(sites),int(max(er,eg)<=F(1,1000)),int(er*10**9),int(eg*10**9),digest])
            times.append([name,n,L,middle-tic,end-middle])
    print('Prony polynomial identities',len(rows),'both ratios accurate',sum(x[4]for x in rows))
    header='name n L order accurate floor_r2_abs_error_e9 floor_G_abs_error_e9 digest'.split()
    if target:
        target.mkdir()
        for file,v in [('accuracy',[header]+rows),('timing',['name n L ratios_ns prony_ns'.split()]+times)]:
            with (target/(file+'.csv')).open('w')as f:
                csv.writer(f,lineterminator='\n').writerows(v)
    else:
        with (here/'diagnostic/accuracy.csv').open()as f:
            need(list(csv.reader(f))==[header]+[list(map(str,row)) for row in rows])
if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
