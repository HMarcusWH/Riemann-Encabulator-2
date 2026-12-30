#!/usr/bin/env python3
"""Check polynomial certificates over Q with Python integers and fractions only.

Proposers such as python-flint or SymPy suggest factorizations, greatest common
divisors and resultants. This module checks those claims and imports neither:

* a factorization is checked by expanding content * prod(factor^exponent);
* an irreducibility certificate is Rabin's test modulo a prime for one
  variable, a degree-one criterion, or an irreducible specialization together
  with a content certificate;
* coprimality and squarefreeness are certified by nonzero univariate
  resultants at specialization points that keep the leading coefficients;
* a resultant or discriminant is recomputed from the Sylvester matrix by
  fraction-free elimination.

Every check either confirms the claim exactly or raises PolynomialError.

    python3 check_polynomial.py REPLY.json

replays a reply from the MCP polynomial_* and parametric_solve tools, or every
reply in {"replies": [...]} such as qa/integration/polynomial/replies.json.
"""

from fractions import Fraction
import json
from math import gcd
import re
import sys

MAX_VARIABLES = 12
MAX_TERMS = 20_000
MAX_DEGREE = 1024
MAX_TEXT = 1 << 17
MAX_DIGITS = 4096
MAX_DEPTH = 64
DEFAULT_WORK = 50_000_000
PRIMES = [p for p in range(3, 2000) if all(p % q for q in range(2, int(p ** 0.5) + 1))]
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,31}\Z")
_TOKEN = re.compile(r"\s*(?:(\d+)|([A-Za-z_][A-Za-z0-9_]*)|(\*\*|[-+*/^()]))")


class PolynomialError(ValueError):
    """kind is 'invalid' (malformed input), 'limit' (budget) or 'rejected' (false claim)."""

    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def require(ok, message, kind="rejected"):
    if not ok:
        raise PolynomialError(kind, message)


