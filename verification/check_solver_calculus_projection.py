"""Independent replay of a six-parameter trial background.

All interval endpoints here are integers on a 176-bit grid. This reviewer
factors the individual events, expands the square of the *rounded* residual
on each cell and integrates that polynomial directly. Its separate fit
check verifies the six normal equations before rounding.
"""
from fractions import Fraction as Q
from math import floor,ceil,factorial,isqrt

P = 176
U = 1<<P
GRID = 10**12
ZERO = (0,0)


def need(v):
    if not v:
        raise ValueError("unverified split, trial fit or full energy")


def box(a,b=None):
    return floor(a*U),ceil((a if b is None else b)*U)


def add(x,y):
    return x[0]+y[0],x[1]+y[1]


def minus(x,y):
    return x[0]-y[1],x[1]-y[0]


def scale(x,k):
    return (x[0]*k,x[1]*k) if k>=0 else (x[1]*k,x[0]*k)


def div(x,k):
    return x[0]//k,-(-x[1]//k)


def times(x,y):
    a,b = x
    c,d = y
    vs = a*c,a*d,b*c,b*d
    return min(vs)>>P,-(-max(vs)>>P)


def edge(x,t):
    # For sigma=+1,-1, solve U'+sigma U=t^k by the terminating
    # derivative series. Integrals against 1 use the ordinary primitive.
    powers = [(U,U)]
    for _ in range(5):
        powers.append(times(powers[-1],t))
    inv = (U**2//x[1],-(-U**2//x[0]))
    out = []
    for k in range(5):
        p = q = ZERO
        for j in range(k+1):
            t0 = scale(powers[k-j],factorial(k)//factorial(k-j))
            p = minus(p,t0) if j%2 else add(p,t0)
            q = minus(q,t0)
        out.extend((times(x,p),div(powers[k+1],k+1),times(inv,q)))
    return out


def gram(g,i,j):
    return g[3*(i%3+j%3)+i//3+j//3]


def square(coeff,g):
    value = ZERO
    for i,c in enumerate(coeff):
        if c==ZERO:
            continue
        for j in range(i+1):
            if coeff[j]!=ZERO:
                term = times(times(c,coeff[j]),gram(g,i,j))
                value = add(value,term if i==j else scale(term,2))
    return value


def split(n,cap,least,logs):
    # Check every prime valuation, including the final zero-valued event.
    k,factors = n,{}
    while k>1:
        p = least[k]
        k //= p
        factors[p] = factors.get(p,0)+1
    divisors = [(1,1)]
    for p in factors:
        divisors.extend([(d*p,-v) for d,v in divisors])
    s = ZERO
    for p,power in factors.items():
        small = large = 0
        for d,mu in divisors:
            exponent = power-int(d%p==0)
            if d<=cap:
                small += mu*exponent
            else:
                large += mu*exponent
        need(small+large==int(len(factors)==1))
        s = add(s,scale(logs[p],small))
    return (logs[next(iter(factors))] if len(factors)==1 else ZERO),s


def check_fit(g,rhs,fit):
    # Verified residual correction in the infinity norm. An inverse of
    # the midpoint matrix gives a strict bound on all admissible solves.
    def mid(x):
        return Q(x[0]+x[1],2*U)
    def rad(x):
        return Q(x[1]-x[0],2*U)

    gram_rows = [[gram(g,i,j) for j in range(6)] for i in range(6)]
    matrix = [[mid(x) for x in row]+[mid(rhs[i])]+[Q(j==i) for j in range(6)]
              for i,row in enumerate(gram_rows)]
    for i in range(6):
        pivot = matrix[i][i]
        need(pivot>0)
        matrix[i] = [x/pivot for x in matrix[i]]
        for k in range(6):
            if k!=i:
                matrix[k] = [x-matrix[k][i]*y for x,y in zip(matrix[k],matrix[i])]
    imax = max(sum(map(abs,row[7:])) for row in matrix)
    width = max(sum(map(rad,row)) for row in gram_rows)
    scale_error = imax*width
    need(scale_error<1)
    result = [row[6] for row in matrix]
    radius = (scale_error*max(map(abs,result))+imax*max(map(rad,rhs)))/(1-scale_error)
    for x,y in zip(fit,result,strict=True):
        need(x-Q(1,GRID)<y-radius<=y+radius<=x)


def tick(x):
    return Q(ceil(x*GRID),GRID)


def root(x):
    n = isqrt(int(x*2**192))
    return Q(n+int(n*n<x*2**192),2**96)


def project(window,full,a,b,low,high,lo,cap,l):
    y,x = window["Y"],window["X"]
    need(125<=x<=21952 and lo<y and lo<a<=b<lo+1 and l.bits>=4096)
    l.charge(6144+x*96)
    proposed = l.witness.get("s5",l.witness)["fit"]
    need(type(proposed) is list and len(proposed)==6)
    fit = list(map(l.q,proposed))
    need(all(abs(v)<=10**18 and (v*GRID).denominator==1 for v in fit))
    r,stream = l.helper("range"),l.helper("energy")
    span_min,span = 2*l.log(low,128)[0],2*l.log(high,128)[1]
    initial = edge(box(a,b),box(low-span,high-span_min))
    least = list(range(x+1))
    for p in range(2,isqrt(x)+1):
        if least[p]==p:
            for n in range(p*p,x+1,p):
                least[n] = min(least[n],p)
    logs = [ZERO]
    for i in range(1,x+1):
        v = stream.ln(i)
        logs.append((v>>(stream.P-P),-(-(v+stream.EPS)>>(stream.P-P))))
    v = stream.T+stream.gamma()
    c,d = (v>>(stream.P-P),-(-(v+stream.EPS+3)>>(stream.P-P))),ZERO
    field = [box(-u) for u in fit]
    extra = residual = A = B = ZERO
    rhs = [ZERO]*6
    last = initial
    for n in range(1,x+1):
        local,s = split(n,cap,least,logs)
        if n<y:
            c,d = add(c,div(local,n)),minus(d,local)
        if n<lo or n==x:
            continue
        if n>lo:
            A,B = add(A,div(s,n)),minus(B,s)
            field[0],field[3] = add(field[0],div(s,n)),minus(field[3],s)
        end = edge(box(n+1),logs[n+1])
        g = [minus(h,t) for h,t in zip(end,last)]
        if n<y:
            extra = add(extra,square([c,(-U,-U),ZERO,d],g))
        residual = add(residual,square(field,g))
        for j in range(6):
            rhs[j] = add(rhs[j],add(times(A,gram(g,j,0)),times(B,gram(g,j,3))))
        last = end
    check_fit([minus(h,t) for h,t in zip(last,initial)],rhs,fit)
    extra,cost = [tick(Q(z[1],U)) for z in (extra,residual)]
    fl,fh = l.pair(full)
    need(min(extra,cost,fl)>=0)
    parent = tick(fh)
    local,short = root(span*(parent+extra)),root(span*cost)
    w = dict(method="projected_cells",order=1,M=cap,floor_A=lo,A=l.dyadic(a,b,96),energy_start=y,
             full=full,parent_upper=str(parent),extra=str(extra),fit=proposed,short_squared=str(cost),
             local=str(local),short=str(short),span_upper=str(r.hi(span)),degree_cap=2,strict_left=True,
             H_through=lo,long_background="local-short",local_background="(x*(log(x)-1-gamma)-H_A(x))/sqrt(x)",
             grid=GRID)
    return tick(local+short),w
