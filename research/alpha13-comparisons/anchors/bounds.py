"""Independent determinant proof for the inequalities. See sympy/ for exact attainability."""
import sympy as s
import json
if not __debug__:raise RuntimeError('Assertions required')
m=[4,9,25,81,289,1089]
Y=s.Symbol('S',real=True)
# For a nonnegative measure on [0,5], dnu = dmu/(8-x) is nonnegative.
# u_j = integral x^j dnu. S = 8u_0 and m_j = 8u_j - u_{j+1}.
u=[Y/8]
for mk in m:u.append(8*u[-1]-mk)
# Quadratic forms integrate f(x)^2 and x(5-x) g(x)^2 against dnu, so both PSD.
G=s.Matrix(4,4,lambda i,j:u[i+j])
L=s.Matrix(3,3,lambda i,j:5*u[i+j+1]-u[i+j+2])
D,E=(s.factor(A.det(method='berkowitz')) for A in [G,L])
endpoints=s.reduce_inequalities([D>=0,E>=0],Y).as_set()
# These constraints are necessary. Sufficiency follows separately from the endpoint measures + mixtures.
assert isinstance(endpoints,s.Interval)
print(json.dumps(dict(sympy=s.__version__,gram=str(D),localizing=str(E),
            lower=str(endpoints.start),upper=str(endpoints.end),width=str(endpoints.measure)),indent=2))