class Ring:
    """Q[variables] with polynomials as {exponent tuple: nonzero Fraction} and a work meter."""

    def __init__(self, variables, work=DEFAULT_WORK):
        require(isinstance(variables, (list, tuple)) and 1 <= len(variables) <= MAX_VARIABLES,
                f"give 1 to {MAX_VARIABLES} variables", "invalid")
        require(all(isinstance(v, str) and _NAME.match(v) for v in variables)
                and len(set(variables)) == len(variables), "variables must be distinct identifiers", "invalid")
        self.variables = tuple(variables)
        self.n = len(variables)
        self.zero_exponent = (0,) * self.n
        self.left = work

    # Bookkeeping -----------------------------------------------------------
    def charge(self, amount):
        self.left -= amount
        require(self.left >= 0, "polynomial work budget exhausted", "limit")

    def bound(self, a):
        require(len(a) <= MAX_TERMS, f"more than {MAX_TERMS} terms", "limit")
        for e, c in a.items():
            require(sum(e) <= MAX_DEGREE, f"total degree above {MAX_DEGREE}", "limit")
            require(c.numerator.bit_length() <= 4 * MAX_DIGITS and c.denominator.bit_length() <= 4 * MAX_DIGITS,
                    "coefficient too large", "limit")
        return a

    def index(self, name):
        require(name in self.variables, f"unknown variable {name!r}", "invalid")
        return self.variables.index(name)

    # Arithmetic ------------------------------------------------------------
    def const(self, c):
        c = Fraction(c)
        return {self.zero_exponent: c} if c else {}

    def var(self, i):
        e = [0] * self.n
        e[i] = 1
        return {tuple(e): Fraction(1)}

    def add(self, a, b, sign=1):
        self.charge(len(a) + len(b))
        out = dict(a)
        for e, c in b.items():
            v = out.get(e, 0) + sign * c
            if v:
                out[e] = v
            else:
                out.pop(e, None)
        return out

    def sub(self, a, b):
        return self.add(a, b, -1)

    def scale(self, a, c):
        c = Fraction(c)
        self.charge(len(a))
        return {e: c * v for e, v in a.items()} if c else {}

    def mul(self, a, b):
        self.charge(len(a) * len(b) + 1)
        # Multiply integer numerators over a common denominator; build Fractions once per term.
        da, db = _denominator(a), _denominator(b)
        ia = [(e, int(c * da)) for e, c in a.items()]
        ib = [(e, int(c * db)) for e, c in b.items()]
        out = {}
        get = out.get
        for e1, c1 in ia:
            for e2, c2 in ib:
                e = tuple(map(sum, zip(e1, e2)))
                out[e] = get(e, 0) + c1 * c2
        scale = da * db
        return self.bound({e: Fraction(v, scale) for e, v in out.items() if v})

    def pow(self, a, k):
        require(type(k) is int and 0 <= k <= MAX_DEGREE, "exponent outside 0..1024", "invalid")
        result, base = self.const(1), a
        while k:
            if k & 1:
                result = self.mul(result, base)
            k >>= 1
            if k:
                base = self.mul(base, base)
        return result

    def divide(self, a, b):
        """Return q with a = q*b, or None when b does not divide a exactly."""
        require(bool(b), "division by zero", "invalid")
        lead_b = max(b)
        cb = b[lead_b]
        r, q = dict(a), {}
        while r:
            lead = max(r)
            if any(x < y for x, y in zip(lead, lead_b)):
                return None
            e = tuple(x - y for x, y in zip(lead, lead_b))
            c = r[lead] / cb
            q[e] = c
            r = self.add(r, self.mul({e: c}, b), -1)
        return q

    def derivative(self, a, i):
        self.charge(len(a))
        out = {}
        for e, c in a.items():
            if e[i]:
                f = list(e)
                f[i] -= 1
                out[tuple(f)] = c * e[i]
        return out

    def degree(self, a, i):
        return max((e[i] for e in a), default=-1)

    def coefficients(self, a, i):
        """The coefficients of a as a polynomial in variable i, keyed by power."""
        out = {}
        for e, c in a.items():
            f = list(e)
            k, f[i] = f[i], 0
            out.setdefault(k, {})[tuple(f)] = c
        return out

    def substitute(self, a, values):
        """Set variables (index -> Fraction) to values; other variables stay."""
        self.charge(len(a) * (len(values) + 1))
        out = {}
        for e, c in a.items():
            f = list(e)
            for i, x in values.items():
                c *= Fraction(x) ** f[i]
                f[i] = 0
            if c:
                f = tuple(f)
                v = out.get(f, 0) + c
                if v:
                    out[f] = v
                else:
                    del out[f]
        return out

    def univariate(self, a, i):
        """Ascending Fraction coefficients of a polynomial in variable i alone."""
        d = self.degree(a, i)
        out = [Fraction(0)] * (d + 1)
        for e, c in a.items():
            require(all(x == 0 for j, x in enumerate(e) if j != i), "not univariate", "invalid")
            out[e[i]] = c
        return out

    def primitive(self, a):
        """(content, p) with a = content*p, p integral, primitive, positive lex-leading coefficient."""
        require(bool(a), "the zero polynomial has no primitive part", "invalid")
        den = 1
        for c in a.values():
            den = den * c.denominator // gcd(den, c.denominator)
        num = 0
        for c in a.values():
            num = gcd(num, c.numerator * (den // c.denominator))
        content = Fraction(num, den)
        if a[max(a)] < 0:
            content = -content
        return content, {e: c / content for e, c in a.items()}

    def is_primitive(self, a):
        return bool(a) and all(c.denominator == 1 for c in a.values()) and a[max(a)] > 0 \
            and _gcd_all(int(c) for c in a.values()) == 1

    # Text ------------------------------------------------------------------
    def parse(self, text):
        require(isinstance(text, str) and 0 < len(text) <= MAX_TEXT, "expression must be 1 to 131072 characters",
                "invalid")
        tokens, position = [], 0
        while position < len(text):
            if text[position:].strip() == "":
                break
            m = _TOKEN.match(text, position)
            require(m is not None, f"unexpected character at offset {position}", "invalid")
            position = m.end()
            if m.group(1) is not None:
                require(len(m.group(1)) <= MAX_DIGITS, "integer literal too long", "limit")
                tokens.append(("int", int(m.group(1))))
            elif m.group(2) is not None:
                tokens.append(("name", m.group(2)))
            else:
                tokens.append(("op", "^" if m.group(3) == "**" else m.group(3)))
        tokens.append(("end", None))
        state = {"at": 0}

        def peek():
            return tokens[state["at"]]

        def take(kind=None, value=None):
            token = tokens[state["at"]]
            require((kind is None or token[0] == kind) and (value is None or token[1] == value),
                    f"expected {value or kind} in expression", "invalid")
            state["at"] += 1
            return token

        def expression(depth):
            require(depth <= MAX_DEPTH, "expression nested too deeply", "limit")
            value = term(depth)
            while peek() in (("op", "+"), ("op", "-")):
                sign = 1 if take()[1] == "+" else -1
                value = self.add(value, term(depth), sign)
            return value

        def term(depth):
            value = unary(depth)
            while peek() in (("op", "*"), ("op", "/")):
                op = take()[1]
                right = unary(depth)
                if op == "*":
                    value = self.mul(value, right)
                else:
                    require(len(right) == 1 and self.zero_exponent in right,
                            "divide only by a nonzero rational constant", "invalid")
                    value = self.scale(value, 1 / right[self.zero_exponent])
            return value

        def unary(depth):
            if peek() in (("op", "+"), ("op", "-")):
                sign = 1 if take()[1] == "+" else -1
                return self.scale(unary(depth + 1), sign)
            return power(depth)

        def power(depth):
            base = atom(depth)
            if peek() == ("op", "^"):
                take()
                exponent = take("int")[1]
                require(exponent <= MAX_DEGREE, "exponent above 1024", "limit")
                base = self.pow(base, exponent)
                require(peek() != ("op", "^"), "write a^(b) chains with parentheses", "invalid")
            return base

        def atom(depth):
            kind, value = peek()
            if kind == "int":
                take()
                return self.const(value)
            if kind == "name":
                take()
                return self.var(self.index(value))
            take("op", "(")
            inner = expression(depth + 1)
            take("op", ")")
            return inner

        result = expression(0)
        require(peek()[0] == "end", "unexpected text after the expression", "invalid")
        return self.bound(result)

    def format(self, a):
        if not a:
            return "0"
        parts = []
        for e in sorted(a, reverse=True):
            c = a[e]
            monomial = "*".join(v if k == 1 else f"{v}^{k}" for v, k in zip(self.variables, e) if k)
            magnitude = abs(c)
            if not monomial:
                text = str(magnitude)
            elif magnitude == 1:
                text = monomial
            else:
                text = f"{magnitude}*{monomial}"
            parts.append(("-" if c < 0 else "+", text))
        head = ("-" if parts[0][0] == "-" else "") + parts[0][1]
        return head + "".join(f" {s} {t}" for s, t in parts[1:])


def _denominator(a):
    d = 1
    for c in a.values():
        d = d * c.denominator // gcd(d, c.denominator)
    return d


def _gcd_all(values):
    g = 0
    for v in values:
        g = gcd(g, v)
    return g


# Univariate arithmetic over Q -------------------------------------------------

def _trim(a):
    while a and a[-1] == 0:
        a.pop()
    return a


def univariate_resultant(f, g, ring):
    """Res(f, g) of ascending coefficient lists over Q (formal degrees = actual degrees)."""
    f, g = _trim(list(f)), _trim(list(g))
    if not f or not g:
        return Fraction(0)
    result = Fraction(1)
    while True:
        m, n = len(f) - 1, len(g) - 1
        if n == 0:
            return result * g[0] ** m
        r = list(f)
        lc = g[-1]
        ring.charge((len(r) + 1) * (n + 1))
        while len(r) - 1 >= n and r:
            c = r[-1] / lc
            shift = len(r) - 1 - n
            for k in range(n + 1):
                r[shift + k] -= c * g[k]
            _trim(r)
        if not r:
            return Fraction(0)
        k = len(r) - 1
        result *= (-1) ** (m * n) * lc ** (m - k)
        f, g = g, r


def resultant(ring, f, g, i):
    """Res_x(f, g) for x = variable i, from the Sylvester matrix by Bareiss elimination over Q[others]."""
    m, n = ring.degree(f, i), ring.degree(g, i)
    require(m >= 0 and n >= 0, "resultant of a zero polynomial", "invalid")
    if all(e[j] == 0 for e in (*f, *g) for j in range(ring.n) if j != i):
        value = univariate_resultant(ring.univariate(f, i), ring.univariate(g, i), ring)
        return ring.const(value)
    if m == 0 or n == 0:
        return ring.pow(f, n) if m == 0 else ring.pow(g, m)
    cf, cg = ring.coefficients(f, i), ring.coefficients(g, i)
    size = m + n
    matrix = [[{} for _ in range(size)] for _ in range(size)]
    for r in range(n):
        for k in range(m + 1):
            matrix[r][r + k] = cf.get(m - k, {})
    for r in range(m):
        for k in range(n + 1):
            matrix[n + r][r + k] = cg.get(n - k, {})
    return determinant(ring, matrix)


def determinant(ring, matrix):
    """Fraction-free Bareiss determinant over Q[variables]; every division is checked exact."""
    size = len(matrix)
    if size == 0:
        return ring.const(1)
    a = [list(row) for row in matrix]
    sign, previous = 1, ring.const(1)
    for k in range(size - 1):
        if not a[k][k]:
            swap = next((r for r in range(k + 1, size) if a[r][k]), None)
            if swap is None:
                return {}
            a[k], a[swap] = a[swap], a[k]
            sign = -sign
        for r in range(k + 1, size):
            for c in range(k + 1, size):
                numerator = ring.sub(ring.mul(a[k][k], a[r][c]), ring.mul(a[r][k], a[k][c]))
                quotient = ring.divide(numerator, previous)
                require(quotient is not None, "Bareiss division was not exact", "invalid")
                a[r][c] = quotient
        previous = a[k][k]
    return ring.scale(a[size - 1][size - 1], sign)


def discriminant(ring, f, i):
    """disc_x f = (-1)^(n(n-1)/2) Res_x(f, f') / lc_x(f) for x = variable i of degree n >= 1."""
    n = ring.degree(f, i)
    require(n >= 1, "the discriminant needs positive degree in the variable", "invalid")
    res = resultant(ring, f, ring.derivative(f, i), i)
    lc = ring.coefficients(f, i)[n]
    quotient = ring.divide(res, lc)
    require(quotient is not None, "Res(f, f') is not divisible by the leading coefficient", "invalid")
    return ring.scale(quotient, (-1) ** (n * (n - 1) // 2))


# Arithmetic modulo a prime -----------------------------------------------------

def _mod_trim(a):
    while a and a[-1] == 0:
        a.pop()
    return a


def _mod_sub(a, b, p):
    size = max(len(a), len(b))
    a, b = a + [0] * (size - len(a)), b + [0] * (size - len(b))
    return _mod_trim([(x - y) % p for x, y in zip(a, b)])


def _mod_reduce(a, f, p, inverse, ring):
    a = _mod_trim([x % p for x in a])
    d = len(f) - 1
    ring.charge(max(0, len(a) - d) * (d + 1) + 1)
    while len(a) - 1 >= d:
        c = a[-1] * inverse % p
        shift = len(a) - 1 - d
        for k in range(d + 1):
            a[shift + k] = (a[shift + k] - c * f[k]) % p
        _mod_trim(a)
    return a


def _mod_mul(a, b, f, p, inverse, ring):
    if not a or not b:
        return []
    ring.charge(len(a) * len(b))
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                out[i + j] += x * y
    return _mod_reduce(out, f, p, inverse, ring)


def _mod_pow(a, e, f, p, inverse, ring):
    result, base = [1], a
    while e:
        if e & 1:
            result = _mod_mul(result, base, f, p, inverse, ring)
        e >>= 1
        if e:
            base = _mod_mul(base, base, f, p, inverse, ring)
    return result


def _mod_gcd(a, b, p, ring):
    a, b = _mod_trim([x % p for x in a]), _mod_trim([x % p for x in b])
    while b:
        a, b = b, _mod_reduce(a, b, p, pow(b[-1], -1, p), ring)
    return a


def _prime_factors(n):
    out, d = [], 2
    while d * d <= n:
        if n % d == 0:
            out.append(d)
            while n % d == 0:
                n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out


def irreducible_mod_p(coefficients, p, ring):
    """Rabin's test: the integer polynomial (ascending) of degree d is irreducible over F_p, p not dividing lc."""
    f = [int(c) % p for c in coefficients]
    d = len(f) - 1
    require(d >= 1 and f[-1] != 0, "the prime divides the leading coefficient")
    if d == 1:
        return True
    inverse = pow(f[-1], -1, p)
    x = [0, 1]
    powers, h = {}, x
    for k in range(1, d + 1):
        h = _mod_pow(h, p, f, p, inverse, ring)
        powers[k] = h
    if _mod_sub(powers[d], x, p):
        return False
    for q in _prime_factors(d):
        if len(_mod_gcd(f, _mod_sub(powers[d // q], x, p), p, ring)) > 1:
            return False
    return True


# Certificates -------------------------------------------------------------------

def _points(count, seed):
    """Deterministic small integer points for specialization searches."""
    state = seed * 2654435761 % (1 << 32) or 1
    for _ in range(40):
        values = []
        for _ in range(count):
            state = (1103515245 * state + 12345) % (1 << 31)
            values.append(state % 23 - 11)
        yield values


def _specialize(ring, a, i, point):
    values = {j: Fraction(point[ring.variables[j]]) for j in range(ring.n) if j != i}
    return ring.substitute(a, values)


def _point_of(ring, i, values):
    others = [ring.variables[j] for j in range(ring.n) if j != i]
    return dict(zip(others, values))


def _specializations(ring, certificate):
    """Read the point for each variable without silently overwriting one."""
    require(isinstance(certificate, list), "invalid specialization list", "invalid")
    entries = {}
    for entry in certificate:
        require(isinstance(entry, dict) and isinstance(entry.get("variable"), str)
                and entry["variable"] in ring.variables and entry["variable"] not in entries,
                "invalid or repeated specialization variable", "invalid")
        v = entry["variable"]
        point = entry.get("point")
        require(isinstance(point, dict) and set(point) == set(ring.variables) - {v}
                and all(type(x) is int for x in point.values()), "invalid specialization point", "invalid")
        entries[v] = point
    return entries


def check_coprime(ring, a, b, certificate):
    """a and b have no common nonconstant factor over Q."""
    require(bool(a) and bool(b), "coprimality of a zero polynomial")
    entries = _specializations(ring, certificate)
    for i, v in enumerate(ring.variables):
        da, db = ring.degree(a, i), ring.degree(b, i)
        if da <= 0 or db <= 0:
            continue
        require(v in entries, f"no specialization certificate for variable {v}")
        point = entries[v]
        sa, sb = _specialize(ring, a, i, point), _specialize(ring, b, i, point)
        require(ring.degree(sa, i) == da and ring.degree(sb, i) == db,
                "the specialization lowers a leading coefficient")
        require(univariate_resultant(ring.univariate(sa, i), ring.univariate(sb, i), ring) != 0,
                f"the specialized resultant in {v} vanishes")
    return True


def _coprime_at(ring, a, b, i, point):
    sa, sb = _specialize(ring, a, i, point), _specialize(ring, b, i, point)
    return (ring.degree(sa, i) == ring.degree(a, i) and ring.degree(sb, i) == ring.degree(b, i)
            and univariate_resultant(ring.univariate(sa, i), ring.univariate(sb, i), ring) != 0)


def find_coprime(ring, a, b):
    """Search specialization points for a coprimality certificate; None if none is found."""
    certificate = []
    for i, v in enumerate(ring.variables):
        if ring.degree(a, i) <= 0 or ring.degree(b, i) <= 0:
            continue
        for values in _points(ring.n - 1, i + 1):
            point = _point_of(ring, i, values)
            if _coprime_at(ring, a, b, i, point):
                certificate.append({"variable": v, "point": point})
                break
        else:
            return None
    check_coprime(ring, a, b, certificate)
    return certificate


def find_squarefree(ring, a):
    certificate = []
    for i, v in enumerate(ring.variables):
        if ring.degree(a, i) < 2:
            continue
        derivative = ring.derivative(a, i)
        for values in _points(ring.n - 1, 7 * i + 3):
            point = _point_of(ring, i, values)
            sa, sd = _specialize(ring, a, i, point), _specialize(ring, derivative, i, point)
            if ring.degree(sa, i) != ring.degree(a, i):
                continue
            if univariate_resultant(ring.univariate(sa, i), ring.univariate(sd, i), ring) != 0:
                certificate.append({"variable": v, "point": point})
                break
        else:
            return None
    return certificate


def check_squarefree(ring, a, certificate):
    """a has no repeated nonconstant factor over Q: Res_x(a, da/dx) != 0 for every x of degree >= 2.

    A repeated factor h involves some x with deg_x h >= 1, so deg_x a >= 2 and h divides da/dx.
    """
    entries = _specializations(ring, certificate)
    for i, v in enumerate(ring.variables):
        d = ring.degree(a, i)
        if d < 2:
            continue
        require(v in entries, f"no squarefree certificate for variable {v}")
        point = entries[v]
        sa = _specialize(ring, a, i, point)
        sd = _specialize(ring, ring.derivative(a, i), i, point)
        require(ring.degree(sa, i) == d, "the specialization lowers the leading coefficient")
        require(univariate_resultant(ring.univariate(sa, i), ring.univariate(sd, i), ring) != 0,
                f"the specialized discriminant in {v} vanishes")
    return True



def check_irreducible(ring, f, certificate):
    """f, integral and primitive with positive leading coefficient, is irreducible over Q."""
    require(ring.is_primitive(f), "factor must be integral and primitive with positive leading coefficient")
    method = certificate.get("method")
    present = [i for i in range(ring.n) if ring.degree(f, i) > 0]
    require(present, "a constant is not irreducible")
    if method == "linear":
        i = ring.index(certificate["variable"])
        require(ring.degree(f, i) == 1, "not of degree one in the variable")
        coefficients = ring.coefficients(f, i)
        a, b = coefficients.get(1, {}), coefficients.get(0, {})
        require(len(a) == 1, "the leading coefficient in the variable is not a monomial")
        (monomial,) = a
        # f = c*m*x + b. A common factor of c*m and b is an integer times a divisor of m;
        # primitivity rules out the integer and the test below rules out each variable of m.
        for j, k in enumerate(monomial):
            if k:
                require(any(e[j] == 0 for e in b), f"{ring.variables[j]} divides both coefficients")
        return True
    if method == "rabin":
        require(len(present) == 1, "Rabin's test applies to one variable")
        i = present[0]
        p = certificate["prime"]
        require(type(p) is int and p in PRIMES, "certificate prime outside the checked table", "invalid")
        coefficients = [int(c) for c in ring.univariate(f, i)]
        require(coefficients[-1] % p != 0, "the prime divides the leading coefficient")
        require(irreducible_mod_p(coefficients, p, ring), "not irreducible modulo the prime")
        return True
    if method == "specialization":
        i = ring.index(certificate["variable"])
        point = certificate["point"]
        require(isinstance(point, dict) and set(point) == set(ring.variables) - {ring.variables[i]}
                and all(type(x) is int for x in point.values()), "invalid specialization point", "invalid")
        image = _specialize(ring, f, i, point)
        require(ring.degree(image, i) == ring.degree(f, i), "the specialization lowers the degree")
        _, primitive_image = ring.primitive(image)
        check_irreducible(ring, primitive_image, {"method": "rabin", "prime": certificate["prime"]})
        content = certificate["content"]
        coefficients = ring.coefficients(f, i)
        if "constant" in content:
            k = content["constant"]
            require(type(k) is int and k in coefficients and set(coefficients[k]) == {ring.zero_exponent},
                    "the named coefficient is not a nonzero constant")
        else:
            j, k = content["pair"]
            require(type(j) is int and type(k) is int and j != k and j in coefficients and k in coefficients,
                    "invalid coefficient pair", "invalid")
            check_coprime(ring, coefficients[j], coefficients[k], content["coprime"])
        return True
    raise PolynomialError("invalid", "unknown irreducibility method")


def find_irreducible(ring, f):
    """Search for an irreducibility certificate of a primitive integral f; None if none is found."""
    present = [i for i in range(ring.n) if ring.degree(f, i) > 0]
    if not present:
        return None
    for i in present:
        if ring.degree(f, i) == 1:
            certificate = {"method": "linear", "variable": ring.variables[i]}
            if _accepts(ring, f, certificate):
                return certificate
    if len(present) == 1:
        coefficients = [int(c) for c in ring.univariate(f, present[0])]
        if len(coefficients) - 1 > 256:
            return None
        for p in PRIMES[:60]:
            if coefficients[-1] % p and irreducible_mod_p(coefficients, p, ring):
                return {"method": "rabin", "prime": p}
        return None
    for i in sorted(present, key=lambda j: ring.degree(f, j)):
        if ring.degree(f, i) > 64:
            continue
        coefficients = ring.coefficients(f, i)
        content = _content_certificate(ring, coefficients)
        if content is None:
            continue
        for values in _points(ring.n - 1, 11 * i + 5):
            point = _point_of(ring, i, values)
            image = _specialize(ring, f, i, point)
            if ring.degree(image, i) != ring.degree(f, i):
                continue
            _, primitive_image = ring.primitive(image)
            prime = find_irreducible(ring, primitive_image)
            if prime and prime.get("method") in ("rabin", "linear"):
                p = prime.get("prime", next(q for q in PRIMES if int(primitive_image[max(primitive_image)]) % q))
                certificate = {"method": "specialization", "variable": ring.variables[i], "point": point,
                               "prime": p, "content": content}
                if _accepts(ring, f, certificate):
                    return certificate
    return None


def _content_certificate(ring, coefficients):
    for k, c in sorted(coefficients.items()):
        if set(c) == {ring.zero_exponent}:
            return {"constant": k}
    keys = sorted(coefficients)
    for x in range(len(keys)):
        for y in range(x + 1, len(keys)):
            certificate = find_coprime(ring, coefficients[keys[x]], coefficients[keys[y]])
            if certificate is not None:
                return {"pair": [keys[x], keys[y]], "coprime": certificate}
    return None


def _accepts(ring, f, certificate):
    try:
        return check_irreducible(ring, f, certificate)
    except PolynomialError as error:
        if error.kind == "rejected":
            return False
        raise


# Parametric linear systems ------------------------------------------------------

def parametric_eliminate(ring, matrix, rhs):
    """Fraction-free Gauss-Jordan elimination of [A | b | I] over Q[parameters].

    Returns (rows, columns, pivots, reduced): the pivot rows and columns in the
    original numbering, the successive pivots (leading minors along the pivot
    sequence) and the reduced augmented rows. Every division is checked exact.
    """
    m, n = len(matrix), len(matrix[0]) if matrix else 0
    a = [list(row) + [rhs[i]] + [ring.const(1) if j == i else {} for j in range(m)] for i, row in enumerate(matrix)]
    order = list(range(m))
    rows, columns, pivots = [], [], []
    previous, r = ring.const(1), 0
    for c in range(n):
        if r == m:
            break
        pivot = next((i for i in range(r, m) if a[i][c]), None)
        if pivot is None:
            continue
        a[r], a[pivot] = a[pivot], a[r]
        order[r], order[pivot] = order[pivot], order[r]
        p = a[r][c]
        for i in range(m):
            if i == r:
                continue
            factor = a[i][c]
            updated = []
            for j in range(len(a[i])):
                value = ring.sub(ring.mul(p, a[i][j]), ring.mul(factor, a[r][j]))
                quotient = ring.divide(value, previous)
                require(quotient is not None, "fraction-free elimination was not exact", "invalid")
                updated.append(quotient)
            a[i] = updated
        rows.append(order[r])
        columns.append(c)
        pivots.append(p)
        previous, r = p, r + 1
    return rows, columns, pivots, a


def check_parametric(ring, matrix, rhs, claim):
    """Check a parametric solution claim; returns the certified generic rank."""
    m, n = len(matrix), len(matrix[0])
    rank = claim["rank"]
    minor = claim["minor"]
    require(len(minor["rows"]) == len(minor["columns"]) == rank and len(set(minor["rows"])) == rank
            and len(set(minor["columns"])) == rank and all(0 <= i < m for i in minor["rows"])
            and all(0 <= j < n for j in minor["columns"]), "invalid minor", "invalid")
    det = determinant(ring, [[matrix[i][j] for j in minor["columns"]] for i in minor["rows"]])
    require(bool(det), "the stated minor vanishes identically")
    kernel = claim["kernel"]
    require(len(kernel) == n - rank, "the kernel basis has the wrong size")
    free = [j for j in range(n) if j not in minor["columns"]]
    for f, vector in zip(free, kernel):
        require(len(vector) == n and bool(vector[f]) and all(not vector[g] for g in free if g != f),
                "kernel vectors are not in echelon form on the free columns")
        for row in matrix:
            total = {}
            for a, x in zip(row, vector):
                if a and x:
                    total = ring.add(total, ring.mul(a, x))
            require(not total, "A k differs from zero")
    if claim.get("inconsistent") is not None:
        y = claim["inconsistent"]
        require(len(y) == m, "the left vector has the wrong length", "invalid")
        for j in range(n):
            total = {}
            for i in range(m):
                if y[i] and matrix[i][j]:
                    total = ring.add(total, ring.mul(y[i], matrix[i][j]))
            require(not total, "y A differs from zero")
        total = {}
        for i in range(m):
            if y[i] and rhs[i]:
                total = ring.add(total, ring.mul(y[i], rhs[i]))
        require(bool(total), "y b vanishes identically")
        return rank
    numerators, d = claim["numerators"], claim["denominator"]
    require(len(numerators) == n and bool(d), "invalid solution", "invalid")
    for row, b in zip(matrix, rhs):
        total = {}
        for a, x in zip(row, numerators):
            if a and x:
                total = ring.add(total, ring.mul(a, x))
        require(total == ring.mul(d, b), "A N differs from d b")
    return rank


# Replies ------------------------------------------------------------------------

def check_factorization(ring, polynomial, content, factors):
    """polynomial == content * prod(f^e) with distinct primitive integral factors."""
    product = ring.const(Fraction(content))
    require(product != {}, "zero content")
    seen = set()
    for f, e in factors:
        require(type(e) is int and e >= 1, "exponents must be positive integers", "invalid")
        require(ring.is_primitive(f) and any(sum(k) for k in f),
                "each factor must be integral, primitive, nonconstant and positively normalized")
        key = tuple(sorted(f.items()))
        require(key not in seen, "repeated factor")
        seen.add(key)
        product = ring.mul(product, ring.pow(f, e))
    require(product == polynomial, "the product of the factors differs from the input")
    return True


def _check_all_pairs(ring, factors, records):
    """Require one checked witness per unordered pair, in any order."""
    n = len(factors)
    require(isinstance(records, list) and len(records) == n * (n - 1) // 2,
            "need one coprimality certificate for every factor pair")
    seen = set()
    for entry in records:
        require(isinstance(entry, dict) and isinstance(entry.get("certificate"), list),
                "invalid coprimality certificate", "invalid")
        pair = entry.get("pair")
        require(isinstance(pair, list) and len(pair) == 2
                and all(type(i) is int and 0 <= i < n for i in pair) and pair[0] != pair[1],
                "expected two distinct factor indices", "invalid")
        a, b = sorted(pair)
        require((a, b) not in seen, "repeated factor pair")
        seen.add((a, b))
        check_coprime(ring, factors[a][0], factors[b][0], entry["certificate"])


def replay(reply, work=DEFAULT_WORK):
    """Recheck an MCP polynomial_* reply; returns the list of checked claims."""
    ring = Ring(reply["variables"], work)
    parse = ring.parse
    checked = []
    kind = reply["operation"]
    if kind in ("factor", "squarefree"):
        f = parse(reply["polynomial"])
        factors = [(parse(item["factor"]), item["exponent"]) for item in reply["factors"]]
        check_factorization(ring, f, Fraction(reply["content"]), factors)
        checked.append("product")
        for (g, _), item in zip(factors, reply["factors"]):
            if kind == "factor" and item.get("irreducible") == "certified":
                check_irreducible(ring, g, item["certificate"])
                checked.append("irreducible " + item["factor"])
            if kind == "squarefree" and item.get("squarefree") == "certified":
                check_squarefree(ring, g, item.get("certificate"))
                checked.append("squarefree " + item["factor"])
        if kind == "squarefree" and reply.get("coprime") == "certified":
            _check_all_pairs(ring, factors, reply.get("coprimeCertificates"))
            checked.append("pairwise coprime")
        if "complete" in reply:
            key = "irreducible" if kind == "factor" else "squarefree"
            complete = all(item.get(key) == "certified" for item in reply["factors"])
            if kind == "squarefree":
                complete = complete and reply.get("coprime") == "certified"
            require(reply["complete"] is complete, "completeness does not match the checked claims")
    elif kind == "gcd":
        g = parse(reply["gcd"])
        inputs = [parse(p) for p in reply["polynomials"]]
        cofactors = [parse(h) for h in reply["cofactors"]]
        require(len(inputs) == len(cofactors), "one cofactor per input", "invalid")
        for f, h in zip(inputs, cofactors):
            require(ring.mul(g, h) == f, "gcd times cofactor differs from the input")
        require(g == {} or ring.is_primitive(g) or g == ring.const(1), "gcd is not normalized")
        checked.append("divides")
        if reply.get("maximal") == "certified":
            certificate = reply["certificate"]
            if "constant" in certificate:
                require(len(cofactors[certificate["constant"]]) == 1
                        and ring.zero_exponent in cofactors[certificate["constant"]],
                        "the named cofactor is not constant")
            else:
                weights = certificate["weights"]
                require(len(weights) == len(cofactors) and weights[certificate["first"]] == 0,
                        "invalid combination", "invalid")
                combination = {}
                for w, h in zip(weights, cofactors):
                    combination = ring.add(combination, ring.scale(h, Fraction(w)))
                check_coprime(ring, cofactors[certificate["first"]], combination, certificate["coprime"])
            checked.append("maximal")
    elif kind in ("resultant", "discriminant"):
        i = ring.index(reply["variable"])
        f = parse(reply["f"])
        if kind == "resultant":
            value = resultant(ring, f, parse(reply["g"]), i)
        else:
            value = discriminant(ring, f, i)
        require(value == parse(reply["result"]), f"the {kind} differs from the recomputed value")
        checked.append(kind)
    elif kind == "parametric":
        matrix = [[parse(t) for t in row] for row in reply["matrix"]]
        rhs = [parse(t) for t in reply["rhs"]]
        require(matrix and all(len(row) == len(matrix[0]) for row in matrix) and len(rhs) == len(matrix),
                "matrix and right-hand side shapes differ", "invalid")
        claim = {"rank": reply["rank"], "minor": reply["minor"],
                 "kernel": [[parse(t) for t in k] for k in reply["kernel"]]}
        if reply["consistent"]:
            claim["numerators"] = [parse(t) for t in reply["numerators"]]
            claim["denominator"] = parse(reply["denominator"])
        else:
            claim["inconsistent"] = [parse(t) for t in reply["left"]]
        check_parametric(ring, matrix, rhs, claim)
        checked += ["rank", "kernel", "solution" if reply["consistent"] else "inconsistent"]
    else:
        raise PolynomialError("invalid", "unknown operation")
    return checked


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[0], "rb") as handle:
        document = json.load(handle)
    # One reply, or {"replies": [...]} as stored by qa/integration/polynomial.
    replies = document["replies"] if isinstance(document, dict) and "replies" in document else [document]
    claims = []
    for number, reply in enumerate(replies):
        try:
            claims.append(replay(reply))
        except PolynomialError as error:
            print(json.dumps({"status": error.kind, "reply": number, "message": str(error)}))
            return 1
    print(json.dumps({"status": "checked", "replies": len(claims),
                      "claims": claims[0] if len(claims) == 1 else sum(len(c) for c in claims)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
