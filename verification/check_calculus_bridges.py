"""Independent proof checks for exact, finite, labeled atomic bridges."""
from fractions import Fraction as Q
from math import comb, factorial, prod
from itertools import product


def need(v, msg="atomic bridge failed"):
    if not v:
        raise ValueError(msg)


def show(x):
    return [show(y) for y in x] if type(x) in (list, tuple) else str(x)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def apply(a,b):
    return [dot(row,b) for row in a]


def gram(x,y):
    return [[dot(a,b) for b in y] for a in x]


def det(a):
    # Cofactor expansion is sufficient for these minors of order <= 4.
    return sum((-1)**i*x*det([row[:i]+row[i+1:] for row in a[1:]])
               for i,x in enumerate(a[0])) if a else Q(1)


def mat(xs):
    return [list(map(Q,v)) for v in xs]


def isolation(tag, key, d, goal, index=0):
    """Check the actual receiver against every pole, even in a linked prefix."""
    # Do not use the radius builder or the supplied list of centers to
    # decide which singularities exist. Positive weights rule out cancellation.
    poles = [Q(x)*Q(-1,2) for x in d["nodes"]]
    if tag=="B04" and key in ("part","filter"):
        center, = goal["centers"]
        series, = goal["series"]
    else:
        center, series = goal["center"], goal["series"]
    need(center==[str(poles[index]),"0"])
    radius = Q(series["radius"])
    need(radius>0 and all(abs(center-poles[index])>2*radius
                          for i,center in enumerate(poles) if i!=index))
    if tag=="B04" and key=="part":
        need(series["principal"]==[["1","0"],[d["masses"][0],"0"]])
    if tag=="B05":
        need(series["principal"]==[[d["masses"][index],"0"]])


