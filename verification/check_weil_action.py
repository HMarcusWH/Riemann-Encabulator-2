"""Independent finite source and action review. No Rust helper or producer imports.

Recompute every prime mode in blocked complex balls, evaluate the infinite
Archimedean sums by digamma and trigamma, and multiply integer polynomials.
"""
import argparse
import hashlib
from fractions import Fraction as fraction_of
from math import isqrt
from pathlib import Path
import sys
import time

from flint import acb, arb, ctx, fmpz_poly

sys.path.insert(0,str(Path(__file__).resolve().parent))
from weil_contract import CUTOFF_CAP, KERNEL, PAIR_CAP, UNIT, digest, fraction, raw, read, require, validate


def fields(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()),"unexpected fields: "+names)


def rational(text):
    x = fraction(text)
    return arb(x.numerator)/x.denominator


def aperture(spec):
    if "log_integer" in spec:
        y = spec["log_integer"]
        return arb(y).log(),arb(y),y
    a = rational(spec["rational"])
    ex = a.exp()
    n = ex.floor().unique_fmpz()
    require(n is not None and 0 < int(n) <= CUTOFF_CAP,"aperture cutoff unresolved")
    return a,ex,int(n)


def events(upper):
    """Factor by repeated smallest-prime division, independently of the source sieve."""
    least = list(range(upper+1))
    for p in range(2,isqrt(upper)+1):
        if least[p] == p:
            for n in range(p*p,upper+1,p):
                least[n] = min(least[n],p)
    for n in range(2,upper+1):
        p = least[n]
        r,e = n,0
        while r%p == 0:
            e += 1
            r //= p
        if r == 1:
            yield n,p,e


def ledger(source,q,cutoff):
    powers = list(events(cutoff))
    h = hashlib.sha256()
    for n,p,e in powers:
        h.update(f"{n} {p} {e}\n".encode("ascii"))
    k = q["source"]["K"]
    count = len(powers)
    expected = dict(cutoff=cutoff,events=count,primes=sum(n==p for n,p,_ in powers),
                    events_sha256=h.hexdigest(),endpoint_event=powers[-1][0]==cutoff,
                    positive_pairs=count*k,work=count*(k+1))
    require(raw(source["ledger"]) == raw(expected),"prime-power ledger")
    require(count*k <= PAIR_CAP and expected["work"] <= q["limits"]["event_work"],"event work exhausted")
    return powers


def primes(powers,a,k,logarithm,verbose):
    diag = [arb(0) for _ in range(k+1)]
    modes = [arb(0) for _ in range(k+1)]
    for index,(n,p,_) in enumerate(powers):
        if verbose and index%1000 == 0:
            print("Reviewing event",index+1,"of",len(powers),flush=True,file=sys.stderr)
        if n == logarithm:
            # sin(2*pi*j)=0 and 1-t=0 exactly. This event was included in the ledger.
            continue
        t = arb(n).log()/a
        require(0 < t < 1,"invalid aperture event")
        weight = arb(p).log()/arb(n).sqrt()
        factor = 2*(1-t)
        phase = 2*t
        s,c = phase.sin_cos_pi()
        rotor = acb(c,s)
        diag[0] += factor*weight
        for start in range(1,k+1,128):
            if start == 1:
                z = rotor*weight
            else:
                sin,cos = (start*phase).sin_cos_pi()
                z = acb(cos,sin)*weight
            for j in range(start,min(start+128,k+1)):
                diag[j] += factor*z.real
                modes[j] += z.imag
                z *= rotor
    return diag,[m/arb.pi() for m in modes]


def scalars(a,y):
    # Integrate the two geometric-series densities separately, retaining the exponential tails.
    def difference(first):
        second = first+arb(1)/2
        value = ((second/2).digamma()-(first/2).digamma())/2
        for j in range(24):
            x,u = first+2*j,second+2*j
            value -= (-a*x).exp()/x-(-a*u).exp()/u
        tail = 2*(-a*(first+48)).exp()/((first+48)*(1-(-2*a).exp()))
        return value+arb(0,tail.upper())
    derived = difference(arb(1)/2)
    printed = difference(arb(1))
    w = arb.const_euler()/2+(4*arb.pi()).log()/2-(1/y).atanh()
    return dict(derived=derived,printed=printed,w=w,scalar=2*(derived+w),conversion=2*printed)


