"""Parameterized finite mathematics in the checked Rust core."""

from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, with_config
from typing_extensions import NotRequired, TypedDict

from .bridge import native
from .exact import Matrix, Operands, Scalar, Vector
from .registry import tool

Size = Annotated[StrictInt, Field(ge=1, le=24)]
Indices = Annotated[list[Annotated[StrictInt, Field(ge=0, le=23)]], Field(max_length=24)]
Multiplicities = Annotated[list[Size], Field(min_length=1, max_length=24)]
Window = Annotated[list[Scalar], Field(min_length=1, max_length=255)]
Leaf = Annotated[list[Scalar], Field(min_length=1, max_length=1)]
Fork = Annotated[list[Scalar], Field(min_length=3, max_length=3)]


@with_config(ConfigDict(extra="forbid", strict=True))
class Mesh(TypedDict):
    knots: Annotated[list[Scalar], Field(min_length=2, max_length=25)]
    cells: Matrix


@tool
def core_linear(matrix: Matrix, rhs: Vector | None = None) -> dict:
    """Construct and independently check rank, pivot minor and a nullspace basis.
    Give a rectangular matrix up to 24 by 24. With rhs, also obtain a checked
    solution or left-kernel obstruction. Kernel basis vectors are columns.
    Use safe integers or reduced strings such as "-2/3" for all core tools.
    """
    return native("core_ops", "linear", locals())


@tool
def core_rank_check(matrix: Matrix, row_indices: Indices, column_indices: Indices,
                    coefficients: Annotated[list[Scalar], Field(max_length=576)]) -> dict:
    """Replay the certificate from core_linear against a supplied matrix.
    Provide zero-based row and column indices for the minor plus flat row-major
    rank by nullity coefficients for the free columns in original order.
    """
    return native("core_ops", "rank_check", locals())


@tool
def core_witness_check(matrix: Matrix, kind: Literal["solution", "obstruction", "negative"],
                       witness: Vector, rhs: Vector | None = None) -> dict:
    """Check a supplied solution Ax=b or obstruction yᵀA=0, yᵀb≠0 with rhs=b.
    For negative, supply a symmetric matrix and a direction with wᵀAw<0, omitting rhs.
    """
    return native("core_ops", "witness_check", locals())


@tool
def core_schur(matrix: Matrix, coupling: Annotated[list[Scalar], Field(min_length=1, max_length=23)],
               corner: Scalar) -> dict:
    """Border a symmetric matrix of order 1–23 with a coupling and corner.
    Compute the canonical response and Schur scalar or a resonant obstruction.
    Return a checked negative direction on the bordered form in the resonant
    case and whenever the regular scalar is negative.
    """
    return native("core_ops", "schur", locals())


@tool
def core_gram(x: Operands, y: Operands, weight: Scalar = 1) -> dict:
    """Construct and check the canonical direction for weight·(xxᵀ−yyᵀ).
    Use equal-length vectors of length 1–256. Returns Gram entries, determinant,
    actual signed energy and whether this direction gives strict negativity.
    """
    return native("core_ops", "gram", locals())


@tool
def core_tree(nodes: Annotated[list[Leaf | Fork], Field(min_length=1, max_length=1023)],
              limit: Scalar, delay: Annotated[StrictInt, Field(ge=0, le=1023)] = 0) -> dict:
    """Evaluate a rooted binary tree and check a stopping cover or strict high path.
    Use [cost] for leaves and [cost, left, right] for forks with integer child indices
    larger than the parent's. Root is 0. Costs and limit use signed 64-bit rationals.
    Forks can stop at depth ≥ delay. Leaves can always stop.
    """
    return native("core_ops", "tree", locals())


@tool
def core_hermite(nodes: Vector, multiplicities: Multiplicities, values: Vector) -> dict:
    """Interpolate distinct rational nodes and check factorial-normalized jets.
    Group values by node in increasing derivative order starting at zero. Length
    equals the sum of multiplicities (≤24). Coefficients use ascending powers.
    """
    return native("core_ops", "hermite", locals())


