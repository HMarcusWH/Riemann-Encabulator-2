"""SymPy checks the algebra in two Alpha 12 examples and one proposed B07 join.
The theorem that connects a support question to the two-state cycle is given in README.md.
No RE2 input or output is loaded.
"""
import json
from sympy import Matrix, diag, symbols, eye, integrate, Eq, And
from sympy.matrices.normalforms import smith_normal_form
from sympy.polys.domains import ZZ
if not __debug__:raise RuntimeError('Assertions required')
a,b,t=symbols('a b t',integer=True)
T=Matrix([[0,b],[a,0]])
assert T*T==a*b*eye(2)
# For an edge n -> 2n+1 the jth successor is 2**j*(n+1)-1.
# Zeroing the cycle truncates the impulse response. See README for the unbounded-index argument.
direct_sum=Eq((T*T)[0,0],0)
energy=integrate(a**2,(t,1,2))
points=[(0,7),(1,0),(2,0),(1,1)]
both=And(direct_sum,energy<=1)
meets=[bool(both.subs({a:i,b:j})) for i,j in points]
assert meets==[True,True,False,False]
D=Matrix([[1,1],[1,3]])
left=Matrix([[1,0],[-1,1]])
right=left.T
assert abs(left.det())==abs(right.det())==1
normal=smith_normal_form(D,domain=ZZ)
assert left*D*right==normal==diag(1,2)
witness=left[1,:]
assert all(i%2==0 for i in witness*D)
member={}
for i in [1,2]:
    y=Matrix([0,i])
    r=D.inv()*y
    assert (witness*y)[0]%2==int(not all(z.is_integer for z in r))
    member[str(i)]=dict(solution=list(map(str,r)),integral=all(z.is_integer for z in r))
print(json.dumps(dict(support_condition=str(direct_sum),energy=str(energy),points=points,
    joint_decisions=meets,smith_diagonal=[int(i) for i in normal.diagonal()],rhs_0_i=member),indent=2))
