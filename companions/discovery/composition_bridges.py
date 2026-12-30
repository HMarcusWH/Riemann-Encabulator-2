"""Atomic examples. The proposals use rational elimination and direct products."""
from fractions import Fraction as Q
from math import comb, factorial


def show(item):
    return [show(v) for v in item] if isinstance(item, (list, tuple)) else str(item)


def vec(xs):
    return list(map(Q,xs))


def matrix(rows):
    return list(map(vec, rows))


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def act(a,x):
    return [dot(row,x) for row in a]


def eliminate(a, y=None):
    """The small systems here are nonsingular. Retain the pivot product."""
    n = len(a)
    m = [vec(row)+[Q(0 if y is None else y[i])] for i,row in enumerate(a)]
    det = Q(1)
    for i in range(n):
        k = next((k for k in range(i,n) if m[k][i]), None)
        if k is None:
            return Q(0), None
        if k != i:
            m[i],m[k] = m[k],m[i]
            det = -det
        p = m[i][i]
        det *= p
        m[i] = [x/p for x in m[i]]
        for k in range(n):
            if k != i:
                m[k] = [x-m[k][i]*v for x,v in zip(m[k], m[i])]
    return det, [row[-1] for row in m]


def solve(a,y):
    _, result = eliminate(a,y)
    if result is None:
        raise ValueError("singular recovery")
    return result


def make(tag,key,d,c,ask,roles,book):
    xs,w = vec(d["nodes"]),vec(d["masses"])
    if tag in ("B01","B06") and key in ("block","hankel"):
        ms = [Q(t["moment"]) for t in c["mixed" if tag == "B01" else "moments"]]
        h = roles.hankel(ms,3)
        extra = dict(K=roles.hankel(ms,4)) if tag=="B01" else dict(J=roles.hankel(ms[1:],3))
        return dict(H=h, determinant=str(eliminate(h)[0]), **extra)
    if tag == "B01":
        h = matrix(c["block"]["H"])
        if key == "masks":
            v = vec(d["probe"])
            error = Q(d["allowance"])
            parts = [[0,Q(),Q()] for i in range(3)]
            for i,x in enumerate(xs):
                for j,y in enumerate(xs):
                    region = 0 if x*y <= 2 else 1 if x*y < 8 else 2
                    parts[region][0] += 1
                    parts[region][1] += v[i]*v[j]*h[i][j]
                    parts[region][2] += v[i]*v[j]*(x*y)**2
            rank_one = dot([x*x for x in xs],v)**2
            alias = sum(v)**2 + 2*dot(xs,v)**2
            shifted = [[z-Q(int(i==j),100) for j,z in enumerate(row)] for i,row in enumerate(h)]
            minors = [eliminate([r[:i] for r in shifted[:i]])[0] for i in range(1,4)]
            roles.premise(min(minors)>0,"positive_margin")
            return dict(masks=show(parts), energy=str(dot(v,act(h,v))), rank_one=str(rank_one),alias=str(alias),
                        pointwise_error=str(error*sum(map(abs,v))**2), operator_error=str(3*error),
                        margin=str(Q(1,100)-3*error), leading_minors=show(minors))
        if key == "range":
            k = matrix(c["block"]["K"])
            ms = [Q(t["moment"]) for t in c["mixed"]]
            response = solve(h,ms[4:7])+[Q(0)]
            z = [-u for u in solve(h,ms[3:6])]+[Q(1)]
            y = [u-t*dot(response,z)/dot(z,z) for u,t in zip(response,z)]
            b, t = ms[4:8], ms[8]
            b[-1] += Q(d["change"])
            pairing = dot(z,b)
            extended = [row+[value] for row,value in zip(k,b)]+[b+[t]]
            direction = [-t*u/pairing for u in z]+[Q(1)] if pairing else None
            return dict(kernel=show(z), response=show(y), compatible=not pairing,
                        pairing=str(pairing), extension=show(extended), direction=show(direction) if pairing else None,
                        energy=str(dot(direction,act(extended,direction))) if pairing else None)
    if tag == "B02":
        m = roles.moments(d,5)
        b = m[2:4]
        if key == "series":
            jets = [matrix(a) for a in c["jets"]["jets"]]
            values = [-dot(b,act(a,b))/factorial(i) for i,a in enumerate(jets)]
            values[0] += Q(d["scalar"])
            return dict(coefficients=show([0,0]+values), derivatives=show([0,0]+
                        [factorial(i+2)*x for i,x in enumerate(values)]), normalization="power_series")
        if key == "stationary":
            y = [-v for v in act(matrix(c["inverse"]["inverse"]),b)]
            coeffs = vec(c["series"]["coefficients"])
            return dict(response=show(y), order=str(next(j for j,x in enumerate(coeffs) if x)),
                        second=c["series"]["derivatives"][2], third=c["series"]["derivatives"][3],
                        kernel=["0","0","1"], complement=d["interval"])
    if tag == "B03":
        m0,m1,m2 = [Q(t["moment"]) for t in c["moments"]]
        if key == "bound":
            y0,y1 = vec(d["dual"])
            optimum = (m1-xs[1]*m0)/(xs[2]-xs[1])
            primal = [0,m0-optimum,optimum]
            slack = [int(i==2)-y0-y1*x for i,x in enumerate(xs)]
            return dict(rows=d["training"], primal=show(primal), dual=d["dual"], slack=show(slack),
                        optimum=str(optimum), prediction=str(dot([x*x for x in xs],primal)))
        if key == "recovered":
            a = [[x**i for x in xs] for i in d["recovery"]]
            weights = solve(a,[m0,m1,m2])
            return dict(rows=d["recovery"], solution=show(weights),
                        prediction=str(dot([x**3 for x in xs],weights)), determinant=str(eliminate(a)[0]))
    if tag == "B04":
        rates = [x/2 for x in xs]
        slots = [(rates[0],0),(rates[0],1),(rates[1],0),(rates[2],0)]
        if key == "gram":
            g = [[factorial(i+j)/(x+y)**(i+j+1) for y,j in slots] for x,i in slots]
            return dict(slots=show(slots), gram=show(g), determinant=str(eliminate(g)[0]))
        if key == "identity":
            amplitude = [w[0],Q(1),w[1],w[2]]
            jets = [sum(a*(-1)**k*comb(j+k,k)/x**(j+k+1) for (x,j),a in zip(slots,amplitude))
                    for k in range(6)]
            return dict(substitution=d["substitution"], jacobian="dx=-x dt", value=c["laplace"]["value"],
                        convergence="Re(s)>-1/2", taylor_at_zero=show(jets))
    if tag == "B05":
        grid = range(-5,6)
        if key == "pick":
            poles = [sign*(x+Q(d["translate"])) for sign in (-1,1) for x in xs]
            weights = [Q(t["residue"][0]) for t in c["poles"]]*2
            a = [[1/(p-i) for i in grid] for p in poles]
            g = [[sum(m*v[i]*v[j] for m,v in zip(weights,a)) for j in range(11)] for i in range(11)]
            for i,row in enumerate(g):
                row[i] += Q(d["shift"])
            return dict(poles=show(poles), weights=show(weights), matrix=show(g),
                        cauchy_minor=str(eliminate([row[:6] for row in a])[0]), ranks=[6,11,2])
        if key == "basis":
            def delta(i):
                return (-1)**(i+4)*comb(8,i+4) if -4 <= i <= 4 else 0
            seeds = [[delta(i) for i in grid], [delta(i+1)+delta(i-1) for i in grid],
                     [delta(i+1)-delta(i-1) for i in grid]]
            image = [[v*(1+i*i) for v,i in zip(row,grid)] for row in seeds]
            a = matrix(c["pick"]["matrix"])
            return dict(seeds=show(seeds), image=show(image), dimensions=[2,1],
                        gram=show([[dot(x,y) for y in image] for x in image]),
                        form=show([[dot(x,act(a,y)) for y in image] for x in image]))
    if tag == "B06":
        h = matrix(c["hankel"]["H"])
        m = [Q(t["moment"]) for t in c["moments"]]
        if key == "batch":
            app, _ = ask(roles.relation(c,"batch"))
            return dict(application=app, solutions=show([solve(h,m[3:6]),solve(h,m[4:7])]))
        if key == "joint":
            book.pay(32, attempts=1, nodes=1)
            ok, _ = ask(roles.relation(c,"joint"))
            changed, _ = ask(roles.relation(c,"changed"))
            alt = solve(matrix(c["hankel"]["J"]),[m[4],m[5],m[6]+1])
            common = vec(c["batch"]["solutions"][0])
            return dict(joint=ok, changed=changed, common=show(common), independent_changed=show(alt),
                        separator=show([-v for v in common]+[0,0,1]))
        if key == "tensor":
            terms = [dict(weight=str(a), vector=show([1,x,x*x])) for x,a in zip(xs,w)]
            inverse = [solve(h,[int(i==j) for j in range(3)]) for i in range(3)]
            return dict(terms=terms, shape=[3,3,3], axis=d["axis"], columns=[0,3,6],
                        inverse=show(inverse), rank="3")
        if key == "law":
            a = vec(c["joint"]["common"])
            values = m[:6]
            for i in d["holdouts"]:
                values.append(dot(a,values[i-3:i]))
            taps = [-v for v in a]+[1]
            return dict(taps=show(taps), holdouts=d["holdouts"], predictions=show(values[6:]),
                        evaluations=show([sum(t*x**j for j,t in enumerate(taps)) for x in xs]),
                        all_indices=True)
    raise ValueError("unregistered bridge")


