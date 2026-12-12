"""Exact spectral witnesses for a symmetric, whole-matrix interval enclosure."""
from fractions import Fraction as Q
from math import isqrt
import re


RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?")
REVERSAL_FACTORS = "reversal-ldl/1"
ROW_DIAGONAL = "row-diagonal/1"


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
    pairs = tuple(tuple(tuple(vector(entry, 2)) for entry in row) for row in raw)
    require(all(lo <= hi for row in pairs for lo, hi in row), "reversed interval")
    require(all(pairs[i][j] == pairs[j][i] for i in range(n) for j in range(i)),
            "matrix enclosure must be symmetric")
    M = tuple(tuple((lo+hi)/2 for lo, hi in row) for row in pairs)
    radii = tuple(sum((hi-lo)/2 for lo, hi in row) for row in pairs)
    return pairs, M, radii


def _shifted(matrix, shifts):
    return [[x - (shifts[i] if i == j else 0) for j, x in enumerate(row)]
            for i, row in enumerate(matrix)]


def _lower_matrix(matrix, radii, lower, uncertainty):
    require(uncertainty in (None, ROW_DIAGONAL), "unsupported uncertainty transport")
    radii = radii if uncertainty == ROW_DIAGONAL else [max(radii)] * len(matrix)
    return _shifted(matrix, [lower + radius for radius in radii])


def _reversal_blocks(matrix):
    n = len(matrix)
    end = n - 1
    half = n // 2
    if any(x != matrix[end-i][end-j] for i, row in enumerate(matrix) for j, x in enumerate(row)):
        return None
    # Pair e_i+e_{n-1-i} and e_i-e_{n-1-i}, and retain the middle vector
    # in the even space. Reflection invariance forces all mixed entries to
    # vanish. The basis is invertible: each pair has determinant -2.
    even = [[2 * (matrix[i][j] + matrix[i][end-j]) for j in range(half)] for i in range(half)]
    odd = [[2 * (matrix[i][j] - matrix[i][end-j]) for j in range(half)] for i in range(half)]
    if n % 2:
        column = [2 * matrix[i][half] for i in range(half)]
        for row, value in zip(even, column, strict=True):
            row.append(value)
        even.append([*column, matrix[half][half]])
    return even, odd


def _factor_parts(matrix, factorization):
    require(factorization in (None, REVERSAL_FACTORS), "unsupported midpoint factorization")
    if factorization is None:
        return (matrix,)
    blocks = _reversal_blocks(matrix)
    require(blocks is not None, "shifted midpoint lacks reversal symmetry")
    return blocks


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


def _prepare_lower(matrix, radii, lower, factorization, uncertainty):
    shifted = _lower_matrix(matrix, radii, lower, uncertainty)
    factors = []
    for block in _factor_parts(shifted, factorization):
        L, D = factor(block, 0)
        require(all(pivot > 0 for pivot in D), "candidate lower bound is inconclusive")
        factors.append({"L": [list(map(str, row)) for row in L], "D": list(map(str, D))})
    return {"blocks": factors} if factorization else factors[0]


def _prepare_upper(pairs, matrix, radius, upper):
    v = _upper_witness(pairs, matrix, radius, upper)
    for scale in (10**24,10**48,10**96):
        rounded = [Q(round(x*scale),scale) for x in v]
        if any(rounded) and _rayleigh(pairs,rounded)<upper:
            v=rounded
            break
    return {"vector": list(map(str, v))}


def prepare(enclosure, lower, upper, *, factorization=None, uncertainty=None):
    return _prepare_box(check_box(enclosure), lower, upper, factorization, uncertainty)


def _prepare_box(box, lower, upper, factorization, uncertainty):
    pairs, matrix, radii = box
    lo, hi = number(lower), number(upper)
    require(lo < hi, "eigenvalue bracket is reversed")
    return {
        **_prepare_lower(matrix, radii, lo, factorization, uncertainty),
        **_prepare_upper(pairs, matrix, max(radii), hi),
    }


