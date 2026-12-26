"""Multivariate polynomial algebra over Q: a proposer suggests, an exact checker decides.

python-flint (or SymPy when flint is absent) proposes factorizations, gcds and
resultants. verification/check_polynomial.py, which imports neither, checks
each claim with Python integers and fractions. Every reply labels each part as
certified or unchecked; only certified parts are established.
"""

from fractions import Fraction
from functools import lru_cache
import importlib.util
import os
import re
import sys
from typing import Annotated, Literal

from pydantic import Field, StrictStr

from .failures import Code, ToolFailure
from .registry import ROOT, tool

# About ten seconds of exact arithmetic; larger products are refused before they start.
WORK = 8_000_000
Text = Annotated[StrictStr, Field(min_length=1, max_length=65536)]
Name = Annotated[StrictStr, Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")]
Names = Annotated[list[Name], Field(min_length=1, max_length=12)]
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


@lru_cache(maxsize=1)
def checker():
    """Load the packaged checker once; it must not import a proposer."""
    name = "_encabulator_polynomial_checker"
    spec = importlib.util.spec_from_file_location(name, ROOT / "verification/check_polynomial.py")
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, "Polynomial checker missing from installation")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def proposer():
    """Return ("flint", module) or ("sympy", module) by backends.polynomial_provider.

    ENCABULATOR_POLYNOMIAL_PROPOSER may force either; a forced provider is never replaced.
    """
    from .backends import polynomial_provider
    kind, reason = polynomial_provider()
    if reason == "invalid":
        raise ToolFailure(Code.INVALID, "ENCABULATOR_POLYNOMIAL_PROPOSER must be flint or sympy")
    if kind is None:
        message = ("Polynomial tools need python-flint or SymPy ([full] extra)" if reason.startswith("neither")
                   else f"The requested polynomial proposer is unavailable: {reason}")
        raise ToolFailure(Code.UNAVAILABLE, message)
    try:
        module = __import__(kind)
    except ImportError:
        raise ToolFailure(Code.UNAVAILABLE, f"{kind} failed to import") from None
    return kind, module


def _label(kind, module):
    return f"{'python-flint' if kind == 'flint' else 'SymPy'} {module.__version__}"


def _fail(error):
    code = {"invalid": Code.INVALID, "limit": Code.LIMIT}.get(error.kind, Code.REJECTED)
    return ToolFailure(code, str(error))


def _ring(texts, variables):
    c = checker()
    if variables is None:
        found = sorted({m.group(0) for t in texts for m in _IDENT.finditer(t)})
        variables = found or ["x"]
    try:
        ring = c.Ring(list(variables), WORK)
        return ring, [ring.parse(t) for t in texts]
    except c.PolynomialError as error:
        raise _fail(error) from None


class _Flint:
    def __init__(self, module, ring):
        self.m = module
        self.ring = ring
        self.ctx = module.fmpq_mpoly_ctx.get(ring.variables, "lex")

    def to(self, a):
        return self.ctx.from_dict({e: self.m.fmpq(c.numerator, c.denominator) for e, c in a.items()})

    def back(self, p):
        return {tuple(int(x) for x in e): Fraction(int(c.p), int(c.q)) for e, c in p.to_dict().items() if c != 0}

    def factor(self, a, squarefree):
        _, parts = (self.to(a).factor_squarefree() if squarefree else self.to(a).factor())
        return [(self.back(p), int(e)) for p, e in parts]

    def gcd(self, items):
        g = self.to(items[0])
        for a in items[1:]:
            g = g.gcd(self.to(a))
        return self.back(g)

    def resultant(self, f, g, name):
        return self.back(self.to(f).resultant(self.to(g), name))

    def discriminant(self, f, name):
        return self.back(self.to(f).discriminant(name))