@tool
def core_laplace(nodes: Vector, multiplicities: Multiplicities,
                 convention: Literal["power", "derivative"] = "power") -> dict:
    """Construct and check a confluent Laplace Gram matrix and evaluate its determinant.
    Use distinct positive nodes with total multiplicity ≤24. Power uses t^k exp(-at)
    and derivative adds the factor (-1)^k at each node a.
    """
    return native("core_ops", "laplace", locals())


@tool
def core_moments(coefficients: Annotated[list[Scalar], Field(min_length=3, max_length=255)],
                 count: Size = 3) -> dict:
    """Compute centered moments from order zero before and after a checked projection.
    Use an odd-length window. Adjust only the center and its neighbors to make
    the first three moments vanish. Return 1–24 moments from each window.
    """
    return native("core_ops", "moments", locals())


@tool
def core_moment_jet(coefficients: Window,
                    moment_order: Annotated[StrictInt, Field(ge=0, le=24)]) -> dict:
    """Verify vanishing lower moments and compute a scaled ordinary jet and Taylor term.
    Use an odd-length window and order r. The derivative has order 2r+1 with
    the factor (2π)^(2r) removed. The selected moment may itself be zero.
    """
    return native("core_ops", "moment_jet", locals())


@tool
def core_integral(left: Mesh, right: Mesh, weight: Mesh | None = None) -> dict:
    """Integrate two piecewise polynomials with an optional signed polynomial weight.
    Each mesh gives increasing knots and one ascending coefficient row per interval
    in t=(x-left)/(right-left). Mesh endpoints must agree, interior knots can differ.
    """
    return native("core_ops", "integral", locals())


@tool
def core_dirichlet(left: Operands, right: Operands | None = None,
                   weights: Operands | None = None) -> dict:
    """Convolve two functions on 1..N and optionally take a weighted sum.
    Supply equal lengths up to 256. Omit right and weights to construct and check
    the Dirichlet inverse of left, whose first entry must then be nonzero.
    """
    return native("core_ops", "dirichlet", locals())


@tool
def core_hyperbola(weights: Operands) -> dict:
    """Compute the Möbius sieve, cutoff and three terms of U=2E−T, then check equality.
    Supply weights for indices 1..N, with 1 ≤ N ≤ 256.
    """
    return native("core_ops", "hyperbola", locals())


@tool
def core_eigenvalue(form: Matrix, metric: Matrix, index: Size, lower: Scalar, upper: Scalar,
                    steps: Annotated[StrictInt, Field(ge=0, le=64)] = 8) -> dict:
    """Check and refine a closed bracket for an ordered generalized eigenvalue.
    Give symmetric form and positive definite metric of equal order up to 24.
    The lowest eigenvalue has index 1. Exact hits report the full tied index range.
    """
    return native("core_ops", "eigenvalue", locals())


@tool
def core_shift(form: Matrix, basis: Matrix, coordinates: Matrix, leakage_bound: Scalar,
               shift: Scalar) -> dict:
    """Verify a sufficient certificate that form + shift·I is positive semidefinite.
    Supply symmetric H, basis B (columns), coordinates C with BᵀBC=Bᵀ, and
    a nonnegative bound η on ||(I−BC)H||_F. The certificate requires shift ≥ 4η.
    """
    return native("core_ops", "shift", locals())


@tool
def core_cookbook(recipe: Annotated[StrictStr, Field(max_length=100, pattern=r"^[a-z0-9-]+$")] | None = None) -> dict:
    """List the compiled Rust cookbook or run a recipe by ID, such as first-calculation.
    A named call returns source, captured stdout and equality with the documented output.
    Only the programs compiled from the checkout at build time can be selected.
    """
    return native("core_ops", "cookbook", locals())


@tool
def core_characteristic(form: Matrix, points: Annotated[list[Scalar], Field(min_length=2, max_length=25)],
                        metric: Matrix | None = None) -> dict:
    """Interpolate and check det(A−tG) in ascending powers from n+1 distinct shifts.
    Use square form A of order n. Without metric, G is the identity. With a supplied
    metric G, A must be symmetric and G must be symmetric positive definite.
    """
    return native("core_ops", "characteristic", locals())


