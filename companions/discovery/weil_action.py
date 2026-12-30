"""Produce a bounded, structured finite action for the direct or historical printed Weil source.

The Rust helper accepts bounded integers on stdin. The witness contains no program paths.
Run verification/check_weil_action.py separately against the independently retained request.
"""
import argparse
from fractions import Fraction as Q
import hashlib
from math import factorial
from pathlib import Path
import subprocess
import sys
import time

from flint import acb, arb, ctx, fmpq
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"verification"), str(ROOT/"companions/discovery/analysis")]
import weil_source as base
from weil_contract import CUTOFF_CAP, KERNEL, PAIR_CAP, UNIT, digest, fraction, raw, read, require, validate


def grid(x):
    """Round a 180-bit interval to a 116-bit center and prove the one-unit premise."""
    z = ((x.lo+x.hi)*UNIT+base.SCALE)//(2*base.SCALE)
    require((z-1)*base.SCALE <= x.lo*UNIT <= x.hi*UNIT <= (z+1)*base.SCALE,"rotor precision")
    return z


def ball(x):
    return arb(x.numerator)/x.denominator


def extent(x):
    """Integer enclosure on the common grid, with an extra unit at each end for independent replay."""
    return (int((x*UNIT).lower().floor().unique_fmpz())-1, int((x*UNIT).upper().ceil().unique_fmpz())+1)


def wire(bounds):
    return [str(Q(v,UNIT)) for v in bounds]


def opening(aperture):
    if "log_integer" in aperture:
        y = aperture["log_integer"]
        # The defining inverse law fixes the event cutoff before approximating log(Y).
        return base._log_q(y), y, arb(y).log(), arb(y)
    value = fraction(aperture["rational"])
    count = 132
    t = value/2
    tail = t**count / factorial(count) / (1 - t/(count+1))
    half = base._interval(sum(t**j / factorial(j) for j in range(count))).expand(tail)
    e = half*half
    hi,lo = e.hi//base.SCALE,e.lo//base.SCALE
    require(hi == lo, "refine aperture before choosing a cutoff")
    require(hi <= CUTOFF_CAP, "event cutoff")
    return base._interval(value),lo,ball(value),ball(value).exp()


def kernel(executable, header, rows):
    data = ("\n".join([header,*(" ".join(map(str,row)) for row in rows)])+"\n").encode("ascii")
    output = subprocess.run([executable],input=data,capture_output=True,check=True,timeout=600)
    return [tuple(map(int,line.split())) for line in output.stdout.splitlines()]


def event_table(aperture, cutoff, is_log, events):
    exact = base.SCALE
    half_pi = base.PI/2
    for value, prime, exponent in events:
        logp = base._log_q(prime)
        weight = logp / base._sqrt(value)
        if is_log and value == cutoff:
            yield UNIT,0,0,grid(weight)
            continue
        position = (logp*exponent)/aperture
        require(0 < position.lo <= position.hi < exact, "refine interior event")
        low,high = 4*position.lo//exact,4*position.hi//exact
        if low != high:
            # At exact quadrant boundaries the unreduced angle is also in the proved Taylor domain.
            c,s = base._trig(2*base.PI*position)
        else:
            local = (4*position-low)*half_pi
            c,s = base._trig(local)
            c,s = ((c,s),(-s,c),(-c,-s),(s,-c))[low]
        yield grid(c),grid(s),grid(2*(1-position)*weight),grid(weight)


def prime(k, opening_info, is_log, limit, executable):
    aperture, cutoff, _, _ = opening_info
    events = base._prime_events(cutoff)
    n = len(events)
    cost = n*(k+1)
    require(cost <= limit and n*k <= PAIR_CAP, "mode/event pair budget")
    ledger = hashlib.sha256()
    for value,p,e in events:
        ledger.update(f"{value} {p} {e}\n".encode("ascii"))
    header = f"events {k} {n} {limit}"
    data = kernel(executable,header,event_table(aperture,cutoff,is_log,events))
    require(len(data) == k+1, "frequency count")
    diagonal,mode = [],[]
    pi = arb.pi()
    for j,(d,s,radius) in enumerate(data):
        require(radius == n*(14*j+2), "phase allowance")
        diagonal.append((d-radius,d+radius))
        mode.append(extent(arb(s,radius)/UNIT/pi) if j else (0,0))
    return diagonal,mode,dict(cutoff=cutoff,events=n,primes=sum(e==1 for _,_,e in events),
                              events_sha256=ledger.hexdigest(),endpoint_event=events[-1][0]==cutoff,
                              positive_pairs=n*k,work=cost)