def verify(tag, key, d, c, t, replay, raw, book, roles):
    def same(value):
        need(raw(t) == raw(value), "invalid "+key+" translation")

    xs = list(map(Q,d["nodes"]))
    w = list(map(Q,d["masses"]))
    m = [dot(w,[x**j for x in xs]) for j in range(10)]
    h = [m[i:i+3] for i in range(3)]
    k = [m[i:i+4] for i in range(4)]
    jh = [m[i+1:i+4] for i in range(3)]
    if tag in ("B01","B06") and key in ("block","hankel"):
        moments = c["mixed" if tag == "B01" else "moments"]
        need([v["moment"] for v in moments] == show(m[:len(moments)])
             and all(v["measure"] == "atomic_v1" and v["assessment"] == "exact" for v in moments))
        vandermonde = prod(x-y for i,x in enumerate(xs) for y in xs[:i])
        need(det(h) == prod(w)*vandermonde**2 > 0)
        extra = dict(K=show(k)) if tag=="B01" else dict(J=show(jh))
        same(dict(H=show(h), determinant=str(det(h)), **extra))
        return
    if tag == "B01":
        if key == "masks":
            v = list(map(Q,d["probe"]))
            entries = [(x*y, v[i]*v[j]) for i,x in enumerate(xs) for j,y in enumerate(xs)]
            need(all(h[i][j] == (1+x*y)**2 for i,x in enumerate(xs) for j,y in enumerate(xs)))
            masks = []
            for part in (lambda z:z<=2, lambda z:2<z<8, lambda z:z>=8):
                region = [(p,q) for p,q in entries if part(p)]
                masks.append([len(region),sum(q*(1+p)**2 for p,q in region),sum(q*p*p for p,q in region)])
            energy = dot(v,apply(h,v))
            rank_one = sum(a[2] for a in masks)
            alias = sum(a[1]-a[2] for a in masks)
            need(energy == rank_one+alias and alias == sum(v)**2 + 2*dot(v,xs)**2)
            delta = Q(d["allowance"])
            perturb = sum(delta*abs(u*v0) for u in v for v0 in v)
            shifted = [[z-Q(i==j,100) for j,z in enumerate(row)] for i,row in enumerate(h)]
            minors = [det([r[:i] for r in shifted[:i]]) for i in range(1,4)]
            need(min(minors)>0 and 3*delta < Q(1,100))
            same(dict(masks=show(masks), energy=str(energy), rank_one=str(rank_one),alias=str(alias),
                      pointwise_error=str(perturb),operator_error=str(3*delta),margin=str(Q(1,100)-3*delta),
                      leading_minors=show(minors)))
            return
        need(key == "range" and c["rank"]["counts"] == [3,0,1])
        a,b,e = xs
        z = [-a*b*e,a*b+a*e+b*e,-a-b-e,Q(1)]
        need(apply(k,z) == [0]*4)
        need(type(t["response"]) is list and len(t["response"]) == 4)
        y = [roles.number(x,1024) for x in t["response"]]
        need(dot(y,z) == 0 and apply(k,y) == m[4:8] and dot(y,m[4:8]) == m[8],
             "missing orthogonal canonical response")
        border = m[4:8]
        border[-1] += Q(d["change"])
        pairing = dot(z,border)
        ext = [row+[v] for row,v in zip(k,border)] + [border+[m[8]]]
        direction = energy = None
        if pairing:
            need(type(t["direction"]) is list and len(t["direction"]) == 5)
            v = [roles.number(x,1024) for x in t["direction"]]
            energy = dot(v,apply(ext,v))
            need(energy < 0, "missing negative direction")
            energy,direction = str(energy),show(v)
        same(dict(response=show(y), kernel=show(z), extension=show(ext), compatible=pairing==0,
                  pairing=str(pairing), direction=direction, energy=energy))
        return
    if tag == "B02":
        inv = mat(c["inverse"]["inverse"])
        a,b = [r[:2] for r in h[:2]],m[2:4]
        y = apply(inv,b)
        second = Q(d["scalar"])-dot(y,b)
        third = dot(y,y)
        fourth = -dot(y,apply(inv,y))
        # Confirm the derivative convention by convolving the matrix and
        # normalized inverse series back to I up to degree two.
        jets = [mat(v) for v in c["jets"]["jets"]]
        need(jets[0] == inv and apply(a,y) == b and third > 0)
        for j in (1,2):
            for r,s in zip(gram(a,jets[j]),jets[j-1]):
                need(all(x == -j*z for x,z in zip(r,s)))
        if key == "series":
            coeff = [0,0,second,third,fourth]
            same(dict(coefficients=show(coeff), derivatives=show([v*factorial(j) for j,v in enumerate(coeff)]),
                      normalization="power_series"))
            return
        need(key == "stationary")
        # det(path) = t^2 (c det(A+tI) - b^T adj(A+tI)b).
        path = [mat(rows) for rows in roles.contact_path(d)]
        for t0 in map(Q,(-2,-1,0,1,2)):
            block = [[sum(p[i][j]*t0**k for k,p in enumerate(path)) for j in range(3)] for i in range(3)]
            u,v = a[0][0]+t0,a[1][1]+t0
            d0 = u*v-a[0][1]**2
            numerator = v*b[0]**2-2*a[0][1]*b[0]*b[1]+u*b[1]**2
            need(det(block) == t0**2*(Q(d["scalar"])*d0-numerator))
        same(dict(response=show([-v for v in y]), order="2" if second else "3",
                  second=str(2*second), third=str(6*third), kernel=["0","0","1"], complement=d["interval"]))
        return
    if tag == "B03":
        V = [[x**i for x in xs] for i in range(3)]
        need([v["moment"] for v in c["moments"]] == show(m[:3]))
        if key == "bound":
            need(type(t["primal"]) is list and len(t["primal"]) == 3)
            x = [roles.number(u,512) for u in t["primal"]]
            y = list(map(Q,d["dual"]))
            slack = [int(i==2)-dot(y,[1,v]) for i,v in enumerate(xs)]
            need(min(x+slack)>=0 and apply(V[:2],x) == m[:2] and x[2] == dot(m[:2],y)
                 and dot(x,slack)==0, "infeasible or non-sharp mass bound")
            same(dict(rows=[0,1], primal=show(x), dual=show(y), slack=show(slack),
                      optimum=str(x[2]), prediction=str(dot(V[2],x))))
            return
        need(key == "recovered" and det(V) != 0)
        # Unique exact solution is necessarily the minimum-norm one.
        need(apply(V,w) == m[:3])
        same(dict(rows=[0,1,2], solution=show(w), determinant=str(det(V)), prediction=str(m[3])))
        return
    if tag == "B04":
        rates = [x/2 for x in xs]
        slots = [(rates[0],0),(rates[0],1),(rates[1],0),(rates[2],0)]
        if key == "gram":
            g = [[factorial(i+j)/(x+y)**(i+j+1) for y,j in slots] for x,i in slots]
            factor = Q(1)
            for k,(x,i) in enumerate(slots):
                factor *= Q(factorial(i)**2)/(2*x)**(2*i+1)
                for y,_ in slots[:k]:
                    if y != x:
                        factor *= ((x-y)/(x+y))**2
            need(det(g) == factor > 0)
            same(dict(slots=show(slots), gram=show(g), determinant=str(factor)))
            return
        s = Q(d["argument"])
        value = sum(m/(s+x) for m,x in zip(w,rates))+1/(s+rates[0])**2
        need(key=="identity" and c["laplace"]["value"]==str(value)==c["mellin"]["value"]
             and c["laplace"]["error"]==c["mellin"]["error"]=="0")
        jets = []
        for i in range(6):
            integral = sum(a*factorial(i)/x**(i+1) for a,x in zip(w,rates))+factorial(i+1)/rates[0]**(i+2)
            jets.append((-1)**i*integral/factorial(i))
        same(dict(substitution="x=exp(-t)", jacobian="dx=-x dt", value=str(value),
                  convergence="Re(s)>-1/2", taylor_at_zero=show(jets)))
        return
    if tag == "B05":
        grid = range(-5,6)
        poles = [sign*(Q(d["translate"])+x) for sign in (-1,1) for x in xs]
        mass = w+w
        C = [[1/(p-i) for i in grid] for p in poles]
        slope = [sum(a*b for a,b in zip(mass,col)) for col in zip(*C)]
        diag = [Q(d["shift"])+sum(a*b*b for a,b in zip(mass,col)) for col in zip(*C)]
        a = [[diag[i] if i==j else (slope[i]-slope[j])/(i-j) for j in range(11)] for i in range(11)]
        if key == "pick":
            # Use Cauchy's determinant identity instead of elimination.
            need([z["residue"] for z in c["poles"]] == [[str(x),"0"] for x in w])
            minor = prod((poles[j]-poles[i])*(i-j) for j in range(6) for i in range(j))
            minor /= prod(p-i for p in poles for i in list(grid)[:6])
            need(minor and min(mass)>0 and slope[0]!=slope[1])
            for i,j in product(range(11),repeat=2):
                direct = sum(t*row[i]*row[j] for t,row in zip(mass,C))+Q(d["shift"])*(i==j)
                need(a[i][j] == direct == a[10-i][10-j])
            same(dict(poles=show(poles),weights=show(mass),matrix=show(a),ranks=[6,11,2],cauchy_minor=str(minor)))
            return
        need(key == "basis" and c["proj"]["even"]["dimension"] == 6 and c["proj"]["odd"]["dimension"] == 5
             and c["source"]["d"] == show(diag) and c["source"]["psi"] == show(slope)
             and c["action"]["value"] == show(a[-1]))
        # Verify the full slice on each basis element, including lag zero.
        kernel = [Q(1,j) if j else Q() for j in range(-10,11)]
        for i,j in product(range(11),repeat=2):
            need(a[i][j] == (i==j)*diag[i]+kernel[10+i-j]*(slope[i]-slope[j]))
        row = [0]+[(-1)**i*comb(8,i) for i in range(9)]+[0]
        plus,minus = row[1:]+[0],[0]+row[:-1]
        seeds = [row, [x+y for x,y in zip(plus,minus)], [x-y for x,y in zip(plus,minus)]]
        for j,v in enumerate(seeds):
            need(all(dot(v,[i**p for i in grid]) == 0 for p in range(8)) and
                 all(x == (-1 if j==2 else 1)*y for x,y in zip(v,reversed(v))))
        basis = [[(i*i+1)*v for i,v in zip(grid,z)] for z in seeds]
        metric = gram(basis,basis)
        form = gram(basis,[apply(a,v) for v in basis])
        need(det(metric)>0)
        residual = [[x-y/2 for x,y in zip(u,v)] for u,v in zip(form,metric)]
        need(all(det([row[:i] for row in residual[:i]])>0 for i in (1,2,3)))
        same(dict(seeds=show(seeds), image=show(basis), dimensions=[2,1], gram=show(metric), form=show(form)))
        return
    need(tag=="B06")
    if key == "batch":
        app = t["application"]
        result = replay(roles.relation(c,"batch"),app)
        need(result["members"]==[True,True])
        vectors = []
        for solution,target in zip(app["evidence"]["leaf"],(m[3:6],m[4:7]),strict=True):
            vector = [Q(0)]*3
            for i,x in solution["certificate"]["solution"]:
                vector[i] = Q(x)
            need(apply(h,vector) == target)
            vectors.append(vector)
        same(dict(application=app, solutions=show(vectors)))
    elif key == "joint":
        book.pay(32, attempts=1, nodes=1)
        need(replay(roles.relation(c,"joint"),t["joint"])["member"] is True)
        need(replay(roles.relation(c,"changed"),t["changed"])["member"] is False)
        common = list(map(Q,c["batch"]["solutions"][0]))
        need(apply(h,common) == m[3:6] and apply(jh,common)==m[4:7])
        rhs = m[4:7]
        rhs[-1] += 1
        need(type(t["independent_changed"]) is list and len(t["independent_changed"]) == 3)
        alt = [roles.number(x,512) for x in t["independent_changed"]]
        sep = [-x for x in common]+[0,0,1]
        need(apply(jh,alt)==rhs and alt!=common and apply(zip(*(h+jh)),sep) == [0]*3
             and dot(m[3:6]+rhs,sep)==1)
        same(dict(joint=t["joint"],changed=t["changed"],common=show(common),
                  independent_changed=show(alt),separator=show(sep)))
    elif key == "tensor":
        need(t["shape"] == [3,3,3] and type(t["inverse"]) is list and len(t["inverse"]) == 3)
        inv = [[roles.number(x,512) for x in row] for row in t["inverse"]]
        need(gram(h,inv) == [[int(i==j) for j in range(3)] for i in range(3)])
        need(all(m[i+j+k]==sum(a*x**i*x**j*x**k for a,x in zip(w,xs))
                 for i,j,k in product(range(3),repeat=3)))
        need(h == [[m[i+col//3+col%3] for col in (0,3,6)] for i in range(3)])
        same(dict(shape=[3,3,3], rank="3", axis=0, columns=[0,3,6], inverse=show(inv),
                  terms=[dict(weight=str(a), vector=show([1,x,x*x])) for a,x in zip(w,xs)]))
    else:
        need(key == "law" and c["pencil"]["counts"] == [3,0,0])
        for z in [0]+xs:
            shifted = [[b-z*a for a,b in zip(u,v)] for u,v in zip(h,jh)]
            need(det(shifted)==det(h)*prod(x-z for x in xs))
        taps = [-Q(v) for v in c["joint"]["common"]]+[Q(1)]
        need(all(sum(v*x**j for j,v in enumerate(taps))==0 for x in xs)
             and all(dot(taps,m[i-3:i+1])==0 for i in range(6,10)))
        same(dict(taps=show(taps), holdouts=[6,7,8,9], predictions=show(m[6:]), evaluations=["0"]*3,
                  all_indices=True))
