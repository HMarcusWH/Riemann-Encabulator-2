"""MCP entry points for the six separately packaged Rust math profiles."""

from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StrictInt, StrictStr, with_config
from typing_extensions import TypedDict

from .bridge import native
from .registry import tool


# Keep the wire representation exact for clients with binary64 numbers.
_SAFE = (1 << 53) - 1
Safe = Annotated[StrictInt, Field(ge=-_SAFE, le=_SAFE)]
Integer = Safe | Annotated[StrictStr, Field(pattern=r"^(0|-?[1-9][0-9]{0,38})$")]
Natural = Annotated[StrictInt, Field(ge=0, le=_SAFE)] | Annotated[
    StrictStr, Field(pattern=r"^(0|[1-9][0-9]{0,38})$")
]
Rational = Safe | Annotated[
    StrictStr, Field(pattern=r"^(0|-?[1-9][0-9]{0,38})(/[1-9][0-9]{0,38})?$")
]
BigInteger = Safe | Annotated[StrictStr, Field(max_length=8194, pattern=r"^(0|-?[1-9][0-9]*)$")]
BigRational = Safe | Annotated[
    StrictStr, Field(max_length=8194, pattern=r"^(0|-?[1-9][0-9]*)(/[1-9][0-9]*)?$")
]
Bits = Annotated[StrictInt, Field(ge=1, le=16384)]
Positive32 = Annotated[StrictInt, Field(ge=1, lt=2**32)]
Pair = Annotated[list[Rational], Field(min_length=2, max_length=2)]
ListBound = Field(min_length=1, max_length=12)
Rationals = Annotated[list[Rational], ListBound]
Integers = Annotated[list[Integer], ListBound]
Pairs = Annotated[list[Pair], ListBound]
IntegerMatrix = Annotated[list[Integers], ListBound]
RationalMatrix = Annotated[list[Rationals], ListBound]
PairMatrix = Annotated[list[Pairs], ListBound]
Thresholds = Annotated[list[Rational], Field(max_length=512)]
Powers = Annotated[
    list[Annotated[StrictInt, Field(ge=0, le=256)]], Field(min_length=1, max_length=4)
]
Residues = Annotated[list[Natural], Field(max_length=256)]


@with_config(ConfigDict(extra="forbid", strict=True))
class SmithCertificate(TypedDict):
    left: IntegerMatrix
    left_inverse: IntegerMatrix
    right: IntegerMatrix
    right_inverse: IntegerMatrix
    diagonal: Integers


@with_config(ConfigDict(extra="forbid", strict=True))
class HermiteCertificate(TypedDict):
    left: IntegerMatrix
    left_inverse: IntegerMatrix
    form: IntegerMatrix


@with_config(ConfigDict(extra="forbid", strict=True))
class HomologyCertificate(TypedDict):
    outgoing: SmithCertificate
    incoming: SmithCertificate


@tool
def arbitrary_arithmetic(
    operation: Literal["add", "subtract", "multiply", "divide", "compare", "gcd", "div_rem"],
    left: BigRational,
    right: BigRational,
    bits: Bits = 4096,
) -> dict:
    """Calculate with big rationals, using decimal strings or 'n/d' for fractions.
    Bound operands and intermediates by bits. gcd and div_rem take integers only.
    div_rem gives a nonnegative remainder. compare gives -1, 0 or 1.
    """
    return native("profiles", "arbitrary_arithmetic", locals())


@tool
def arbitrary_ratio(
    samples: Annotated[list[BigInteger], Field(min_length=2, max_length=128)],
    bits: Bits = 4096,
) -> dict:
    """Fit Q(n) a[n+1] = P(n) a[n] on integer samples starting at n=0.
    Search degrees d=0..3 with 2d+2 or more samples, Q(0)=1 and nonnegative
    denominator coefficients. A candidate checks the supplied transitions only.
    The next term can be fractional. no_match includes underdetermined data.
    """
    return native("profiles", "arbitrary_ratio", locals())