def refine(enclosure, lower, upper, *, steps=64, digits=16, factorization=None, uncertainty=None):
    """Propose tighter endpoints at fixed source precision and replay them."""
    require(type(steps) is int and 1 <= steps <= 128, "invalid refinement step cap")
    require(type(digits) is int and 1 <= digits <= 24, "invalid refinement digit cap")
    original_lo, original_hi = number(lower), number(upper)
    box = check_box(enclosure)
    _, midpoint, _ = box
    options = {"factorization": factorization, "uncertainty": uncertainty}
    certificate = _prepare_box(box, lower, upper, **options)
    _verify_box(box, lower, upper, certificate, **options)
    blocks = _reversal_blocks(midpoint)
    half = len(midpoint) // 2
    metrics = [([2] * half) + ([1] if len(midpoint) % 2 else []), [2] * half]
    lo, hi = original_lo, original_hi
    for _ in range(steps):
        mid = (lo + hi) / 2
        try:
            if blocks is None:
                positive = min(factor(midpoint, mid)[1]) > 0
            else:
                positive = all(
                    all(value > 0 for value in factor(_shifted(block, [mid * x for x in metric]), 0)[1])
                    for block, metric in zip(blocks, metrics, strict=True)
                )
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
            witness = _prepare_box(box, *proposal, **options)
            _verify_box(box, *proposal, witness, **options)
        except (ValueError, ArithmeticError):
            continue
        best = proposal
    return best


def _rayleigh(pairs, v, *, upper=True):
    norm = sum(x*x for x in v)
    require(norm > 0, "upper witness is zero")
    form = Q(0)
    for i,row in enumerate(pairs):
        for j,(a,b) in enumerate(row[:i + 1]):
            product = v[i]*v[j]
            endpoint = b if (product >= 0) == upper else a
            form += (1 if i == j else 2) * product * endpoint
    return form/norm


def _verify_factor(matrix, certificate):
    n = len(matrix)
    require(type(certificate) is dict and set(certificate) == {"L", "D"},
            "unexpected lower factor fields")
    raw = certificate["L"]
    require(type(raw) is list and len(raw) == n, "wrong factor dimension")
    L = [vector(row,n) for row in raw]
    D = vector(certificate["D"],n)
    require(all(pivot > 0 for pivot in D) and all(L[i][i]==1 and not any(L[i][i+1:]) for i in range(n)),
            "lower witness requires unit triangular factor and positive pivots")
    for i in range(n):
        for j in range(i+1):
            require(sum(L[i][k]*D[k]*L[j][k] for k in range(j+1))==matrix[i][j],
                    "lower witness does not reconstruct the shifted midpoint")


def _verify_lower(matrix, radii, lower, certificate, factorization, uncertainty):
    blocks = _factor_parts(_lower_matrix(matrix, radii, lower, uncertainty), factorization)
    if factorization:
        require(type(certificate) is dict and set(certificate) == {"blocks"}, "unexpected lower factor fields")
        factors = certificate["blocks"]
        require(type(factors) is list and len(factors) == len(blocks), "wrong symmetry block count")
    else:
        factors = [certificate]
    for block, witness in zip(blocks, factors, strict=True):
        _verify_factor(block, witness)
    result = {"lower_exclusive": str(lower), "midpoint_error_row_sum": str(max(radii)),
              "dimension": len(matrix), "metric": "euclidean"}
    if uncertainty == ROW_DIAGONAL:
        result.update(uncertainty=uncertainty, midpoint_error_row_sums=list(map(str, radii)))
    if factorization:
        result["factorization"] = factorization
    return result


def _verify_upper(pairs, upper, certificate):
    require(type(certificate) is dict and set(certificate) == {"vector"}, "unexpected upper proof fields")
    v = vector(certificate["vector"], len(pairs))
    upper_form = _rayleigh(pairs, v)
    require(upper_form < upper, "upper witness does not establish a strict bound")
    return {"upper_exclusive": str(upper), "rayleigh_upper": str(upper_form),
            "dimension": len(pairs), "metric": "euclidean"}


def verify(enclosure, lower, upper, certificate, *, factorization=None, uncertainty=None):
    return _verify_box(check_box(enclosure), lower, upper, certificate, factorization, uncertainty)


def _verify_box(box, lower, upper, certificate, factorization, uncertainty):
    pairs, matrix, radii = box
    lo, hi = number(lower), number(upper)
    require(lo < hi, "eigenvalue bracket is reversed")
    lower_fields = {"blocks"} if factorization else {"L", "D"}
    require(type(certificate) is dict and set(certificate) == lower_fields | {"vector"},
            "unexpected matrix proof fields")
    return {
        **_verify_lower(matrix, radii, lo, {key: certificate[key] for key in lower_fields},
                        factorization, uncertainty),
        **_verify_upper(pairs, hi, {"vector": certificate["vector"]}),
    }


def portable_lower(enclosure, lower, slack, *, uncertainty=None):
    """Propose a stock proof-v1 artifact for the rational subclaim."""
    _, M, radii = check_box(enclosure)
    lo, tau = number(lower), number(slack)
    require(tau > 0, "portable factor needs positive slack")
    shifted = _lower_matrix(M, radii, lo, uncertainty)
    subject = {"type":"positiveDefinite",
               "matrix":[list(map(str, row)) for row in shifted]}
    L,D = factor(shifted,tau)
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