class _Sympy:
    def __init__(self, module, ring):
        self.m = module
        self.ring = ring
        self.gens = module.symbols(list(ring.variables))

    def to(self, a):
        terms = {e: self.m.Rational(c.numerator, c.denominator) for e, c in a.items()} or {(0,) * self.ring.n: 0}
        return self.m.Poly.from_dict(terms, *self.gens, domain="QQ")

    def back(self, p):
        if not isinstance(p, self.m.Poly):
            p = self.m.Poly(p, *self.gens, domain="QQ")
        return {tuple(int(x) for x in e): Fraction(int(c.p), int(c.q)) for e, c in p.as_dict().items() if c != 0}

    def factor(self, a, squarefree):
        _, parts = self.to(a).sqf_list() if squarefree else self.to(a).factor_list()
        return [(self.back(p), int(e)) for p, e in parts]

    def gcd(self, items):
        g = self.to(items[0])
        for a in items[1:]:
            g = g.gcd(self.to(a))
        return self.back(g)

    def resultant(self, f, g, name):
        gen = self.gens[self.ring.variables.index(name)]
        return self.back(self.m.resultant(self.to(f).as_expr(), self.to(g).as_expr(), gen))

    def discriminant(self, f, name):
        gen = self.gens[self.ring.variables.index(name)]
        return self.back(self.m.discriminant(self.to(f).as_expr(), gen))


def _engine(ring):
    kind, module = proposer()
    return (_Flint if kind == "flint" else _Sympy)(module, ring), _label(kind, module)


@tool
def polynomial_factor(polynomial: Text, variables: Names | None = None,
                      mode: Literal["irreducible", "squarefree"] = "irreducible") -> dict:
    """Factor a polynomial over Q, e.g. '(y+5)^2-(y^3+17)', with + - * / ^, integers and names.
    Variables default to the sorted names; the order fixes the lex normalization. The reply gives
    content and factors, each integral, primitive, with positive lex-leading coefficient.
    content * prod(factor^exponent) is always checked by exact expansion. Each factor is marked
    irreducible 'certified' (Rabin mod p, degree-one or specialization certificate) or
    'unchecked'. Mode squarefree certifies squarefree, pairwise coprime parts instead.
    """
    c = checker()
    ring, (f,) = _ring([polynomial], variables)
    if not f:
        raise ToolFailure(Code.INVALID, "The zero polynomial has no factorization")
    engine, label = _engine(ring)
    squarefree = mode == "squarefree"
    try:
        proposed = [(ring.primitive(p)[1], e) for p, e in engine.factor(f, squarefree) if any(map(sum, p))]
        product = ring.const(1)
        for p, e in proposed:
            product = ring.mul(product, ring.pow(p, e))
        content = f[max(f)] / product[max(product)]
        c.check_factorization(ring, f, content, proposed)
        factors, certified = [], 0
        for p, e in sorted(proposed, key=lambda item: (sum(map(sum, item[0])), ring.format(item[0]))):
            item = {"factor": ring.format(p), "exponent": e}
            certificate = c.find_squarefree(ring, p) if squarefree else c.find_irreducible(ring, p)
            key = "squarefree" if squarefree else "irreducible"
            item[key] = "certified" if certificate is not None else "unchecked"
            if certificate is not None:
                item["certificate"] = certificate
                certified += 1
            factors.append(item)
        reply = {"operation": "squarefree" if squarefree else "factor", "variables": list(ring.variables),
                 "polynomial": polynomial, "content": str(content), "factors": factors,
                 "proposer": label, "product_checked": True}
        if squarefree:
            parsed = [ring.parse(item["factor"]) for item in factors]
            pairs = []
            for i in range(len(parsed)):
                for j in range(i + 1, len(parsed)):
                    certificate = c.find_coprime(ring, parsed[i], parsed[j])
                    if certificate is None:
                        break
                    pairs.append({"pair": [i, j], "certificate": certificate})
            complete = len(pairs) == len(parsed) * (len(parsed) - 1) // 2
            reply["coprime"] = "certified" if complete else "unchecked"
            if complete:
                reply["coprimeCertificates"] = pairs
        reply["checked"] = c.replay(reply, WORK)
    except c.PolynomialError as error:
        raise _fail(error) from None
    reply["complete"] = certified == len(factors) and reply.get("coprime", "certified") == "certified"
    reply["verified"] = True
    return reply