@tool
def finite_threshold(x: Thresholds, y: Thresholds) -> dict:
    """Compute det([1 if y[j] < x[i] else 0]) for equal-length nonincreasing rational lists."""
    return native("profiles", "finite_threshold", locals())


@tool
def finite_mobius(height: Annotated[StrictInt, Field(ge=4, le=4096)], p: Positive32, q: Positive32) -> dict:
    """Sum Möbius values in each open cell k² < n < (p/q)k² for k=0..height-1.
    Use a power of two for height and 1 < p/q <= 5/4.
    """
    return native("profiles", "finite_mobius", locals())


@tool
def finite_sphere(
    dimension: Annotated[StrictInt, Field(ge=1, le=128)],
    alphabet: Annotated[StrictInt, Field(ge=1, le=256)],
    max_ratio: Positive32,
    modulus: Natural,
    rank: Natural = 0,
) -> dict:
    """Construct and replay a densest squared-norm bucket of a digit box, then unrank a member.
    Digits run from 0 to alphabet-1. Set modulus >= (max_ratio * alphabet)^dimension.
    rank is zero-based. The packed count table is capped at 500,000 entries.
    """
    return native("profiles", "finite_sphere", locals())


@tool
def complex_arithmetic(
    operation: Literal["add", "subtract", "multiply", "divide", "conjugate", "reciprocal", "norm_squared"],
    left: Pair,
    right: Pair | None = None,
) -> dict:
    """Calculate with Gaussian rationals as [real, imaginary]. Use strings for fractions.
    Supply right only for add, subtract, multiply and divide. norm_squared returns a rational.
    """
    return native("profiles", "complex_arithmetic", locals())


@tool
def complex_gram(matrix: PairMatrix) -> dict:
    """Form the adjoint, Hermitian Gram matrix A* A and its real block form.
    Use a rectangular row array of [real, imaginary] rational pairs. Replay both checks.
    """
    return native("profiles", "complex_gram", locals())


@tool
def complex_solve(
    matrix: PairMatrix,
    rhs: Pairs | None = None,
    rhs_batch: Annotated[list[Pairs], Field(min_length=1, max_length=64)] | None = None,
) -> dict:
    """Solve A x = b with Gaussian rational [real, imaginary] pairs.
    Give one pair per row in rhs, or supply 1 to 64 vectors in rhs_batch to
    share one factorization. Each result in input order replays a solution
    or a left witness y with y* A = 0 and y* b nonzero.
    """
    return native("profiles", "complex_solve", locals())


@tool
def complex_inertia(matrix: PairMatrix) -> dict:
    """Count positive, negative and zero eigenvalues of an exact Hermitian matrix.
    Use [real, imaginary] pairs. Check conjugate symmetry and the real block congruence.
    """
    return native("profiles", "complex_inertia", locals())


@with_config(ConfigDict(extra="forbid", strict=True))
class Monomial(TypedDict):
    coefficient: Rational
    exponents: Powers


@tool
def multivariate_polynomial(
    coefficients: Annotated[list[Rational], Field(max_length=128)],
    exponents: Annotated[list[Powers], Field(max_length=128)],
    point: Annotated[list[Rational], Field(min_length=1, max_length=4)],
    operation: Literal["add", "multiply"] | None = None,
    right: Annotated[list[Monomial], Field(max_length=128)] | None = None,
    substitution: RationalMatrix | None = None,
) -> dict:
    """Evaluate an exact polynomial in 1–4 variables and return all symbolic and evaluated partials.
    Pair each nonzero coefficient with an exponent vector in strictly increasing lexicographic
    order, using point's variable order. Total degree at most 256. Two empty lists represent zero.
    Optionally add or multiply by right, then substitute X -> A X with a square rational matrix.
    """
    return native("profiles", "multivariate_polynomial", locals())


@tool
def multivariate_residue(
    operation: Literal["add", "multiply"],
    left: Residues,
    right: Residues,
    modulus: Natural,
) -> dict:
    """Add or multiply ordinary polynomials over Z/mZ, including composite m.
    Use ascending coefficients between 0 and m-1 and a 64-bit modulus m >= 2.
    The trimmed zero polynomial is [].
    """
    return native("profiles", "multivariate_residue", locals())