def arch_scalars(a,y):
    # A substitution u=exp(-x/2) reduces both correction integrals to elementary functions.
    pi = arb.pi()
    u = (-a/2).exp()
    g = base._gamma()
    gamma = arb(g.lo,g.hi-g.lo)/base.SCALE
    derived = arb(2).log()/2+pi/4-(1+u).log()+(1+u*u).log()/2-u.atan()
    printed = pi/4-arb(2).log()/2+(1+u).log()-(1+u*u).log()/2-u.atan()
    w = (gamma+(4*pi).log()-((y+1)/(y-1)).log())/2
    return dict(derived=derived,printed=printed,w=w,scalar=2*(derived+w),conversion=2*printed)


def arch_channels(a, k):
    """Sum a finite exponential head and use Euler--Maclaurin on the residual half-line.

    With r = 1/2+2j and w = 2*pi*n/a, integrate exp(-(r-iw)x) on [0,a].
    A regularized transform subtracts its zero-frequency real part.
    The second transform integrates x times that exponential.
    """
    head, order = 64,18
    pi = arb.pi()
    boundary = arb(2*head)+arb(1)/2
    coefficients = [arb(fmpq.bernoulli(2*j)) * 2**(2*j-1) for j in range(1,order+1)]
    b = abs(coefficients[-1])
    # Each periodic Bernoulli function is bounded by the even Bernoulli number at zero.
    first_error = 2*b/(2*order*boundary**(2*order))
    second_error = b/boundary**(2*order+1)
    omitted = (-a*boundary).exp()/(1-(-2*a).exp())
    first_error += 2*omitted/boundary
    second_error += omitted*(1/boundary**2+a/boundary)
    e1,e2 = arb(0,first_error.upper()),arb(0,second_error.upper())
    terms = []
    for j in range(head):
        r = arb(2*j)+arb(1)/2
        e = (-a*r).exp()
        terms.append((r,1-e,e*a,1/r))
    for n in range(k+1):
        w = 2*pi*n/a
        z = acb(boundary,-w)
        inv = 1/z
        inv0 = 1/boundary
        first = (boundary/z).log()/2+(inv-inv0)/2
        second = (inv+inv**2)/2
        square = inv*inv
        square0 = inv0*inv0
        power,power0 = square,square0
        for j,c in enumerate(coefficients,1):
            first += (power-power0)*(c/(2*j))
            second += power*inv*c
            power *= square
            power0 *= square0
        for r,keep,ae,ri in terms:
            value = 1/acb(r,-w)
            first += (value-ri)*keep
            second += value*(value*keep-ae)
        yield 2*(first.real+e1-(second.real+e2)/a), (first.imag+e1)/pi