@tool
def core_inertia(matrix: Matrix) -> dict:
    """Determine positive, negative and zero counts of a symmetric rational form.
    Return checked factors with A[permutation,permutation] = L D Lᵀ, zero-based
    indices, unit block-lower triangular L and block diagonal D.
    On capacity errors, check alternatives for counts by leading minors or symmetric block pivots.
    """
    return native("core_ops", "inertia", locals())


@tool
def core_residual(operator: Matrix, domain_metric: Matrix, codomain_metric: Matrix,
                  residual: Vector, step: Scalar | None = None) -> dict:
    """Take a checked residual step for an m by n operator and m-vector.
    Give positive definite domain (n by n) and codomain (m by m) metrics.
    Omit step for adaptive minimization. A fixed step must pass the descent check.
    Stationarity means a zero adjoint residual.
    """
    return native("core_ops", "residual", locals())


@tool
def core_kernel_energy(nodes: Vector, weights: Vector, coefficients: Vector,
                       kernel: Matrix | None = None, delta: Scalar | None = None) -> dict:
    """Evaluate the energy of p(nodes[i]·nodes[j]) by moments with signed weights.
    Give ascending polynomial coefficients. Optionally supply a comparison kernel
    and nonnegative pointwise tolerance delta together to check a grid error budget.
    """
    return native("core_ops", "kernel_energy", locals())


@tool
def core_weighted_gram(weights: Operands, x: Operands, y: Operands, scale: Scalar = 1) -> dict:
    """Compute a weighted Gram determinant and check twice its value by ordered minors.
    Return the weighted square sum of x+scale·y as energy. Use equal lengths 1–256
    and signed 64-bit rationals. A negative weight is allowed.
    """
    return native("core_ops", "weighted_gram", locals())


Exponent = Annotated[StrictInt, Field(ge=-128, le=128)]
Term = Annotated[list[Annotated[StrictInt, Field(ge=-1000000, le=1000000)]],
                 Field(min_length=2, max_length=2)]
Frequency = Annotated[list[Term], Field(max_length=32)]


@with_config(ConfigDict(extra="forbid", strict=True))
class Series(TypedDict):
    lower: Exponent
    coefficients: Annotated[list[Scalar], Field(max_length=128)]
    exact: StrictBool
    known_below: NotRequired[Annotated[StrictInt, Field(ge=-128, le=256)] | None]


@tool
def core_polynomial(operation: Literal["evaluate", "differentiate", "add", "multiply", "interpolate"],
                    values: Operands, other: Operands | None = None, point: Scalar | None = None,
                    order: Annotated[StrictInt, Field(ge=0, le=256)] = 1) -> dict:
    """Use ascending coefficients in values and optional other, with 64-bit rationals.
    Evaluate returns the value and ordinary derivative of specified order at point.
    Differentiate returns the formal first derivative. For interpolate, values
    holds distinct nodes and other holds the samples. Zero has degree null.
    """
    return native("core_ops", "polynomial", locals())


@tool
def core_laguerre(degree: Annotated[StrictInt, Field(ge=0, le=24)], delta: Scalar = 1) -> dict:
    """Construct and check the monic Laguerre polynomial of degree n.
    Return the scaled squared norm (n!)²/(2·delta)^(2n+1) for positive delta.
    """
    return native("core_ops", "laguerre", locals())


@tool
def core_laurent(operation: Literal["add", "subtract", "multiply", "invert"],
                 left: Series, cutoff: Exponent, right: Series | None = None) -> dict:
    """Combine Laurent series below an exclusive exponent cutoff. Omit right for invert.
    Each coefficient list starts at lower. Set exact=true for finite support and
    false for an unknown tail. If supplied, known_below must be null for exact series
    or lower plus coefficient count otherwise. Requests past provable precision fail.
    """
    return native("core_ops", "laurent", locals())


@tool
def core_sparse_frequency(keys: Annotated[list[Frequency], Field(min_length=1, max_length=64)]) -> dict:
    """Validate sparse frequency keys, multiply all keys and find the first duplicate pair.
    Each key is a list of [prime, exponent] with increasing primes ≤65535 and nonzero
    signed exponents of magnitude ≤1000000. An empty key denotes one.
    """
    return native("core_ops", "sparse_frequency", locals())


@tool
def core_atoms(coordinates: Operands, masses: Operands) -> dict:
    """Coalesce equal rational coordinates, drop zero masses and check the signed support.
    Use equal list lengths up to 256. Return sorted pairs and Jordan masses.
    """
    return native("core_ops", "atoms", locals())


