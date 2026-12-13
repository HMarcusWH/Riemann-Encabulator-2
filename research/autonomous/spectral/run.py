"""PR 340 finite filter. Guess on integer arrays. Holdout inputs used only after discovery."""
from pathlib import Path
import sys,hashlib,json,math,csv,statistics,time,resource,subprocess,os
from fractions import Fraction as F
from math import comb
ROOT=Path(__file__).resolve().parent
orders=(1,2,4,8,15,16,32,64,128,256,512,1024)
def need(ok):
    if not ok:raise ValueError('claim rejected')
def blob(z):return json.dumps(z,sort_keys=True,separators=(',',':')).encode()
def digest(z):return hashlib.sha256(blob(z)).hexdigest()
def pair(a,b):return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def scale(a,f):return a[0]*f,a[1]*f
def direct(m):
    # Independent ordinary convolution of the two binomial factors
    c=[comb(m,j)for j in range(m+1)]
    v=[[0,0]for _ in range(2*m+1)]
    for i,x in enumerate(c):
        for j,y in enumerate(c):v[i+j][j%2]+=x*y*(-1 if (i+(j>>1))%2 else 1)
    return list(map(tuple,v))
def guess(examples):
    from sympy import Matrix
    log=[]
    for lag in range(1,4):
        design=[]
        for m,q in examples:
            for k in range(1,len(q)):
                row=[scale(q[k-j] if k>=j else (0,0),f)for j in range(lag+1)for f in (k,m,1)]
                design.extend([[v for a,b in row for v in (a,-b)],[v for a,b in row for v in (b,a)]])
        ns=Matrix(design).nullspace()
        log.append([lag,len(design),len(design[0]),len(ns)])
        # One-dimensional over Gaussian rationals. Normalise the coefficient of k a_k.
        if len(ns)==2:
            v=ns[0];a,b=v[:2];den=a*a+b*b
            if not den:continue
            out=[]
            for i in range(0,len(v),2):
                c,d=v[i:i+2];p,q=(a*c+b*d)/den,(a*d-b*c)/den
                need(p.is_integer and q.is_integer)
                out.append([int(p),int(q)])
            return dict(rule=out,log=log)
    raise ArithmeticError('no unique short rule')