@tool
def polynomial_gcd(polynomials: Annotated[list[Text], Field(min_length=2, max_length=16)],
                   variables: Names | None = None) -> dict:
    """Greatest common divisor over Q of 2-16 polynomials, with exact cofactors.
    The gcd is integral, primitive, with positive lex-leading coefficient. gcd * cofactor = input
    is checked by expansion. Maximality is 'certified' when the cofactors are shown coprime by
    nonzero specialized resultants, otherwise 'unchecked'.
    """
    c = checker()
    ring, inputs = _ring(polynomials, variables)
    if not any(inputs):
        raise ToolFailure(Code.INVALID, "The gcd of zero polynomials is undefined")
    engine, label = _engine(ring)
    try:
        g = ring.primitive(engine.gcd([p for p in inputs if p]))[1]
        cofactors = []
        for p in inputs:
            q = ring.divide(p, g)
            if q is None:
                raise c.PolynomialError("rejected", "the proposed gcd does not divide every input")
            cofactors.append(q)
        reply = {"operation": "gcd", "variables": list(ring.variables),
                 "polynomials": list(polynomials), "gcd": ring.format(g),
                 "cofactors": [ring.format(q) for q in cofactors], "divides": "certified",
                 "proposer": label}
        certificate = _maximality(c, ring, cofactors)
        reply["maximal"] = "certified" if certificate is not None else "unchecked"
        if certificate is not None:
            reply["certificate"] = certificate
        reply["checked"] = c.replay(reply, WORK)
    except c.PolynomialError as error:
        raise _fail(error) from None
    reply["verified"] = True
    return reply


def _maximality(c, ring, cofactors):
    nonzero = [i for i, q in enumerate(cofactors) if q]
    for i in nonzero:
        if set(cofactors[i]) == {ring.zero_exponent}:
            return {"constant": i}
    first = min(nonzero, key=lambda i: (len(cofactors[i]), i))
    others = [i for i in nonzero if i != first]
    trials = [[1 if k == j else 0 for k in range(len(cofactors))] for j in others]
    trials += [[0 if k == first or not cofactors[k] else 1 + (k * 7 + s) % 5 for k in range(len(cofactors))]
               for s in range(3)]
    for weights in trials:
        combination = {}
        for w, q in zip(weights, cofactors):
            combination = ring.add(combination, ring.scale(q, w))
        if not combination:
            continue
        certificate = c.find_coprime(ring, cofactors[first], combination)
        if certificate is not None:
            return {"first": first, "weights": weights, "coprime": certificate}
    return None


@tool
def polynomial_resultant(f: Text, variable: Name, g: Text | None = None, variables: Names | None = None) -> dict:
    """Resultant Res_x(f, g) over Q, or the discriminant of f in x when g is omitted.
    disc_x f = (-1)^(n(n-1)/2) Res_x(f, f') / lc_x(f). The proposer's value is accepted only
    after an exact recomputation from the Sylvester matrix by fraction-free elimination.
    """
    c = checker()
    texts = [f] if g is None else [f, g]
    ring, parsed = _ring(texts, variables if variables is not None else
                         sorted({*(m.group(0) for t in texts for m in _IDENT.finditer(t)), variable}))
    if variable not in ring.variables:
        raise ToolFailure(Code.INVALID, "The elimination variable must be one of the variables")
    if not all(parsed):
        raise ToolFailure(Code.INVALID, "Resultants of the zero polynomial are not defined here")
    engine, label = _engine(ring)
    try:
        if g is None:
            proposed = engine.discriminant(parsed[0], variable)
        else:
            proposed = engine.resultant(parsed[0], parsed[1], variable)
        reply = {"operation": "resultant" if g is not None else "discriminant", "variables": list(ring.variables),
                 "variable": variable, "f": f, "result": ring.format(proposed),
                 "proposer": label}
        if g is not None:
            reply["g"] = g
        reply["checked"] = c.replay(reply, WORK)
    except c.PolynomialError as error:
        raise _fail(error) from None
    reply["verified"] = True
    return reply


Entries = Annotated[list[Annotated[list[Text], Field(min_length=1, max_length=24)]], Field(min_length=1, max_length=24)]


