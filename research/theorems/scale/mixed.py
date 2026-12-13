"""Exhaustive falsification for the mixed-schedule extension."""
from itertools import product
import json
if not __debug__:raise RuntimeError('assertions off')
def s(x):return sum(x[i]>x[(i+1)%len(x)] for i in range(len(x)))
def gate(r,x):return r>>(4*x[0]+2*x[1]+x[2])&1
def evolve(x,t):return tuple(gate(rule,(x[i-1],x[i],x[(i+1)%len(x)])) for i,rule in enumerate(t))
def maximal():
    ok=[];no=[]
    for rule in range(256):
        for x in product((0,1),repeat=5):
            w=evolve(x,(12,12,rule,12,12))
            if s(w)!=s(x):
                no.append([rule,x,w,s(w)-s(x)]);break
        else:ok.append(rule)
    assert ok==[12,14]
    return dict(candidates=ok,refuted=no)
def reach(A,x):
    seen={x};q=[x]
    while q:
        for u in A[q.pop()]:
            if u not in seen:seen.add(u);q.append(u)
    return seen
def graph(n):
    size=1<<n;M=size-1
    fw=[set() for x in range(size)];rv=[set() for x in range(size)]
    def prev(x):return ((x<<1)&M)|(x>>(n-1))
    def stats(x):
        k=(x&~prev(x)).bit_count()
        return (k,(x&1) if 2*k==n else 0)
    groups={}
    for x in range(size):
        if not (x&prev(x)&prev(prev(x))):groups.setdefault(stats(x),set()).add(x)
    for x in range(size):
        L=prev(x);R=(x>>1)|((x&1)<<(n-1))
        A=~L&x;B=~L&R
        targets=groups[stats(x)]
        for m in range(size):
            y=A|(m&B);assert y in targets
            fw[x].add(y);rv[y].add(x)
    for group in groups.values():
        x=min(group)
        assert reach(fw,x)==group and reach(rv,x)=={v for v in range(size) if stats(v)==stats(x)}
    return dict(n=n,transitions=size**2,edges=sum(map(len,fw)),recurrent=sum(map(len,groups.values())),classes=len(groups))
def test():
    for a,b in product([12,14],repeat=2):
        for l,c,r,t in product((0,1),repeat=4):
            assert (gate(a,(l,c,r))>gate(b,(c,r,t)))==(c>l)
    return dict(maximal=maximal(),graphs=[graph(n) for n in range(1,11)],flux_checks=64)
if __name__=='__main__':print(json.dumps(test(),separators=(',',':')))
