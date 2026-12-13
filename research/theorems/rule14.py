"""Post-selection stress tests for REFEREE.md. Standard Python only."""
from collections import Counter
from itertools import combinations, product
import json

def words(n):
    return map(''.join, product('01', repeat=n))

def runs(x):
    return (x+x[0]).count('10')

def table(rule):
    result = {format(i,'03b'):str((rule >> i)&1) for i in range(8)}
    def step(x):
        w = x[-1]+x+x[:1]
        return ''.join(result[w[i:i+3]] for i in range(len(x)))
    return step

B, T = table(14), table(184)

def equal(x):
    return ''.join('1' if x[i-1] == bit else '0' for i,bit in enumerate(x))

def until(x, step, allowed, limit):
    for t in range(limit+1):
        if x in allowed:
            return t
        if t < limit:
            x = step(x)
    raise ValueError((x,limit))

def cycle(n):
    return {(w*n)[:n] for w in ('0011','0110','1100','1001')}

def local():
    bad = []
    for w in words(4):
        a,b,c,d = map(int,w)
        diff = int(equal(B(w))[2])-int(T(equal(w))[2])
        assert diff == b*c*(a-d)
        if diff:
            bad.append(w)
    assert bad == ['0111','1110']
    for w in words(5):
        assert B(w)[1:4] != '111'
    # The same current for uniform rules does not guarantee arbitrary switches.
    A,C = table(12),table(15)
    for w in words(4):
        for step in A,B,C:
            assert (step(w)[1:3]=='10') == (w[:2]=='01')
    assert A('00000')=='00000' and C('00000')=='11111'
    return bad

def critical():
    cases = []
    for n in range(4,17,4):
        target = cycle(n)
        times = Counter()
        for x in words(n):
            if 4*runs(x)!=n:
                continue
            y = B(x)
            assert runs(y)==runs(x) and equal(B(y))==T(equal(y))
            times[until(x,B,target,n//2)] += 1
        cases.append(dict(n=n,total=sum(times.values()),times=dict(sorted(times.items()))))
    return cases

def traffic():
    cases = []
    for q in range(1,10):
        target = {'01'*q,'10'*q}
        t = Counter()
        for occupied in combinations(range(2*q),q):
            x = ''.join('1' if j in occupied else '0' for j in range(2*q))
            t[until(x,T,target,q-1)] += 1
        assert max(t)==q-1
        cases.append(dict(q=q,total=sum(t.values()),longest=max(t)))
    return cases

def blocks(x,r):
    if not x:
        return Counter()
    w = x*(1+(r+len(x)-1)//len(x))
    return Counter(w[i:i+r] for i in range(len(x)))

def padding():
    # The histogram differences test the interface estimate for all local
    # observables of the given width at once, independent of conservation.
    tests = relax = 0
    wrong = None
    for n in range(1,9):
        for orig in words(n):
            k=runs(orig)
            if wrong is None and 4*runs(orig*2+'0'*(8*k)+'01'*n)!=2*(2*n+4*k):
                wrong=orig
            p=orig.find('0')
            x=orig[p:]+orig[:p] if p>=0 else orig
            previous={}
            for m in (2,8,10):
                pieces=(x*m,'0'*(4*m*k),'01'*(m*n//2))
                y=''.join(pieces)
                N=len(y)
                assert N==4*runs(y)==m*(2*n+4*k)
                if m==2:
                    until(y,B,cycle(N),N//2)
                    relax+=1
                for r in range(1,10):
                    err=blocks(y,r)
                    for piece in pieces:
                        err.subtract(blocks(piece,r))
                    assert sum(map(abs,err.values()))<=6*(r-1)
                    if m==8:
                        previous[r]=err
                    if m==10:
                        assert previous[r]==err
                    tests+=1
    assert wrong=='10'
    return dict(bound_checks=tests,padded_relaxations=relax,unrotated_failure=wrong)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions are required')
    print(json.dumps(dict(local_exceptions=local(),critical=critical(),
                          traffic=traffic(),padding=padding()),indent=2))