def arch(a,k):
    pi = arb.pi()
    zero = arb(1)/4
    reference = zero.digamma()
    head = [(arb(2*j)+arb(1)/2,(-a*(arb(2*j)+arb(1)/2)).exp()) for j in range(24)]
    r0 = arb(97)/2
    tail = (-a*r0).exp()/(1-(-2*a).exp())
    e1 = arb(0,(2*tail/r0).upper())
    e2 = arb(0,(tail*(1/r0**2+a/r0)).upper())
    for i in range(k+1):
        w = 2*i*pi/a
        z = acb(zero,-w/2)
        d = (reference-z.digamma())/2
        t = z.polygamma(1)/4
        for r,exp in head:
            u = 1/acb(r,-w)
            d -= exp*(u-1/r)
            t -= exp*u*(u+a)
        yield 2*(d.real+e1-(t.real+e2)/a),(d.imag+e1)/pi


def enclose(pair, expected, width, label):
    require(type(pair) is list and len(pair) == 2, label)
    lo,hi = [fraction(x)*UNIT for x in pair]
    require(lo.denominator == hi.denominator == 1 and 0 <= hi-lo <= width,("precision",label))
    x,y = int(lo),int(hi)
    v = expected*UNIT
    require(v.is_finite() and x <= v.lower() and v.upper() <= y, ("enclosure",label))
    return (x+y)//2, y-(x+y)//2


def check_source(q,source,verbose=False):
    fields(source,"format source_sha256 ledger channels archimedean shift normalization coefficient_bits parity d psi")
    spec = q["source"]
    k = spec["K"]
    require(source["source_sha256"] == digest(spec) and source["normalization"] == spec["formula"]
            and source["shift"] == spec["shift"] and source["format"] == "encabulator/weil-source-v1"
            and source["coefficient_bits"] == 116 and source["parity"] == "even-diagonal/odd-generator",
            "source identity")
    ch = source["channels"]
    fields(ch,"primeDiagonal primeMode archDiagonal archMode poleDiagonal poleMode")
    fields(source["archimedean"], "derived printed w scalar conversion")
    require(all(type(row) is list and len(row) == k+1 for row in ch.values()), "source dimensions")
    require(all(type(source[key]) is list and len(source[key]) == 2*k+1 for key in ("d","psi")), "basis size")
    a,y,cutoff = aperture(spec["aperture"])
    powers = ledger(source,q,cutoff)
    start = time.monotonic()
    pd,pm = primes(powers,a,k,spec["aperture"].get("log_integer"),verbose)
    prime_time = time.monotonic()-start
    s = scalars(a,y)
    for key,value in s.items():
        enclose(source["archimedean"][key],value,4,key)
    shift = rational(spec["shift"])
    correction = 2*(s["derived"]+s["w"]+(s["printed"] if spec["formula"] == "printed-4.14" else 0))
    constant = 32*a*(a/4).sinh()**2
    kappa = (4*arb.pi())**2
    d,p = [None]*(2*k+1),[None]*(2*k+1)
    for j,(ad,am) in enumerate(arch(a,k)):
        pole_d = constant*(a*a-kappa*j*j)/(a*a+kappa*j*j)**2
        pole_p = constant*j/(a*a+kappa*j*j)
        radius = len(powers)*(14*j+2)
        for key,value in (("archDiagonal",ad),("archMode",am if j else arb(0)),
                          ("poleDiagonal",pole_d),("poleMode",pole_p),("primeDiagonal",pd[j]),("primeMode",pm[j])):
            width = (2*radius if key=="primeDiagonal" else radius+8 if key=="primeMode" else 4)
            enclose(ch[key][j],value,width,(key,j))
        for sign in ((1,-1) if j else (1,)):
            pos = k+sign*j
            d[pos] = enclose(source["d"][pos],pole_d-correction-ad-pd[j]+shift,2*radius+4,("d",sign*j))
            p[pos] = enclose(source["psi"][pos],sign*(pole_p+am+pm[j]) if j else arb(0),radius+14,("psi",sign*j))
        left,right = source["psi"][k-j],source["psi"][k+j]
        require(source["d"][k+j]==source["d"][k-j] and fraction(left[0]) == -fraction(right[1])
                and fraction(left[1]) == -fraction(right[0]),"parity")
    return d,p,dict(prime_seconds=prime_time,other_source_seconds=time.monotonic()-start-prime_time)


