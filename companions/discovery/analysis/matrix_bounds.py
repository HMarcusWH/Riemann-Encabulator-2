"""Exact spectral witnesses for a symmetric, whole-matrix interval enclosure."""
from fractions import Fraction as Q
from math import isqrt
import re


RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?")


class _ZeroPivotError(ValueError):
    """Unpivoted LDL could not finish."""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value):
    require(type(value) is str and len(value) <= 3500 and RATIONAL.fullmatch(value),
            "expected bounded rational coefficient")
    result = Q(value)
    require(str(result) == value, "expected reduced rational")
    return result


def vector(raw, n):
    require(type(raw) is list and len(raw) == n, "wrong witness size")
    return list(map(number, raw))


def check_box(raw):
    require(type(raw) is list and 1 <= len(raw) <= 9, "matrix enclosure dimension")
    n = len(raw)
    require(all(type(row) is list and len(row) == n for row in raw), "non-square matrix enclosure")
    pairs = [[vector(entry, 2) for entry in row] for row in raw]
    require(all(lo <= hi for row in pairs for lo, hi in row), "reversed interval")
    require(all(pairs[i][j] == pairs[j][i] for i in range(n) for j in range(i)),
            "matrix enclosure must be symmetric")
    M = [[(lo+hi)/2 for lo, hi in row] for row in pairs]
    radius = max(sum((hi-lo)/2 for lo, hi in row) for row in pairs)
    return pairs, M, radius


def factor(matrix, shift):
    """Propose an LDL factorization with signed pivots."""
    n = len(matrix)
    L = [[Q(i == j) for j in range(n)] for i in range(n)]
    D = []
    for j in range(n):
        diag = matrix[j][j]-shift-sum(L[j][k]**2*D[k] for k in range(j))
        if diag == 0:
            raise _ZeroPivotError("zero pivot in candidate factorization")
        D.append(diag)
        for i in range(j+1, n):
            L[i][j] = (matrix[i][j]-sum(L[i][k]*L[j][k]*D[k] for k in range(j)))/diag
    return L, D


def _pivoted_negative_direction(matrix, shift):
    """Find a negative direction by exact congruence, including singular forms."""
    n = len(matrix)
    remaining = [[value - (shift if i == j else 0) for j, value in enumerate(row)]
                 for i, row in enumerate(matrix)]
    basis = [[Q(i == j) for j in range(n)] for i in range(n)]
    while basis:
        # remaining[i][j] is the shifted form evaluated on basis[i], basis[j].
        diagonal = [row[i] for i, row in enumerate(remaining)]
        for i, value in enumerate(diagonal):
            if value < 0:
                return basis[i]
        pivot = next((i for i, value in enumerate(diagonal) if value > 0), None)
        if pivot is None:
            # A zero diagonal with a nonzero coupling gives an indefinite 2x2 form.
            for i, row in enumerate(remaining):
                for j, entry in enumerate(row[:i]):
                    if entry:
                        sign = 1 if entry > 0 else -1
                        return [x - sign*y for x, y in zip(basis[i], basis[j], strict=True)]
            return None

        # Orthogonalize the remaining vectors to the positive pivot in the form.
        indices = [i for i in range(len(basis)) if i != pivot]
        scales = [remaining[i][pivot] / diagonal[pivot] for i in indices]
        basis = [[x - scale*y for x, y in zip(basis[i], basis[pivot], strict=True)]
                 for i, scale in zip(indices, scales, strict=True)]
        remaining = [[remaining[i][j] - scale*remaining[pivot][j] for j in indices]
                     for i, scale in zip(indices, scales, strict=True)]
    return None


def _negative_direction(matrix, shift):
    try:
        upper_l, upper_d = factor(matrix, shift)
    except _ZeroPivotError:
        return _pivoted_negative_direction(matrix, shift)
    direction = next((i for i, d in enumerate(upper_d) if d < 0), None)
    if direction is None:
        return None
    n = len(matrix)
    v = [Q(0)]*n
    for i in range(n-1,-1,-1):
        v[i] = Q(i==direction)-sum(upper_l[j][i]*v[j] for j in range(i+1,n))
    return v


def _upper_witness(pairs, matrix, radius, upper):
    # The conservative shift preserves the established construction. The bare
    # midpoint can yield a useful direction when uncertain entries lie elsewhere.
    for shift in ((upper-radius, upper) if radius else (upper,)):
        direction = _negative_direction(matrix, shift)
        if direction is not None and _rayleigh(pairs, direction) < upper:
            return direction
    raise ValueError("candidate upper enclosure is inconclusive")


