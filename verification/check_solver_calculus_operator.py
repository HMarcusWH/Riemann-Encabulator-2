"""Independent spectral checks by congruence, exact solves and direct secants."""
from fractions import Fraction as Q
from math import comb, factorial


def need(ok):
    if not ok:
        raise ValueError("invalid spectral input or witness")


def vec(v,n,l):
    need(type(v) is list and len(v)==n)
    return list(map(l.q,v))


def out(v):
    return list(map(str,v))


def show(a):
    return list(map(out,a))


def eye(n):
    return [[Q(i==j) for j in range(n)] for i in range(n)]


def dim(a,l):
    need(type(a) is list and 0<len(a)<=64)
    l.charge(len(a)**3)
    return len(a)


def transpose(a):
    return list(map(list,zip(*a,strict=True)))


def matrix(a,n,l):
    if a=="identity":
        return eye(n)
    need(type(a) is list and len(a)==n)
    rows = [vec(v,n,l) for v in a]
    need(transpose(rows)==rows)
    return rows


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def times(a,b):
    cols = transpose(b)
    return [[dot(row,col) for col in cols] for row in a]


def restrict(a,b):
    return times(b,times(a,transpose(b)))


def combine(terms, n):
    r = [[Q(0)]*n for _ in range(n)]
    for c,a in terms:
        for i,row in enumerate(a):
            for j,x in enumerate(row):
                r[i][j] += c*x
    return r


def inertia(a):
    """Use a hyperbolic plane for a zero diagonal, avoiding a pivot perturbation."""
    pos,neg = 0,0
    while a:
        n = len(a)
        k = next((i for i in range(n) if a[i][i]),None)
        if k is not None:
            pos += a[k][k]>0
            neg += a[k][k]<0
            keep = [i for i in range(n) if i!=k]
            a = [[a[i][j]-a[i][k]*a[k][j]/a[k][k] for j in keep] for i in keep]
        else:
            pivot = next(((i,j) for i in range(n) for j in range(i) if a[i][j]),None)
            if pivot is None:
                break
            pos += 1
            neg += 1
            u,v = pivot
            keep = [i for i in range(n) if i not in pivot]
            a = [[a[i][j]-(a[i][u]*a[v][j]+a[i][v]*a[u][j])/a[u][v] for j in keep] for i in keep]
    return [pos,neg,len(a)]


def basis(arg,n,l):
    if arg=="full":
        return eye(n)
    need(type(arg) is list and 0<len(arg)<=n)
    rows = [vec(v,n,l) for v in arg]
    need(inertia(restrict(eye(n),rows))[0]==len(rows))
    return rows


def lower(a,b):
    h = restrict(eye(len(a)),b)
    f = restrict(a,b)
    if len(b)==1:
        return f[0][0]/h[0][0]
    x = min(v[i]-sum(abs(v[j]) for j in range(len(v)) if j!=i) for i,v in enumerate(a))
    need(inertia(combine([(1,f),(-x,h)],len(b)))[1]==0)
    return x


def flow(g,l):
    path = g["path"]
    need(type(path) is list and 1<=len(path)<=9)
    n = dim(path[0],l)
    l.charge(n**3*len(path))
    b = basis(g["subspace"],n,l)
    k = len(b)
    rows = [restrict(matrix(a,n,l),b) for a in path]

    def at(t,j=0):
        return combine(((comb(i,j)*t**(i-j),a) for i,a in enumerate(rows) if i>=j),k)

    op = g["op"]
    if op=="bracket":
        a,z = l.pair(g["endpoints"])
        need(g["continuity"]=="polynomial" and a<z)
        left,right = inertia(at(a)),inertia(at(z))
        exists = bool(left[2] or right[2] or left[0]!=right[0])
        return (dict(existence=True if exists else None,conditions=[] if exists else ["no_inertia_change"],unique=None),
                dict(left=left,right=right),"exact" if exists else "unresolved")
    t = l.q(g["parameter"])
    if op=="inertia":
        need(inertia(matrix(g["metric"],n,l))[0]==n)
        return dict(counts=inertia(at(t))),dict(restriction=show(at(t))),"exact"
    base = combine([(1,at(t)),(-l.q(g["z"]),restrict(eye(n),b))],k)
    w = dict(matrix=show(base))
    # Verify a two-sided inverse and all differentiated identities, without
    # constructing an inverse or using the producer's elimination algorithm.
    if op=="resolvent":
        if l.claim["inverse"] is None:
            l.charge(k**3)
            nullity = inertia(base)[2]
            need(nullity > 0)
            return dict(inverse=None,residual=None,reason="singular",nullity=nullity),w,"unresolved"
        inv = matrix(l.claim["inverse"],k,l)
        need(times(base,inv)==times(inv,base)==eye(k))
        return dict(inverse=show(inv),residual="0"),w,"exact"
    m = g["order"]
    need(type(m) is int and 0<=m<=8)
    l.charge(n**3*(m+1)**2)
    need(len(l.claim["jets"])==m+1)
    jets = [matrix(a,k,l) for a in l.claim["jets"]]
    need(times(base,jets[0])==eye(k))
    for j in range(1,m+1):
        terms = [(1,times(base,jets[j]))]
        terms += [(comb(j,i)*factorial(i),times(at(t,i),jets[j-i])) for i in range(1,j+1)]
        need(not any(any(row) for row in combine(terms,k)))
    return dict(jets=list(map(show,jets))),dict(w,normalization="ordinary_derivatives"),"exact"


