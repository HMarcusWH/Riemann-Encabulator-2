"""Independent checks on the raw basis, with no solver or generator imports."""
from math import isqrt,prod

def prime(p):
    return p>=2 and not any(p%i==0 for i in range(2,isqrt(p)+1))

def verify(records,proof,rank,answer):
    if len(records)!=len(proof):return False
    seen={}; factors=[]
    for (a,b,c,d,h,j,x,y),(p,e,u,v) in zip(records,proof):
        if p not in seen:
            if not prime(p):return False
            seen[p]=[]
        if not (1<=e<=63 and u>0 and v>0):return False
        r=p**e
        # Project h onto the two left eigenlines, keeping denominator r-1.
        g,k=h*a+j*c,h*b+j*d
        left=(r*h-g,r*j-k)
        right=(g-h,k-j)
        for (f,t),lam,amt in ((left,1,u),(right,r,v)):
            if f*a+t*c!=lam*f or f*b+t*d!=lam*t or f*x+t*y!=amt*(r-1):return False
        seen[p].append(e)
        # Binary powering of the original matrices, independently of eigenvalues.
        for _ in range(5):
            x,y=a*x+b*y,c*x+d*y
            a,b,c,d=a*a+b*c,b*(a+d),c*(a+d),b*c+d*d
        factors.append(h*x+j*y)
    # Sorted coin coverage. The supplied challenge domain has no gaps.
    count=1
    for weights in seen.values():
        top=0
        for e in sorted(weights):
            if e>top+1:return False
            top+=e
        count*=top+1
    while len(factors)>1:
        factors=[a*b for a,b in zip(factors[::2],factors[1::2])]+(factors[-1:] if len(factors)%2 else [])
    return count==rank and factors==[answer]