def prepare(enclosure, lower, upper):
    pairs, M, radius = check_box(enclosure)
    lo, hi = number(lower), number(upper)
    require(lo < hi, "eigenvalue bracket is reversed")
    L, D = factor(M, lo+radius)
    require(min(D)>0, "candidate lower bound is inconclusive")
    v = _upper_witness(pairs, M, radius, hi)
    for scale in (10**24,10**48,10**96):
        rounded = [Q(round(x*scale),scale) for x in v]
        if any(rounded) and _rayleigh(pairs,rounded)<hi:
            v=rounded
            break
    return {"L":[list(map(str,row)) for row in L], "D":list(map(str,D)), "vector":list(map(str,v))}


def refine(enclosure, lower, upper, *, steps=64, digits=16):
    """Propose tighter endpoints at fixed source precision and replay them."""
    require(type(steps) is int and 1 <= steps <= 128, "invalid refinement step cap")
    require(type(digits) is int and 1 <= digits <= 24, "invalid refinement digit cap")
    original_lo, original_hi = number(lower), number(upper)
    _, midpoint, _ = check_box(enclosure)
    certificate = prepare(enclosure, lower, upper)
    verify(enclosure, lower, upper, certificate)
    lo, hi = original_lo, original_hi
    for _ in range(steps):
        mid = (lo + hi) / 2
        try:
            positive = min(factor(midpoint, mid)[1]) > 0
        except _ZeroPivotError:
            positive = False
        if positive:
            lo = mid
        else:
            hi = mid
    width = original_hi - original_lo
    center = (lo + hi) / 2
    best = (lower, upper)
    for k in range(1, digits + 1):
        unit = width / 10**k
        rounded = round(center / unit) * unit
        a, b = max(original_lo, rounded - unit), min(original_hi, rounded + unit)
        if b <= a:
            continue
        proposal = str(a), str(b)
        try:
            witness = prepare(enclosure, *proposal)
            verify(enclosure, *proposal, witness)
        except (ValueError, ArithmeticError):
            continue
        best = proposal
    return best


def _rayleigh(pairs, v):
    norm = sum(x*x for x in v)
    require(norm > 0, "upper witness is zero")
    upper_form = Q(0)
    for i,row in enumerate(pairs):
        for j,(a,b) in enumerate(row):
            product = v[i]*v[j]
            upper_form += product*(b if product>=0 else a)
    return upper_form/norm


def verify(enclosure, lower, upper, certificate):
    pairs, M, radius = check_box(enclosure)
    n = len(M)
    lo, hi = number(lower), number(upper)
    require(lo < hi, "eigenvalue bracket is reversed")
    require(type(certificate) is dict and set(certificate) == {"L", "D", "vector"},
            "unexpected matrix proof fields")
    raw = certificate["L"]
    require(type(raw) is list and len(raw) == n, "wrong factor dimension")
    L = [vector(row,n) for row in raw]
    D = vector(certificate["D"],n)
    v = vector(certificate["vector"],n)
    require(min(D)>0 and all(L[i][i]==1 and not any(L[i][i+1:]) for i in range(n)),
            "lower witness requires unit triangular factor and positive pivots")
    for i in range(n):
        for j in range(i+1):
            required = M[i][j] - (lo+radius if i==j else 0)
            require(sum(L[i][k]*D[k]*L[j][k] for k in range(j+1))==required,
                    "lower witness does not reconstruct the shifted midpoint")
    upper_form = _rayleigh(pairs,v)
    require(upper_form<hi,"upper witness does not establish a strict bound")
    return {"lower_exclusive":lower, "upper_exclusive":upper,
            "midpoint_error_row_sum":str(radius), "rayleigh_upper":str(upper_form),
            "dimension":n, "metric":"euclidean"}


def portable_lower(enclosure, lower, slack):
    """Propose a stock proof-v1 artifact for the rational subclaim."""
    _, M, radius = check_box(enclosure)
    lo, tau = number(lower), number(slack)
    require(tau > 0, "portable factor needs positive slack")
    shift = lo+radius
    subject = {"type":"positiveDefinite",
               "matrix":[[str(x-(shift if i==j else 0)) for j,x in enumerate(row)]
                         for i,row in enumerate(M)]}
    L,D = factor(M,shift+tau)
    require(min(D) > 0, "portable slack overwhelms the lower bound")
    scale = 1<<160
    rooted = [Q(isqrt(int(d*scale**2)),scale) for d in D]
    B = [[Q(round(x*root*scale),scale) for x,root in zip(row,rooted,strict=True)]
         for row in L]
    proof = {"format":"riemann-encabulator/proof-v1","statement":subject,
             "conclusion":"pd","steps":[
                 {"id":"T","premises":[],"rule":"rationalSymmetricMatrix","witness":subject["matrix"]},
                 {"id":"pd","premises":["T"],"rule":"positiveByShiftedFactor",
                  "witness":{"factor":[list(map(str,row)) for row in B],"shift":str(tau)}}]}
    return subject,proof
