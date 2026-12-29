"""Finite two-variable tests of DivisionRules S1-S3 in Q[x,y], strict total degree < s."""
from fractions import Fraction as Q
import json


def need(ok):
    if not ok:
        raise ValueError("division regression failed")


def add(p, q, scale=1):
    out = p.copy()
    for i, v in q.items():
        out[i] = out.get(i, 0) + scale*v
    return {i:v for i,v in out.items() if v}


def mul(p, q):
    out = {}
    for (i,j), v in p.items():
        out = add(out, {(i+a,j+b):v*w for (a,b), w in q.items()})
    return out


def omega(dx, dy, profile):
    out = {(0,0):Q(1)}
    for t, n in profile.items():
        for _ in range(n):
            out = mul(out, {(1,0):Q(dx), (0,1):Q(dy), (0,0):-Q(t)})
    return out


def deg(p):
    return max((i+j for i,j in p), default=-1)


def divide(p, h, axis=0):
    """Lexicographic division by a polynomial monic in x or y."""
    d = deg(h)
    lead = (d,0) if axis == 0 else (0,d)
    need(h[lead] == 1)
    q, r = {}, p.copy()
    while r and max(i[axis] for i in r) >= d:
        i = max(r, key=lambda a: (a[axis], a[1-axis]))
        term = {(i[0]-lead[0], i[1]-lead[1]):r[i]}
        q, r = add(q, term), add(r, mul(term, h), -1)
    need(add(mul(q,h),r) == p and deg(r) <= deg(p) and deg(mul(q,h)) <= deg(p))
    return q, r


def s3(a,b,c,psi,cap):
    A, B, C = omega(1,0,a), omega(0,1,b), omega(0,1,c)
    D = omega(1,1,psi)
    lhs = mul(D,C)
    if deg(lhs) >= cap:
        return "vacuous"
    q,r = divide(lhs,A)
    z,rem = divide(r,mul(B,C),1)
    need(deg(add(mul(q,A),mul(z,mul(B,C)))) < cap)
    if rem:
        need(all(i < deg(A) and j < deg(B)+deg(C) for i,j in rem))
        return "obstructed"
    return "included"


def main():
    # S1. Divide the full monomial basis and multiples of C, preserving the y constraint.
    P = {0:2, Q(1,2):1}
    A, C = omega(1,1,P), omega(0,1,{1:2})
    splits = 0
    for g in ({(0,0):Q(1)},C):
        for i in range(8-deg(g)):
            for j in range(8-deg(g)-i):
                f = mul(g,{(i,j):Q(1)})
                q,r = divide(f,A)
                need(all(k < deg(A) for k,_ in r))
                need(not divide(q,g,1)[1] and not divide(r,g,1)[1])
                splits += 1
    # S2. Common factors are charged by maximum multiplicity, including overlaps.
    profiles = [{0:i, Q(1,2):j} for i in range(3) for j in range(3)]
    def divides(a,b):
        return not divide(omega(1,1,b),omega(1,1,a))[1]
    for a in profiles:
        for b in profiles:
            sup = {t:max(a[t],b[t]) for t in a}
            for h in profiles:
                need(divides(sup,h) == (divides(a,h) and divides(b,h)))
    # S3. Compare exact remainders with an independent nilpotence prediction.
    counts = dict(included=0, obstructed=0)
    for a in range(1,5):
        for b in range(1,5):
            for c in range(3):
                for p in range(a+b+1):
                    verdict = s3({0:a},{0:b},{0:c},{0:p},p+c+1)
                    need(verdict == ("included" if p >= a+b-1 else "obstructed"))
                    counts[verdict] += 1
    # Two distinct pairs collide at 1. The larger local order wins.
    a,b,c = {0:2,1:1},{0:1,1:2},{Q(1,2):2}
    sharp = {0:2,1:3,2:2}
    weak = dict(sharp)
    weak[1] -= 1
    collision = [s3(a,b,c,sharp,10), s3(a,b,c,weak,9), s3(a,b,c,weak,8)]
    need(collision == ["included","obstructed","vacuous"])
    print(json.dumps(dict(s1_basis_tests=splits, s2_profile_triples=len(profiles)**3,
                          s3_single_site=counts, s3_collision=collision), indent=2))


if __name__ == "__main__":
    main()