@tool
def parametric_solve(matrix: Entries, rhs: Annotated[list[Text], Field(min_length=1, max_length=24)],
                     parameters: Names | None = None) -> dict:
    """Solve A x = b over Q(parameters) by fraction-free Gauss-Jordan elimination (Bareiss).
    Entries are polynomials in the parameters, e.g. [["1", "1"], ["a", "b"]]. The reply gives the
    generic rank, x = N/d (free variables zero), a kernel basis and every pivot; the pivots'
    zero sets are the exceptional strata. A N = d b and A k = 0 are checked by expansion and the
    rank by a nonzero minor. The formula holds wherever d is nonzero. A generically inconsistent
    system returns y with y A = 0 and y b nonzero instead.
    """
    c = checker()
    if len(rhs) != len(matrix) or any(len(row) != len(matrix[0]) for row in matrix):
        raise ToolFailure(Code.INVALID, "Give a rectangular matrix and one right-hand side per row")
    texts = [t for row in matrix for t in row] + list(rhs)
    names = parameters or sorted({m.group(0) for t in texts for m in _IDENT.finditer(t)}) or ["_"]
    ring, parsed = _ring(texts, names)
    n = len(matrix[0])
    A = [parsed[i * n:(i + 1) * n] for i in range(len(matrix))]
    b = parsed[len(matrix) * n:]
    engine, label = _engine(ring)
    try:
        rows, columns, pivots, reduced = c.parametric_eliminate(ring, A, b)
        r = len(columns)
        D = pivots[-1] if pivots else ring.const(1)
        free = [j for j in range(n) if j not in columns]
        kernel = []
        for f in free:
            vector = [{} for _ in range(n)]
            vector[f] = D
            for i, column in enumerate(columns):
                vector[column] = ring.scale(reduced[i][f], -1)
            kernel.append(_reduce(ring, engine, vector))
        reply = {"operation": "parametric", "variables": list(ring.variables),
                 "matrix": [list(row) for row in matrix], "rhs": list(rhs),
                 "rank": r, "minor": {"rows": rows, "columns": columns},
                 "pivots": [ring.format(x) for x in pivots],
                 "kernel": [[ring.format(x) for x in k] for k in kernel], "proposer": label}
        inconsistent = next((i for i in range(r, len(A)) if reduced[i][n]), None)
        reply["consistent"] = inconsistent is None
        if inconsistent is None:
            numerators = [{} for _ in range(n)]
            for i, column in enumerate(columns):
                numerators[column] = reduced[i][n]
            *numerators, d = _reduce(ring, engine, numerators + [D])
            reply["numerators"] = [ring.format(x) for x in numerators]
            reply["denominator"] = ring.format(d)
            strata = d
        else:
            left = _reduce(ring, engine, reduced[inconsistent][n + 1:])
            reply["left"] = [ring.format(x) for x in left]
            strata = D
        reply["strata"] = _strata(c, ring, engine, strata)
        reply["checked"] = c.replay(reply, WORK)
    except c.PolynomialError as error:
        raise _fail(error) from None
    reply["verified"] = True
    return reply


def _reduce(ring, engine, vector):
    """Divide a polynomial vector by the gcd of its entries; the last nonzero entry stays positive."""
    nonzero = [x for x in vector if x]
    if not nonzero:
        return vector
    g = ring.primitive(engine.gcd(nonzero))[1]
    out = []
    for x in vector:
        q = ring.divide(x, g) if x else {}
        if x and q is None:
            raise checker().PolynomialError("rejected", "the proposed gcd does not divide the vector")
        out.append(q)
    last = next(x for x in reversed(out) if x)
    sign = -1 if last[max(last)] < 0 else 1
    return [ring.scale(x, sign) for x in out]


def _strata(c, ring, engine, d):
    """Irreducible factors of the denominator: the parameter values where the formula may fail."""
    if not any(map(sum, d)):
        return []
    factors = [(ring.primitive(p)[1], e) for p, e in engine.factor(d, False) if any(map(sum, p))]
    product = ring.const(1)
    for p, e in factors:
        product = ring.mul(product, ring.pow(p, e))
    c.check_factorization(ring, d, d[max(d)] / product[max(product)], factors)
    out = []
    for p, e in factors:
        certificate = c.find_irreducible(ring, p)
        out.append({"factor": ring.format(p), "exponent": e,
                    "irreducible": "certified" if certificate is not None else "unchecked"})
    return out


EXAMPLES = {
    "polynomial_factor": {"polynomial": "(y+5)^2-(y^3+17)"},
    "polynomial_gcd": {"polynomials": ["x^2*y - y", "x*y^2 + y^2"]},
    "polynomial_resultant": {"f": "t^3 - a", "g": "t^2 - b", "variable": "t"},
    "parametric_solve": {"matrix": [["1", "0", "0"], ["-a-b", "1", "1"], ["a*b", "-b", "-a"]],
                         "rhs": ["0", "(1-a)*(1-b)", "0"]},
}
OPTIONAL = dict.fromkeys(EXAMPLES, "SymPy or python-flint")