def product_rows(q,result,d,p):
    n = len(d)
    v = q["vector"]
    dc,dr = zip(*d,strict=True)
    pc,pr = zip(*p,strict=True)
    bits = max(abs(x).bit_length() for row in (dc,pc,v) for x in row)
    precision = 128+2*bits+n.bit_length()-1+6
    cost = n*(1+n.bit_length())*((precision+31)//32)*2
    require(precision <= 1024 and type(result["work"]) is int and
            cost == result["work"] <= q["limits"]["action_work"],"action work exhausted")
    # Independent FLINT polynomial products, in ascending degree order.
    h = fmpz_poly([KERNEL//i if i else 0 for i in range(1-n,n)])
    weighted = [a*b for a,b in zip(pc,v,strict=True)]
    left,right = h*fmpz_poly(v), h*fmpz_poly(weighted)
    norm = sum(map(abs,v))
    total = sum(map(abs,weighted))
    uncertain = sum(abs(x)*r for r,x in zip(pr,v,strict=True))
    def rows():
        for i,(a,b,x) in enumerate(zip(dc,pc,v,strict=True)):
            center = a*x*KERNEL+b*int(left[n-1+i])-int(right[n-1+i])
            convolution = abs(b)*norm+total
            coefficient = (dr[i]-2*pr[i])*abs(x)+pr[i]*norm+uncertain
            radius = KERNEL*coefficient+convolution
            endpoints = [str(fraction_of(t,UNIT*KERNEL)) for t in (center-radius,center+radius)]
            yield [endpoints, str(fraction_of(coefficient,UNIT)), str(fraction_of(convolution,UNIT*KERNEL))]
    return cost, rows()


def check_product(q,result,d,p):
    names = ("value","coefficient_error","kernel_error")
    require(all(type(result[name]) is list and len(result[name]) == len(d) for name in names), "action dimension")
    cost, expected = product_rows(q,result,d,p)
    for i,row in enumerate(expected):
        require([result[key][i] for key in names] == row, ("coordinate or error ledger",i))
    return cost


def check_header(q,result,blocked=False):
    validate(q)
    ctx.prec = 288
    header = ("format request_sha256 source operator_sha256 assessment positivity "
              "kernel_bits compression_error truncation_error work")
    fields(result,header if blocked else header+" value coefficient_error kernel_error")
    require(result["format"]=="encabulator/weil-action-proof-v1" and result["request_sha256"] == digest(q)
            and result["operator_sha256"] == digest(result["source"]) and result["assessment"] == "enclosed"
            and result["kernel_bits"] == 128 and result["compression_error"] == result["truncation_error"] == "0"
            and result["positivity"] == "unresolved", "unauthorized claim")


def verify(q,result,verbose=False):
    check_header(q,result)
    d,p,stats = check_source(q,result["source"],verbose)
    start = time.monotonic()
    cost = check_product(q,result,d,p)
    return dict(stats,action_seconds=time.monotonic()-start,coordinates=len(d),checked_parameters=2*len(d),
                action_work=cost,verified=True,positivity="unresolved",request_sha256=digest(q),proof_sha256=digest(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question",type=Path)
    parser.add_argument("proof",type=Path)
    args = parser.parse_args()
    print(raw(verify(read(args.question),read(args.proof,80_000_000),True)).decode(),end="")


if __name__ == "__main__":
    main()