def channel(n,odd,physical):
    b = []
    for i in range(n//2):
        v = [Q(0)]*n
        v[i],v[-1-i] = Q(1),Q(-1 if odd else 1)
        b.append(v)
    if not odd:
        b.append(eye(n)[n//2])
    if physical:
        for k in ([3,5] if odd else [4]):
            coeff = [Q((i-n//2)**k) for i in range(n)]
            row = next((r for r in b if dot(r,coeff)),None)
            if row is not None:
                b.remove(row)
                b = [[x-y*dot(v,coeff)/dot(row,coeff) for x,y in zip(v,row,strict=True)] for v in b]
    return b


def parity(v,odd):
    return v==[(-x if odd else x) for x in reversed(v)]


def symmetric(a):
    return a==[v[::-1] for v in reversed(a)]


def pair(g,l):
    if g["source"]["kind"]=="synthetic_rank_one":
        return rank_one(g,l)
    s = g["source"]
    need(set(s)=={"kind","matrix","level","cutoff"} and s["kind"]=="synthetic")
    n = dim(s["matrix"],l)
    need(type(s["cutoff"]) is int and 1<=s["cutoff"]<=31 and n==2*s["cutoff"]+1)
    need(type(s["level"]) is int and 2<=s["level"]<=2_000_000)
    a = matrix(s["matrix"],n,l)
    need(symmetric(a))
    w = dict(source=l.digest(s),reflection="reversal")
    if g["op"]=="project":
        h = matrix(g["metric"],n,l)
        need(inertia(h)[0]==n and symmetric(h) and g["basis"]=="centered" and g["reflection"]=="reversal")
        need(g["slices"] in ("ambient","physical"))

        def projected(odd):
            b = channel(n,odd,g["slices"]=="physical")
            return dict(dimension=len(b),basis=show(b),form=show(restrict(a,b)) if b else [],
                        metric=show(restrict(h,b)) if b else [])

        return dict(even=projected(False),odd=projected(True),residual="0"),w,"exact"
    need(g["scale"]==dict(level=s["level"],cutoff=s["cutoff"])
         and all(type(v) is int for v in g["scale"].values()))
    if g["op"]=="transport":
        need(set(g["trials"])==set(g["maps"])=={"even","odd"})
        need(set(g["error"])=={"padding","complement","truncation"} and all(l.q(x)>=0 for x in g["error"].values()))

        def trial(key):
            rows = basis(g["maps"][key],n,l)
            v = vec(g["trials"][key],len(rows),l)
            image = times([v],rows)[0]
            need(parity(image,key=="odd") and any(image))
            return dict(norm_squared=str(dot(image,image)),form=str(dot(v,times([v],restrict(a,rows))[0])),
                        trial_norm_squared=str(dot(v,v)),image=out(image))

        return dict(even=trial("even"),odd=trial("odd"),costs=g["error"]),w,"exact"

    def subspace(name):
        key = g[name]
        odd = name=="odd"
        if type(key) is str:
            need(key in ("ambient_"+name,"physical_"+name))
            return channel(n,odd,key.startswith("physical")),key.split("_")[0]
        rows = basis(key,n,l)
        need(all(parity(v,odd) for v in rows))
        return rows,"image"

    e,space = subspace("even")
    o,tag = subspace("odd")
    lo,hi = l.pair(g["tolerance"])
    need(space==tag and e and o and lo>=0)
    def bound(rows):
        value = lower(a,rows)
        if space == "image" and value < 1:
            l.charge(len(rows)**2*(n+len(rows)))
            if not inertia(restrict(combine([(1,a),(-1,eye(n))],n),rows))[1]:
                return Q(1)
        return value

    x,y = bound(e)+lo,bound(o)+lo
    c = dict(even_margin=str(x),odd_margin=str(y),common_margin=str(min(x,y)),
             both=min(x,y)>=0,space=space,source_kind="synthetic")
    return c,dict(w,tolerance_upper=str(hi),ranks=[len(e),len(o)]),"exact" if c["both"] else "unresolved"


def coords(g,n,l):
    v = vec(g["basis"],n,l)
    need(all(x==v[0]+i for i,x in enumerate(v)))
    return v


def secants(d,p):
    return [[x if i==j else (p[i]-p[j])/(i-j) for j in range(len(p))] for i,x in enumerate(d)]


def packed_middle(h,v):
    """Signed digit convolution via four independent sign-separated products."""
    n = len(v)
    width = (max(map(int.bit_length,h))+max(map(int.bit_length,v))+n.bit_length()+7)//8

    def pack(row,sign):
        return int.from_bytes(b"".join(max(0,sign*z).to_bytes(width,"little") for z in row),"little")

    ans = [0]*n
    for s in (-1,1):
        a = pack(h,s)
        for t in (-1,1):
            data = (a*pack(v,t)).to_bytes(width*(3*n-2),"little")
            for i in range(n):
                j = (n-1+i)*width
                ans[i] += s*t*int.from_bytes(data[j:j+width],"little")
    return ans


def large(d,p,v,bits,l):
    n = len(v)
    need(all(z.denominator==1 for row in (d,p,v) for z in row))
    d,p,v = [list(map(int,row)) for row in (d,p,v)]
    precision = bits+2*max(z.bit_length() for row in (d,p,v) for z in row)+n.bit_length()+5
    need(precision<=min(2048,l.bits))
    l.charge(n*(1+n.bit_length())*((precision+31)//32)*2)
    t = 2**bits
    h = [t//i if i else 0 for i in range(1-n,n)]
    w = [x*y for x,y in zip(p,v,strict=True)]
    u,z = packed_middle(h,v),packed_middle(h,w)
    y = [Q(t*d[i]*v[i]+p[i]*u[i]-z[i],t) for i in range(n)]
    error = Q(max(map(abs,p))*sum(map(abs,v))+sum(map(abs,w)),t)
    return y,error


MAX_DIMENSION = 2 * 21_000 + 1


def evaluate(g,l):
    if g["kind"]=="spectral.flow":
        return flow(g,l)
    if g["kind"]=="spectral.pair":
        return pair(g,l)
    op = g["op"]
    if op=="build":
        s = g["source"]
        n = len(g["basis"])
        need(0<n<=MAX_DIMENSION)
        l.charge(n*8)
        x = coords(g,n,l)
        shift = l.q(g["shift"])
        if s["kind"]=="explicit":
            need(set(s)=={"kind","d","psi"})
            d,p = vec(s["d"],n,l),vec(s["psi"],n,l)
        else:
            need(s["kind"]=="pick" and set(s)=={"kind","poles","weights"})
            k = len(s["poles"])
            need(1<=k<=64)
            l.charge(k*n*8)
            poles,weights = vec(s["poles"],k,l),vec(s["weights"],k,l)
            columns = [[1/(pole-u) for pole in poles] for u in x]
            d = [dot([z*z for z in row],weights) for row in columns]
            p = [dot(row,weights) for row in columns]
        return (dict(dimension=n,d=out([z+shift for z in d]),psi=out(p),residual="0",source=s["kind"]),
                dict(shift=g["shift"],off_diagonal="divided_difference"),"exact")
    if op=="compress":
        n = dim(g["matrix"],l)
        a = matrix(g["matrix"],n,l)
        x = coords(g,n,l)
        k = g["center"]
        need(type(k) is int and 0<=k<n)
        d,p = [a[i][i] for i in range(n)],[(x[i]-x[k])*a[k][i] for i in range(n)]
        errs = [[abs(x-y) for x,y in zip(u,v,strict=True)] for u,v in zip(a,secants(d,p),strict=True)]
        rows = list(map(sum,errs))
        return (dict(d=out(d),psi=out(p),residual=str(max(rows))),
                dict(row_bounds=out(rows),matched=sum(row.count(0) for row in errs)),"exact")
    s = g["operator"]
    need(set(s)=={"d","psi"} or (op=="certify" and set(s)=={"matrix"}))
    if op=="apply":
        n = len(g["vector"])
        need(0<n<=MAX_DIMENSION)
        l.charge(8*n)
        d,p,v = vec(s["d"],n,l),vec(s["psi"],n,l),vec(g["vector"],n,l)
        if n>128:
            slope=(p[-1]-p[0])/(n-1)
            if all(x==p[0]+i*slope for i,x in enumerate(p)):
                l.charge(n*4)
                total=sum(v)
                vals=[x*t+slope*(total-t) for x,t in zip(d,v)]
                return (dict(value=out(vals),residual="0"),
                        dict(slope=str(slope),sum=str(total),multiplication="affine"),"exact")
        if n<=128:
            l.charge(2*n*n)
            y,error = [dot(r,v) for r in secants(d,p)],Q(0)
        else:
            y,error = large(d,p,v,g["precision_bits"],l)
        return (dict(value=out(y),residual=str(error)),
                dict(slice=n-1,product_length=3*n-2,multiplication="exact" if n<=128 else "dyadic_floor"),
                "exact" if n<=128 else "enclosed")
    if "matrix" in s:
        n = dim(s["matrix"],l)
        a = matrix(s["matrix"],n,l)
    else:
        n = dim(s["d"],l)
        a = secants(vec(s["d"],n,l),vec(s["psi"],n,l))
    b = basis(g["subspace"],n,l)
    need(set(g["costs"])=={"source","compression","action","truncation"})
    charges = list(map(l.q,g["costs"].values()))
    need(min(charges)>=0)
    err = sum(charges)
    test = g["test"]
    status = "unresolved"
    if test=="positive":
        margin = lower(a,b)-err
        if margin>0:
            status = "positive"
    elif test.get("kind")=="lower":
        need(set(test)=={"kind","margin"})
        margin = l.q(test["margin"])
        shifted = combine([(1,a),(-margin-err,eye(n))],n)
        if not inertia(restrict(shifted,b))[1]:
            status = "lower_bound"
        else:
            margin = lower(a,b)-err
    else:
        need(set(test)=={"direction"})
        v = times([vec(test["direction"],len(b),l)],b)[0]
        need(any(v))
        margin = dot(v,times([v],a)[0])/dot(v,v)+err
        if margin < 0:
            status = "negative_direction"
    return (dict(sign=status,margin=str(margin)),dict(allowance=str(err),rank=len(b)),
            "unresolved" if status=="unresolved" else "exact")


def rank_one(g,l):
    s = g["source"]
    need(set(s)=={"kind","level","cutoff","shift","rho"})
    r,k = s["level"],s["cutoff"]
    need(type(r) is type(k) is int and 2<=r<=400 and 3<=k<=21000)
    a,b = l.log(Q(r*r),128)
    need(k-1<a**4<=b**4<=k)
    c,rho = l.q(s["shift"]),l.q(s["rho"])
    need(rho>=0)
    n = 2*k+1
    l.charge(256+n)
    w = dict(source=l.digest(s),kernel_ranks=[1,2],odd_minor=2**5-2**3,ambient=n,
             reflection="reversal",identity="c*norm_squared+rho*sum_squared")
    if g["op"]=="project":
        need((g["basis"],g["metric"],g["slices"],g["reflection"])==("centered","identity","physical","reversal"))
        return dict(even=dict(dimension=k,moments=[4]),odd=dict(dimension=k-2,moments=[3,5]),residual="0"),w,"exact"
    need(g["scale"]==dict(level=r,cutoff=k) and all(type(v) is int for v in g["scale"].values()))
    if g["op"]=="transport":
        need(g["maps"]==dict(even="physical_even",odd="physical_odd") and set(g["trials"])=={"even","odd"}
             and g["error"]==dict(padding="0",complement="0",truncation="0"))
        l.charge(n*16)
        ans = dict(costs=g["error"])
        for name,sign,orders in [("even",1,[4]),("odd",-1,[3,5])]:
            v = vec(g["trials"][name],n,l)
            need(any(v) and all(t==sign*u for t,u in zip(v,reversed(v))))
            need(all(sum(x*i**p for x,i in zip(v,range(-k,k+1)))==0 for p in orders))
            norm,total = dot(v,v),sum(v)
            ans[name] = dict(norm_squared=str(norm),sum=str(total),form=str(dot(v,[c*u+rho*total for u in v])))
        return ans,w,"exact"
    need(g["even"]=="physical_even" and g["odd"]=="physical_odd")
    left,right = l.pair(g["tolerance"])
    need(left>=0)
    v = str(c+left)
    ok = c>=-left
    w["tolerance_upper"] = str(right)
    return (dict(even_margin=v,odd_margin=v,common_margin=v,both=ok,space="physical",source_kind=s["kind"]),
            w,"exact" if ok else "unresolved")