def derived(m,rule):
    x=[(1,0)]
    for k in range(1,2*m+1):
        q=(0,0)
        for j in range(3):
            f=plus(plus(scale(rule[j*3],k),scale(rule[3*j+1],m)),rule[3*j+2])
            if j==0:need(f==(k,0));continue
            if k>=j:q=plus(q,pair(f,x[k-j]))
        a,b=q;need(a%k==b%k==0);x.append((-a//k,-b//k))
    return x
def analytic(m):
    # Direct specialization of P A' = m P' A.
    a=[(1,0)]
    for k in range(1,2*m+1):
        u,v=a[-1];x,y=a[-2] if k>1 else (0,0)
        s=(m-k+1)*(-u-v)+(2*m-k+2)*y
        t=(m-k+1)*(u-v)-(2*m-k+2)*x
        need(not s%k and not t%k);a.append((s//k,t//k))
    return a
def prove(c):
    # Every coefficient at lag j must be p_j [(k-j) - m j].
    p=((1,0),(-1,1),(0,-1))
    need(c['rule']==[list(scale(x,y))for j,x in enumerate(p) for y in (1,-j,-j)])
    need(c['rule'][0]==[1,0])
def group(a):
    maps=[]
    for row in zip(*a):
        z={}
        for j,x in enumerate(row):
            if x:z.setdefault(abs(x),[]).append((j,1 if x>0 else -1))
        maps.append(z)
    return maps
def compressed(g,h):
    out=[]
    for groups in g:
        a=b=0
        for d,indices in groups.items():
            u=v=0
            for j,x in indices:
                l,r=h[j]
                if x==1:u+=l;v+=r
                else:u-=r;v-=l
            a+=d*u;b+=d*v
        out.append((a,b))
    return out
def ordinary(a,h):
    def evaluate(row):
        u=v=0
        for d,(x,y) in zip(row,h,strict=True):
            if d<0:u+=d*y;v+=d*x
            elif d:u+=d*x;v+=d*y
        return (u,v)
    return [evaluate(row)for row in zip(*a)]
def intervals(m,q,src):
    h=src['bounds'][m*m-1:m*m+2*m]
    den=src['den']*4**m
    z=compressed(group(q),h);need(z==ordinary(q,h))
    rr,ii=([F(x,den) for x in row] for row in z)
    def square(a):
        l,r=a
        return 0 if l<=0<=r else min(l*l,r*r),max(l*l,r*r)
    sizes=[x+y for x,y in zip(square(rr),square(ii))]
    return dict(m=m,real=list(map(str,rr)),imag=list(map(str,ii)),magnitude2=list(map(str,sizes)))
def check(c):
    prove(c);src=json.loads((ROOT/'bounds.json').read_bytes())
    need(c['goal']==digest(src))
    # Independent additive dynamic programming from P^0 to P^1024.
    q=[(1,0)];v=[]
    for m in range(1,1025):
        buf=[(0,0)]*(2*m+1)
        for j,(a,b) in enumerate(q):
            buf[j]=plus(buf[j],(a,b))
            buf[j+1]=plus(buf[j+1],(-a-b,a-b))
            buf[j+2]=plus(buf[j+2],(b,-a))
        q=buf
        if m<=15 or m in orders:
            need(q==derived(m,c['rule'])==analytic(m))
            need(digest(q)==c['hashes'][str(m)])
        if m<=15:v.append(intervals(m,q,src))
    need(v==c['intervals'] and digest(v)==src['reference'])
    r=[F(y['magnitude2'][1])/F(x['magnitude2'][0]) for x,y in zip(v,v[1:])]
    need(all(t<F(1,16)for t in r))
    return str(max(r))
def tamper(c):
    cnt=0
    for j in range(len(c['rule'])):
        z=json.loads(blob(c));z['rule'][j][0]+=1
        try:prove(z)
        except ValueError:cnt+=1
        else:raise ValueError('alteration survived')
    need(cnt==9);return cnt
def measure(rep,dest):
    import sympy
    data=json.loads((ROOT/'bounds.json').read_bytes());raw=[]
    def bench(m,name,fun):
        out=fun()
        for i in range(5):
            t=time.perf_counter_ns();v=fun();dt=time.perf_counter_ns()-t;need(v==out)
            raw.append([rep,m,name,i+1,dt])
        return out
    tr=[(m,direct(m))for m in range(2,8)]
    c=bench(0,'search',lambda:guess(tr));bench(0,'prove',lambda:prove(c))
    c.update(goal=digest(data),hashes={},intervals=[])
    for m in range(1,16):
        a=derived(m,c['rule']);c['intervals'].append(intervals(m,a,data))
        c['hashes'][str(m)]=digest(a)
    stats=[]
    for m in (orders if rep==1 else reversed(orders)):
        a=bench(m,'discovered',lambda:derived(m,c['rule']))
        need(a==bench(m,'analytic',lambda:analytic(m)))
        if m<=256:need(a==bench(m,'binomial',lambda:direct(m)))
        c['hashes'][str(m)]=digest(a)
        g=bench(m,'group',lambda:group(a))
        if m<=15:
            h=data['bounds'][m*m-1:m*m+2*m]
            need(bench(m,'ordinary_intervals',lambda:ordinary(a,h))==bench(m,'grouped_intervals',lambda:compressed(g,h)))
        stats.append([m,2*m+1,(m+1)**2,2*m,sum(bool(x) for row in a for x in row),sum(map(len,g)),max(abs(x).bit_length()for row in a for x in row)])
    t=time.perf_counter_ns();mx=check(c);elapsed=time.perf_counter_ns()-t
    cbytes=blob(c);(dest/f'cert{rep}.json').write_bytes(cbytes)
    host=dict(rejections=tamper(c),peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,check_ns=elapsed,max_ratio=mx,proof_B=len(cbytes))
    (dest/f'host{rep}.json').write_bytes(blob(host))
    for name,fields,a in [('raw','rep m method round ns',raw),('orders','m coefficients convolution_pairs recurrence_steps nonzero_scalars groups max_bits',sorted(stats))]:
        with (dest/f'{name}{rep}.csv').open('w')as f:
            w=csv.writer(f);w.writerow(fields.split());w.writerows(a)
    print('Gaussian coefficient discovery',c['log'],c['rule'],float(F(mx)),host['proof_B'],flush=True)
if __name__=='__main__':
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    dest=Path(sys.argv[-1]).resolve()
    if sys.argv[1]=='check':
        a=(dest/'cert1.json').read_bytes();need(a==(dest/'cert2.json').read_bytes());c=json.loads(a)
        print('evidence verified',float(F(check(c))),tamper(c))
    elif sys.argv[1]=='worker':measure(int(sys.argv[2]),dest)
    else:
        dest.mkdir(parents=True)
        for r in [1,2]:subprocess.run([sys.executable,'-IB',__file__,'worker',str(r),dest],check=True,timeout=120)
        need((dest/'cert1.json').read_bytes()==(dest/'cert2.json').read_bytes())
