"""Reproduce selected *component* calculations from B01–B12 with custom SymPy code.
The benchmark formulas are supplied by the single-PR kit. No RE2 imports or data files.
"""
import json
import sympy as sp
from sympy.solvers.simplex import lpmin

if not __debug__:
    raise RuntimeError("Enable assertions")
results = {}
M = sp.Matrix
x, t, s = sp.symbols("x t s")
half = sp.Rational(1, 2)
atoms = [(1, 1), (2, 2), (4, 1)]

def m(n):
    return sum(a * sp.Integer(u)**n for u, a in atoms)

# B01. Moment form, kernel and a changed border.
H = M(3, 3, lambda i, j: m(i+j))
v = M([2, -3, 2])
z, = M(4, 4, lambda i, j: m(i+j)).nullspace()
border = M([m(i+4) for i in range(4)])
assert z.dot(border) == 0
border[3] += 1
results["B01"] = [H.det(), v.dot(H*v), z.dot(border)]

# B02. Solve for the coefficient that cancels the leading Schur term.
A, b = H[:2, :2], H[:2, 2]
c = b.dot(A.inv()*b)
D = (A+t*sp.eye(2)).row_join(t*b).col_join((t*b).T.row_join(M([[c*t**2]])))
e = sp.Rational(1, 10)
assert (A-e*sp.eye(2)).is_positive_definite
assert sp.Poly(D.det(), t).coeff_monomial(t**2) == 0
assert D.det().subs(t, -e) < 0 < D.det().subs(t, e)
results["B02"] = [c, sp.factor(D.det())]

# B03. Compare a fixed-support LP with a three-measurement fit.
p, q, r = sp.symbols("p q r")
f, fit = lpmin(r, [p >= 0, q >= 0, r >= 0, sp.Eq(p+q+r, 4), sp.Eq(p+2*q+4*r, 9)])
V = M([[u**j for u, _ in atoms] for j in range(3)])
weights = V.inv()*M([m(i) for i in range(3)])
results["B03"] = [f, (p+4*q+16*r).subs(fit), m(2), weights.dot(M([1, 8, 64]))]

# B04. Laplace transform, filtered local residue and confluent Gram matrix.
g = sp.exp(-t/2)+2*sp.exp(-t)+sp.exp(-2*t)+t*sp.exp(-t/2)
F, abscissa, cond = sp.laplace_transform(g, t, s)
assert cond and 2 > abscissa
basis = [(half, 0), (1, 0), (2, 0), (half, 1)]
gram = M([[sp.factorial(i+j)/(a+b)**(i+j+1) for a, i in basis] for b, j in basis])
results["B04"] = [F.subs(s, 2), sp.residue((s*s-half**2)*F, s, -half), gram.det()]

# B05. Dense computation on the synthetic model. Derive a basis of the nullspace.
I, domain = sp.eye(11), list(range(-5, 6))
C = M([[sp.Rational(1, pole-i) for i in domain] for pole in [-9, -7, -6, 6, 7, 9]])
G = C.T*sp.diag(1, 2, 1, 1, 2, 1)*C
X = sp.diag(*domain)
S = M.hstack(*M([[i**j for i in domain] for j in range(8)]).nullspace())
B, R = (I+X**2)*S, I[:, ::-1]
assert (B.T*(half*I+G)*B).is_positive_definite
results["B05"] = [G.rank(), (G+I).rank(), (G*X-X*G).rank(), ((I+R)*B).rank(), ((I-R)*B).rank()]

# B06. The supplied three atoms give an explicit upper decomposition.
flat = M(3, 9, lambda i, j: m(i+j//3+j%3))
assert flat == sum((a*M([u**i for i in range(3)])*M([u**(j//3+j%3) for j in range(9)]).T
                    for u, a in atoms), sp.zeros(3, 9))
assert flat.rank() == len(atoms)
ann = sum(z[i]*x**i for i in range(4))
assert all(ann.subs(x, u) == 0 for u, a in atoms)
results["B06"] = [flat.rank(), sp.factor(ann)]

# B07. Take the algebraic condition as supplied and join an energy inequality.
a, b = sp.symbols("a b", integer=True)
condition = sp.Eq(a*b, 0) & (sp.integrate(a*a, (t, 1, 2)) <= 1)
results["B07"] = [condition.subs({a: i, b: j}) for i, j in [(0, 7), (1, 0), (2, 0), (1, 1)]]

# B08. Compare an exact eigenvalue calculation and the grid-minus-variation bound.
U = M([[2, t], [t, 2]])
assert U.diff(t).diff(t).is_zero_matrix
grid = min(min(U.subs(t, T).eigenvals()) for T in [-1, 0, 1])
results["B08"] = [*sorted(U.eigenvals(), key=str), grid-max(U.diff(t).singular_values())*half]

# B09. Take the stated all-index formula as input.
n = sp.symbols("n", integer=True, nonnegative=True)
expr = (2**n+1)/4**n
results["B09"] = [sp.summation(expr, (n, 0, sp.oo)), sp.summation(expr, (n, 4, sp.oo))]

# B10. Weighted centered moments and observation-column ranks with duplicated node.
def mat(points):
    return M([[(u-2)**j for j in range(3)] for u in points])
results["B10"] = list(mat([1, 2, 4]).T*M([1, 2, 1])) + [mat([1, 1, 4])[:, :k].rank() for k in [1, 2, 3]]

# B11. Check only the supplied majorant's monotonicity and resulting geometric sum.
j = sp.symbols("j", positive=True, integer=True)
u = (6*j+1)/16**j
assert sp.reduce_inequalities([j >= 1, 16*(6*j+1) <= 6*(j+1)+1], j) is sp.false
results["B11"] = [u.subs(j, 1), sp.summation((1-u.subs(j, 1))**-1*half**n, (n, 8, sp.oo))]

# B12. Take the panel signs as given and enforce integrality.
h = sp.integrate(sp.Rational(3, 4), (t, 4, 8))
results["B12"] = [h, *(M([2, -1])*h), sp.solveset(2*x-1, x, domain=sp.S.Integers)]

print(json.dumps({k: list(map(str, v)) for k, v in results.items()}, indent=2))
