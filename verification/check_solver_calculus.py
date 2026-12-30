"""Independent exact replay for the calculus family. No producer or subprocess.

The original input supplies each mathematical object. Every receipt is reconstructed,
including the outward endpoints and the cost of the proof on the wire.
"""
from functools import lru_cache
import importlib.util
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from hashlib import sha256
from math import ceil, floor
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "companions/solver/data"
CONTRACTS = json.loads((DATA / "calculus.json").read_bytes())
KINDS = CONTRACTS["operations"]


def require(ok, message="invalid calculus certificate"):
    if not ok:
        raise ValueError(message)


def raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(obj):
    return sha256(raw(obj) + b"\n").hexdigest()


def natural(n, lo, hi):
    require(type(n) is int and lo <= n <= hi, f"integer outside {lo}..{hi}")
    return n


def q(s):
    require(type(s) is str and 0 < len(s) <= 2050 and all(c in "-/0123456789" for c in s),
            "bounded rational required")
    x = Q(s)
    require(str(x) == s, "coefficient is not reduced")
    return x


def pair(v):
    require(type(v) is list and len(v) == 2, "expected two endpoints")
    a, b = map(q, v)
    require(a <= b, "reversed endpoints")
    return a, b


def dyadic(a, b, p):
    t = 1 << p
    return [str(Q(floor(a*t), t)), str(Q(ceil(b*t), t))]


def width(x, bits):
    if type(x) in (dict, list):
        for v in x.values() if type(x) is dict else x:
            width(v, bits)
    elif type(x) is int:
        require(-2**63 <= x < 2**128 and x.bit_length() <= bits, "integer exceeds bit budget")
    elif type(x) is str:
        require(len(x.encode("utf-8")) <= 2050, "token too long")
        if x and all(c in "-/0123456789" for c in x):
            z = q(x)
            require(max(z.numerator.bit_length(), z.denominator.bit_length()) <= bits, "rational exceeds bit budget")
    else:
        require(x is None or type(x) is bool, "unsupported numeric token")


class Ledger:
    def __init__(self, budget, bits, error):
        self.budget = budget
        self.bits = bits
        self.error = error
        self.used = 0

    def charge(self, n):
        if self.used + n > self.budget:
            raise self.error("calculus work limit")
        self.used += n


def header(g):
    require(g["format"] == "encabulator/solver-goal-v1")
    route = KINDS[g["kind"]]
    variant = route["variants"][g["op"]]
    require(set(g) == {"kind", "format", "op", *variant["inputs"]}, "wrong calculus input fields")
    if "precision_bits" in g:
        natural(g["precision_bits"], 1, 65536)
    return route


def log_interval(x, p):
    """Check the directed fixed-point sum against a separate enclosure.

    Very near one, integral bounds on 1/t avoid cancellation entirely.
    Elsewhere subtract correctly rounded integer logarithms with outward
    neighbors. The absolute guard covers the largest admitted token.
    """
    require(x > 0, "positive argument required")
    if x == 1:
        return Q(0), Q(0)
    n = p + 48
    t = 2 ** n
    terms = n // 3 + 2
    z = x if x > 1 else 1/x
    k = max(0, z.numerator.bit_length() - z.denominator.bit_length())
    if z < 2**k:
        k -= 1

    def partial(r):
        u = floor(t*(r-1)/(r+1))
        step = u**2 // t
        s = 0
        for j in range(terms):
            s += u // (2*j+1)
            u = (u*step) // t
        return s*2

    value = partial(z / (2**k)) + k * partial(Q(2))
    margin = 16 * (terms+1) * (k+1)
    lo, hi = Q(value, t), Q(value+margin, t)
    if x < 1:
        lo, hi = -hi, -lo
    # For x above or below one, (x-1)/x <= ln(x) <= x-1. Retain the
    # sign even if Decimal cannot distinguish the two integer logarithms.
    delta = x-1
    if lo <= delta/x <= delta <= hi:
        return lo,hi
    with localcontext() as ctx:
        ctx.prec = n//3 + 25
        a, b = Decimal(x.numerator).ln(), Decimal(x.denominator).ln()
        # The logarithm of one is exact. Decimal's neighbor of zero
        # would create a spurious million-digit denominator.
        def bracket(y):
            return (Q(0), Q(0)) if y.is_zero() else (Q(y.next_minus()), Q(y.next_plus()))
        al, ah = bracket(a)
        bl, bh = bracket(b)
        low, high = al - bh, ah - bl
        require(lo <= low <= high <= hi, "failed independent logarithm enclosure")
    return lo, hi