def conclusion(tag,d,c):
    if tag == "B01":
        r,m = c["range"],c["masks"]
        return dict(compatible=r["compatible"], pairing=r["pairing"],determinant=c["block"]["determinant"],
                    energy=m["energy"], rank_one=m["rank_one"], alias=m["alias"], margin=m["margin"],
                    perturbed_energy=r["energy"], decision=c["decision"]["sign"])
    if tag == "B02":
        x = c["stationary"]
        return dict(contact_order=x["order"], second=x["second"], third=x["third"],
                    crossing=c["bracket"]["existence"] and x["order"]=="3", transverse=False)
    if tag == "B03":
        a,b = c["bound"], c["recovered"]
        return dict(minimum=a["optimum"],prediction=a["prediction"],observed=c["moments"][2]["moment"],
                    extremizer_recovers=a["prediction"]==c["moments"][2]["moment"],
                    recovered=b["solution"],next=b["prediction"],held_out=c["unknown"]["moment"])
    if tag == "B04":
        return dict(value=c["identity"]["value"], determinant=c["gram"]["determinant"],
                    residue=c["remaining"]["residue"], surviving_order=str(c["filter"]["surviving"][0]),
                    scope="local_germ")
    if tag == "B05":
        return dict(ranks=c["pick"]["ranks"], physical_dimensions=c["basis"]["dimensions"], canonical=False,
                    margin=c["pair"]["common_margin"], scope="synthetic_image")
    if tag == "B06":
        return dict(rank=c["tensor"]["rank"], taps=c["law"]["taps"], predictions=c["law"]["predictions"],
                    joint=c["joint"]["common"], changed_joint=False, all_indices=True)
    raise ValueError("unknown atomic problem")