@tool
def validated_interval(
    operation: Literal["sqrt", "exp", "ln", "sin", "cos", "square", "reciprocal"],
    interval: Pair,
    steps: Annotated[StrictInt, Field(ge=1, le=64)] = 6,
) -> dict:
    """Enclose a real function on [lower, upper] using checked rational bounds.
    Use radians in [-1,1] for sin and cos. steps controls bisections or series length
    for elementary functions. Square and reciprocal are exact.
    """
    return native("profiles", "validated_interval", locals())


@tool
def validated_system(
    matrix: PairMatrix,
    rhs: Pairs,
    preconditioner: RationalMatrix,
    trial: Rationals,
    weights: Rationals | None = None,
) -> dict:
    """Enclose solutions to an interval linear system or return inconclusive.
    Use [lower, upper] pairs for A and b, a rational approximate inverse, a rational trial
    vector and optional positive coordinate weights. Both matrices must be square.
    """
    return native("profiles", "validated_system", locals())


@tool
def validated_positive_definite(
    lower_triangle: Annotated[list[Pair], Field(min_length=1, max_length=78)],
    factor: RationalMatrix,
    shift: Rational,
) -> dict:
    """Test uniform positive definiteness of symmetric interval matrices around F^T F + shift I.
    Give the lower triangle as a flat row-major list of [lower, upper] pairs including the diagonal.
    Use a square rational factor F and positive shift. Return certified or inconclusive.
    """
    return native("profiles", "validated_positive_definite", locals())


@tool
def lattice_hermite(matrix: IntegerMatrix, certificate: HermiteCertificate | None = None) -> dict:
    """Construct and verify row Hermite normal form H = U A. Supply a certificate to replay it."""
    return native("profiles", "lattice_hermite", locals())


def _check_rows(matrix, vector, rhs, modulus):
    """Replay the original equations with integer products wider than 128 bits."""
    m = int(modulus) if modulus is not None else None
    x = tuple(map(int, vector))
    for row, target in zip(matrix, rhs, strict=True):
        error = sum(int(a) * b for a, b in zip(row, x, strict=True)) - int(target)
        if (error % m if m is not None else error) != 0:
            raise ValueError("Returned vector failed the original equations")


@tool
def lattice_smith(
    matrix: IntegerMatrix,
    rhs: Integers | None = None,
    modulus: Natural | None = None,
    certificate: SmithCertificate | None = None,
) -> dict:
    """Verify Smith form D = U A V and give the integer kernel basis as columns.
    Supply rhs to solve over the integers and modulus >= 2 for modular solutions.
    Check the particular solution or inconsistency witness against the original system.
    Supply an existing certificate to replay its form before solving.
    """
    result = native("profiles", "lattice_smith", locals())
    solve = result.get("solve")
    if solve and solve["status"] == "solved":
        _check_rows(matrix, solve["solution"], rhs, modulus)
        solve["verified"] = True
    return result


@tool
def lattice_homology(
    outgoing: IntegerMatrix,
    incoming: IntegerMatrix,
    certificate: HomologyCertificate | None = None,
) -> dict:
    """Compute integral homology ker(outgoing)/im(incoming) and both verified Smith forms.
    The product outgoing times incoming must be zero. Supply a certificate to replay both forms.
    """
    return native("profiles", "lattice_homology", locals())


@tool
def lattice_module(
    matrix: Annotated[list[Annotated[list[Natural], ListBound]], ListBound],
    modulus: Natural,
    projection: Annotated[list[Annotated[StrictInt, Field(ge=0, lt=12)]], ListBound] | None = None,
) -> dict:
    """Intersect modular homogeneous constraints row by row over Z/mZ with m >= 2.
    Return generating columns and successive index reductions. Check each generator
    and any extracted primitive vector against every row.
    Give zero-based coordinate indices to request a primitive projected vector or null.
    """
    result = native("profiles", "lattice_module", locals())
    if result.get("primitive") is not None:
        _check_rows(matrix, result["primitive"], [0] * len(matrix), modulus)
    return result