def scale(g, ledger):
    op, p = g["op"], g["precision_bits"]
    if op in ("floor", "ceil"):
        value = g["expression"]
        lo, hi = pair(value) if type(value) is list else (q(value), q(value))
        rounded = floor if op == "floor" else ceil
        i = rounded(lo)
        j = rounded(hi)
        require(-2**63 <= i <= j < 2**63, "integer out of range")
        if i != j:
            return dict(integer=None,reason="different_endpoint_integers"), dict(endpoints=[i,j]), "unresolved"
        return dict(integer=i), dict(tie=lo == hi == i), "exact"
    if op == "power":
        x, e = q(g["base"]), q(g["exponent"])
        d, j = e.denominator, e.numerator
        require(d <= 128 and abs(j) <= 1024 and (x or j > 0) and (x >= 0 or d % 2))
        size = max(x.numerator.bit_length(), x.denominator.bit_length())*abs(j) + p*d
        require(size <= ledger.bits, "power exceeds bit budget")
        ledger.charge((size+7)//8)
        z = x**j
        t = 2**p
        scaled = abs(z) * t**d
        # The supplied integer must be the unique adjacent-power bracket.
        r = ledger.witness["root"]
        require(type(r) is str and 1 <= len(r) <= 2050 and r.isascii() and r.isdecimal())
        a = int(r)
        require(str(a) == r and a.bit_length()*d <= size+d and a**d <= scaled < (a+1)**d)
        tie = a**d == scaled
        lo, hi = Q(a, t), Q(a + int(not tie), t)
        if z < 0:
            lo, hi = -hi, -lo
        return dict(enclosure=[str(lo), str(hi)]), dict(root=r, degree=d, tie=tie), "exact" if tie else "enclosed"
    w = dict(terms=(p+48)//3+2, guard=48)
    if op == "log":
        lo, hi = log_interval(q(g["argument"]), p)
        w["remainder"] = str(hi-lo)
        return dict(enclosure=dyadic(lo, hi, p)), w, "exact" if lo == hi else "enclosed"
    require(op == "window")
    r, n = natural(g["level"], 2, 2_000_000), natural(g["n"], 1, 1_000_000)
    lo, hi = log_interval(Q(r), p)
    w["log_level"] = [str(lo), str(hi)]
    x, y = r**3, r**2
    k = ceil(16*lo**4)
    require(k == ceil(16*hi**4))
    a, b = x/(9*hi**2), x/(9*lo**2)
    require((a >= y) == (b >= y) and (lo >= 1) == (hi >= 1) and
            (2*lo >= n+2) == (2*hi >= n+2) and (3*lo >= 4 and a >= 2) == (3*hi >= 4 and b >= 2))
    c = dict(Y=y, X=x, A=dyadic(a, b, p), aperture=dyadic(2*lo, 2*hi, p),
             cutoff=k, dimension=2*k+1, raw_cutoff=k-4 if lo >= 1 else None,
             contained=a >= y, aperture_ok=2*lo >= n+2, green_ok=3*lo >= 4 and a >= 2)
    return c, w, "enclosed"


PROVIDERS = {"scale.certify": scale}
MODULES = {"witness.synchronize": "witness",
           "green.quotient": "green",
           "contour.perron": "contour",
           "arithmetic.weighted_transfer": "arithmetic",
           "analytic.obstruction": "obstruction",
           "series.euler_maclaurin": "series", "tail.bound": "series",
           "transform.apply": "transform", "analytic.poles": "transform",
           "structured.operator": "operator",
           "spectral.flow": "operator", "spectral.pair": "operator",
           "energy.moment": "moment", "growth.bound": "moment",
           "energy.literal_window": "energy"}


@lru_cache(maxsize=16)
def helper(suffix):
    name = "check_solver_calculus_" + suffix
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name+".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod



def _reconstruct(g, result, bits, *, max_work, limit_error):
    """Derive the expected receipt separately from comparing the supplied wire."""
    row = header(g)
    ledger = Ledger(max_work, bits, limit_error)
    p = g.get("precision_bits", 0)
    require(p <= min(512, bits), "precision exceeds capacity")
    ledger.charge(16 + (len(raw(g))+63)//64 + p*4*((p+63)//64))
    width(g, bits)
    ledger.witness = result["proof"]["witness"]
    ledger.claim, ledger.digest = result["conclusion"], digest
    ledger.q, ledger.pair, ledger.log, ledger.dyadic, ledger.helper = q, pair, log_interval, dyadic, helper
    provider = PROVIDERS.get(g["kind"]) or helper(MODULES[g["kind"]]).evaluate
    conclusion, witness, assessment = provider(g, ledger)
    conclusion.update(type=g["kind"], op=g["op"], assessment=assessment)
    object_data = {k:v for k,v in g.items() if k != "precision_bits"}
    proof = dict(algorithm="encabulator/calculus-v1", input_sha256=digest(g),
                 object_sha256=digest(object_data), work=ledger.used,
                 rounding="outward-rational", witness=witness)
    expected = dict(route=row["route"], scope=row["scope"], proof=proof, conclusion=conclusion)
    width(expected,bits)
    ledger.charge((len(raw(expected))+63)//64)
    return expected, ledger.used


def check(g, result, bits, *, max_work, limit_error):
    # Bound supplied terms before any conversion to unbounded integers.
    width(result,bits)
    expected, used = _reconstruct(g, result, bits, max_work=max_work, limit_error=limit_error)
    require(raw(expected) == raw(result), "calculus result differs from independent replay")
    return used