@tool
def core_pick(poles: Vector, residues: Vector, samples: Vector) -> dict:
    """Build and check a signed real Pick Gram matrix on supplied sample points.
    Give strictly increasing poles and matching signed residues. Avoid samples at poles.
    """
    return native("core_ops", "pick", locals())


@tool
def core_jensen(weights: Operands, samples: Operands, order: Annotated[StrictInt, Field(ge=1, le=64)],
                mode: Literal["nonnegative", "positive_part", "negative_part"] = "nonnegative") -> dict:
    """Check a weighted Jensen inequality with nonnegative weights. Supply matching
    samples, using nonnegative values or selecting positive or negative parts.
    """
    return native("core_ops", "jensen", locals())


EXAMPLES = {
    "core_polynomial": {"operation": "interpolate", "values": [-1, 0, 2], "other": [6, 1, 9]},
    "core_laguerre": {"degree": 2},
    "core_laurent": {"operation": "multiply", "cutoff": 0,
                     "left": {"lower": 0, "coefficients": [1, 0], "exact": False},
                     "right": {"lower": -2, "coefficients": [1], "exact": True}},
    "core_sparse_frequency": {"keys": [[[2, 1]], [[2, -2], [3, 1]], [[2, 1]]]},
    "core_atoms": {"coordinates": [0, 1, 0, 2], "masses": [1, 3, -1, -4]},
    "core_pick": {"poles": [2, 4], "residues": [3, -2], "samples": [0, 1]},
    "core_jensen": {"weights": [1, 1], "samples": [1, 3], "order": 2},
    "core_cookbook": {"recipe": "first-calculation"},
    "core_characteristic": {"form": [[1, 2], [3, 4]], "points": [-1, 0, 1]},
    "core_inertia": {"matrix": [[0, 1], [1, 0]]},
    "core_residual": {"operator": [[2]], "domain_metric": [[1]],
                      "codomain_metric": [[1]], "residual": [1]},
    "core_kernel_energy": {"nodes": [-1, 1], "weights": [1, -1], "coefficients": [2, -3],
                           "kernel": [[-1, 5], [5, -1]], "delta": 0},
    "core_weighted_gram": {"weights": [1, -1], "x": [1, 0], "y": [0, 1], "scale": "1/2"},
    "core_linear": {"matrix": [[1, 2], [2, 4]], "rhs": [3, 6]},
    "core_rank_check": {"matrix": [[1, 2], [2, 4]], "row_indices": [0],
                        "column_indices": [0], "coefficients": ["2"]},
    "core_witness_check": {"kind": "obstruction", "matrix": [[1, 2], [2, 4]],
                           "rhs": [3, 7], "witness": [-2, 1]},
    "core_schur": {"matrix": [[2, 0], [0, 0]], "coupling": [4, 0], "corner": 0},
    "core_gram": {"x": [1, 0], "y": [1, 2]},
    "core_tree": {"nodes": [[2, 1, 2], [1], [3]], "limit": 2},
    "core_hermite": {"nodes": [0, 1], "multiplicities": [2, 1], "values": [1, 2, 6]},
    "core_laplace": {"nodes": [1], "multiplicities": [2]},
    "core_moments": {"coefficients": [1, 0, 0, 0, 0], "count": 4},
    "core_moment_jet": {"coefficients": [1, -4, 6, -4, 1], "moment_order": 4},
    "core_integral": {"left": {"knots": [0, 1], "cells": [[0, 1]]},
                      "right": {"knots": [0, 1], "cells": [[1, -1]]}},
    "core_dirichlet": {"left": [1, 1, 1, 1]},
    "core_hyperbola": {"weights": [1, -1, 2, "1/2"]},
    "core_eigenvalue": {"form": [[-6]], "metric": [[2]], "index": 1, "lower": -4, "upper": -2},
    "core_shift": {"form": [[2, 0], [0, 0]], "basis": [[1], [0]], "coordinates": [[1, 0]],
                   "leakage_bound": 0, "shift": 0},
}
OPTIONAL = dict.fromkeys(EXAMPLES, "native")