@with_config(ConfigDict(extra="forbid", strict=True))
class LaplaceNode(TypedDict):
    frequency: Pair
    multiplicity: Annotated[StrictInt, Field(ge=1, le=12)]


@with_config(ConfigDict(extra="forbid", strict=True))
class PoleTerm(TypedDict):
    pole: Pair
    order: Annotated[StrictInt, Field(ge=1, le=64)]
    coefficient: Pair


@with_config(ConfigDict(extra="forbid", strict=True))
class SpectralAtom(TypedDict):
    pole: Rational
    residue: Rational


Steps = Annotated[StrictInt, Field(ge=1, le=64)]
Rectangle = Annotated[list[Pair], Field(min_length=2, max_length=2)]
Domain = Annotated[list[Pair], Field(min_length=1, max_length=4)]
Component = Annotated[list[Monomial], Field(max_length=128)]


@tool
def complex_laplace(
    nodes: Annotated[list[LaplaceNode], ListBound],
    basis: Literal["monomial", "factorial"] = "monomial",
) -> dict:
    """Construct and check a confluent Laplace Gram matrix and compute its determinant.
    Use distinct complex frequencies of positive real part with total multiplicity at most 12.
    Basis functions are t^k exp(-z t), optionally divided by k!, starting at k=0 per node.
    """
    return native("profiles", "complex_laplace", locals())


@tool
def complex_poles(
    terms: Annotated[list[PoleTerm], Field(min_length=1, max_length=128)],
    center: Pair,
    count: Steps = 4,
) -> dict:
    """Group and cancel coefficient/(z-pole)^order terms and check Taylor coefficients.
    Give exact [real, imaginary] pairs. No surviving pole may coincide with the center.
    """
    return native("profiles", "complex_poles", locals())


@tool
def complex_pick(
    atoms: Annotated[list[SpectralAtom], Field(min_length=1, max_length=128)],
    samples: Pairs,
) -> dict:
    """Construct and check a signed Pick Gram matrix and count its eigenvalue signs.
    Give strictly increasing real poles with signed residues. Complex samples must avoid poles.
    """
    return native("profiles", "complex_pick", locals())


@tool
def validated_rectangle(
    operation: Literal["add", "multiply", "norm_squared", "reciprocal", "exp", "sqrt"],
    left: Rectangle,
    right: Rectangle | None = None,
    steps: Steps = 6,
) -> dict:
    """Enclose complex functions on [[real_lo, real_hi], [imag_lo, imag_hi]].
    Use right only for binary operations. exp needs imaginary bounds in [-1,1].
    Principal sqrt is inconclusive on boxes touching the nonpositive real axis.
    """
    return native("profiles", "validated_rectangle", locals())


@tool
def validated_integral(
    rate: Rational,
    degree: Annotated[StrictInt, Field(ge=0, le=64)],
    window: Pair,
    steps: Steps = 6,
) -> dict:
    """Integrate u^degree exp(-rate u)/degree! over the nonnegative ray.
    Return exact total mass and enclosures for a nonnegative window and its right tail.
    Use a positive rate and specify the exponential series length with steps.
    """
    return native("profiles", "validated_integral", locals())


@tool
def validated_dynamics(
    components: Annotated[list[Component], Field(min_length=1, max_length=4)],
    domain: Domain,
    trajectory: Annotated[list[Domain], Field(min_length=1, max_length=64)] | None = None,
) -> dict:
    """Enclose a polynomial self-map of 1–4 coordinates on a box of intervals.
    Give a monomial list per coordinate. Check invariance and, if certified, give a
    Lipschitz bound below one. Optional trajectory boxes follow the starting domain.
    False inclusion checks are inconclusive because interval images can be too wide.
    """
    return native("profiles", "validated_dynamics", locals())