def source(q,executable):
    spec = q["source"]
    k = spec["K"]
    start = time.monotonic()
    info = opening(spec["aperture"])
    _, _, a,y = info
    pd,pm,ledger = prime(k,info,"log_integer" in spec["aperture"],q["limits"]["event_work"],executable)
    prime_s = time.monotonic()-start
    scalars = arch_scalars(a,y)
    shift = ball(fraction(spec["shift"]))
    subtraction = scalars["scalar"]
    if spec["formula"] == "printed-4.14":
        subtraction += scalars["conversion"]
    kappa = 16*arb.pi()**2
    constant = 8*a*(y.sqrt()+1/y.sqrt()-2)
    channels = {key:[] for key in ("primeDiagonal","primeMode","archDiagonal","archMode","poleDiagonal","poleMode")}
    d,psi = [],[]
    for n,(arch_d,arch_s) in enumerate(arch_channels(a,k)):
        den = a*a+kappa*n*n
        pole_d = constant*(a*a-kappa*n*n)/(den**2)
        pole_p = constant*n/den
        values = [pd[n],pm[n],extent(arch_d),extent(arch_s) if n else (0,0),extent(pole_d),
                  extent(pole_p) if n else (0,0)]
        for row,pair in zip(channels.values(),values,strict=True):
            row.append(wire(pair))
        lo,hi = extent(pole_d-subtraction-arch_d+shift)
        d.append((lo-pd[n][1],hi-pd[n][0]))
        lo,hi = extent(pole_p+arch_s)
        psi.append((lo+pm[n][0],hi+pm[n][1]) if n else (0,0))
    d = d[:0:-1]+d
    psi = [(-hi,-lo) for lo,hi in psi[:0:-1]]+psi
    s = dict(format="encabulator/weil-source-v1", source_sha256=digest(spec), ledger=ledger, channels=channels,
             archimedean={key:wire(extent(x)) for key,x in scalars.items()}, shift=spec["shift"],
             normalization=spec["formula"], coefficient_bits=116, parity="even-diagonal/odd-generator",
             d=list(map(wire,d)), psi=list(map(wire,psi)))
    return s,d,psi,dict(event_seconds=prime_s,arch_and_assembly_seconds=time.monotonic()-start-prime_s)


def split(values):
    centers = [(lo+hi)//2 for lo,hi in values]
    return centers,[hi-c for c,(_,hi) in zip(centers,values,strict=True)]


def produce(q,executable):
    validate(q)
    ctx.prec = 256
    result,d,psi,stats = source(q,executable)
    start = time.monotonic()
    dc,dr = split(d)
    pc,pr = split(psi)
    v = q["vector"]
    n = len(v)
    work = q["limits"]["action_work"]
    cost, *rows = kernel(executable, f"action {n} {work}", zip(dc,pc,v,strict=True))
    require(len(rows) == n and len(cost) == 1 and cost[0] <= work, "action size")
    norm = sum(map(abs,v))
    mixed = sum(abs(x)*r for x,r in zip(v,pr,strict=True))
    values, rounding, coefficients = [],[],[]
    for i,(center,kernel_error) in enumerate(rows):
        radial = dr[i]*abs(v[i]) + pr[i]*(norm-abs(v[i])) + mixed-pr[i]*abs(v[i])
        width = radial*KERNEL + kernel_error
        coefficients.append(str(Q(radial,UNIT)))
        rounding.append(str(Q(kernel_error,KERNEL*UNIT)))
        values.append([str(Q(center-sign*width,KERNEL*UNIT)) for sign in (1,-1)])
    answer = dict(format="encabulator/weil-action-proof-v1",request_sha256=digest(q),source=result,
                  operator_sha256=digest(result),assessment="enclosed",positivity="unresolved",
                  value=values,coefficient_error=coefficients,kernel_error=rounding,kernel_bits=128,
                  compression_error="0",truncation_error="0",work=cost[0])
    stats.update(action_seconds=time.monotonic()-start,source_bytes=len(raw(result)),coordinates=n,
                 max_coefficient_bits=max(abs(x).bit_length() for x in dc+pc),
                 max_numerator_bits=max(abs(x).bit_length() for x,_ in rows),
                 kernel_length=2*n-1,product_length=3*n-2,slice_start=n-1)
    return answer,stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question",type=Path)
    parser.add_argument("--kernel",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    opts = parser.parse_args()
    q = read(opts.question)
    result,stats = produce(q,opts.kernel.resolve(strict=True))
    data = raw(result)
    with opts.out.open("xb") as file:
        file.write(data)
    print(raw(dict(stats,question_bytes=len(raw(q)),proof_bytes=len(data),ledger=result["source"]["ledger"],
                   sha256=hashlib.sha256(data).hexdigest())).decode(),end="")


if __name__ == "__main__":
    main()
