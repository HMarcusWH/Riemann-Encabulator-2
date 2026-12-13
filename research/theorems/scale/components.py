"""Independent graph audit of the post-discovery theorem, no solver dependency."""
import time,resource
from math import comb
def moves(n):
    cases=0
    M=(1<<n)-1
    for p in range(1,1<<n):
        if p&(p>>1|p<<(n-1)):continue
        X=[i for i in range(n) if p>>i&1]
        for j,i in enumerate(X):
            if (i-X[j-1])%n==2 or n<3:continue
            # All gaps 1, apart from a 2-gap ahead of start i.
            y=M
            for t in X:y^=1<<((t-1)%n)
            y^=1<<((i-2)%n)
            before=lambda x: (x<<1)&M|x>>(n-1)
            after=lambda x:x>>1|(x&1)<<(n-1)
            A=lambda x:x&~before(x)
            B=lambda x:(x|after(x))&~before(x)
            assert A(y)==p and A(B(y))==p^(1<<i)^(1<<((i-1)%n))
            cases+=1
    return cases
def test(n):
    start=time.perf_counter_ns()
    M=(1<<n)-1
    parents=list(range(M+1))
    def root(x):
        while parents[x]!=x:
            parents[x]=parents[parents[x]]
            x=parents[x]
        return x
    def classify(x):
        L=(x<<1)&M | x>>(n-1)
        k=(x&~L).bit_count()
        return (k,(x&1) if k*2==n else 0)
    for x in range(M+1):
        L=(x<<1)&M | x>>(n-1);R=(x>>1)|(x&1)<<(n-1)
        # direct formulas on complete bitstrings
        for y in ((x&~L),((x|R)&~L)):
            parents[root(x)]=root(y)
    labels={};roots={};counts={}
    for x in range(M+1):
        c=classify(x);r=root(x)
        assert labels.setdefault(c,r)==r and roots.setdefault(r,c)==c
        counts[c]=counts.get(c,0)+1
    for (k,parity),count in counts.items():
        assert count==(1 if k*2==n else 2*comb(n,2*k))
    assert len(labels)==n//2+1+(n%2==0)
    return dict(n=n,states=M+1,components=len(labels),counts=[counts[t] for t in sorted(counts)],
        uncorrected=bool(n%2),moves=moves(n) if n<=13 else None,
        elapsed_ns=time.perf_counter_ns()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    import json
    print(json.dumps(dict(cases=[test(n) for n in range(1,19)],
        naive_counterexample=dict(n=2,x='01',y='10',s=1,reason='Both words fixed. Only these have S=1.'),
        directed_counterexample=dict(n=3,x='000',y='111',s=0,reason='Both maps send 111 to 000 and fix 000.'))))