@tool
def multivariate_roots(
    coefficients: Annotated[list[Natural], Field(min_length=1, max_length=256)],
    roots: Annotated[list[Natural], Field(min_length=1, max_length=128)],
    multiplicity: Annotated[StrictInt, Field(ge=1, le=256)],
    modulus: Natural,
) -> dict:
    """Check that each named root has at least the requested multiplicity over Z/mZ.
    Supply ascending canonical residues for a nonzero polynomial. Root differences must
    be units. A successful response includes the replayed quotient.
    """
    return native("profiles", "multivariate_roots", locals())


@tool
def multivariate_weight(
    exponents: Powers,
    prime: Annotated[StrictInt, Field(ge=2, le=1_000_000)],
    power: Annotated[StrictInt, Field(ge=1, le=63)],
    f: Annotated[StrictInt, Field(ge=1, le=63)],
) -> dict:
    """Reduce p^(s*f)/multinomial(sum(alpha), alpha) modulo p^power for s exponents.
    The prime is checked. Require sum(alpha) < p^f and a 64-bit modulus.
    """
    return native("profiles", "multivariate_weight", locals())


EXAMPLES = {
    "complex_laplace": {"nodes": [{"frequency": [1, 0], "multiplicity": 2}]},
    "complex_poles": {"terms": [{"pole": [0, 0], "coefficient": [1, 0], "order": 1}], "center": [1, 0]},
    "complex_pick": {"atoms": [{"pole": 0, "residue": -1}], "samples": [[0, 1]]},
    "validated_rectangle": {"operation": "multiply", "left": [[1, 1], [1, 1]], "right": [[1, 1], [-1, -1]]},
    "validated_integral": {"rate": 1, "degree": 1, "window": [0, 1]},
    "validated_dynamics": {"components": [[{"coefficient": "1/2", "exponents": [1]}]],
                           "domain": [[-1, 1]], "trajectory": [[["-1/2", "1/2"]]]},
    "multivariate_roots": {"coefficients": [1, 5, 1], "roots": [1], "multiplicity": 2, "modulus": 7},
    "multivariate_weight": {"exponents": [1, 1], "prime": 3, "power": 3, "f": 1},
    "arbitrary_arithmetic": {"operation": "multiply", "left": "1267650600228229401496703205376", "right": "1/3"},
    "arbitrary_ratio": {"samples": [1, 1, 2, 6, 24, 120]},
    "finite_threshold": {"x": [4, 2], "y": [3, "1/2"]},
    "finite_mobius": {"height": 8, "p": 9, "q": 8},
    "finite_sphere": {"dimension": 3, "alphabet": 2, "max_ratio": 2, "modulus": 64},
    "complex_arithmetic": {"operation": "divide", "left": [1, 1], "right": [1, -1]},
    "complex_gram": {"matrix": [[[1, 0], [0, 1]], [[1, 1], [1, 0]]]},
    "complex_solve": {"matrix": [[[1, 1]]], "rhs": [[2, 0]]},
    "complex_inertia": {"matrix": [[[0, 0], [0, 1]], [[0, -1], [0, 0]]]},
    "multivariate_polynomial": {"coefficients": [3, 2, 1], "exponents": [[0, 0], [0, 1], [2, 0]], "point": [4, 5]},
    "multivariate_residue": {"operation": "multiply", "left": [1, 2], "right": [1, 3], "modulus": 6},
    "validated_interval": {"operation": "sqrt", "interval": [2, 2], "steps": 16},
    "validated_system": {"matrix": [[[2, 2]]], "rhs": [[3, 4]], "preconditioner": [["1/2"]], "trial": ["7/4"]},
    "validated_positive_definite": {"lower_triangle": [[2, 2], ["-1/4", "1/4"], [2, 2]],
                                    "factor": [[1, 0], [0, 1]], "shift": 1},
    "lattice_hermite": {"matrix": [[2, 4], [6, 8]]},
    "lattice_smith": {"matrix": [[2, 4]], "rhs": [2], "modulus": 6},
    "lattice_homology": {"outgoing": [[1, 0, 0]], "incoming": [[0], [6], [0]]},
    "lattice_module": {"matrix": [[1, 1]], "modulus": 6, "projection": [0]},
}
OPTIONAL = {name: "native" for name in EXAMPLES}
