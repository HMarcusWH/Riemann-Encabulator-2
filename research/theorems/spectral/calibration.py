"""A posteriori finite band. Exact rational margins conditional on Filter sections 2-4."""
from fractions import Fraction as F

def require(x):
    if not x:
        raise ArithmeticError("calibration")
H=3*10**12
g=F(71,5)
g1=1+4/(1+g*g)
require(2/(1+g*g)>F(98,10000))
require(F(93,1000)/F(98,10000)<10 and F(22,100)/F(98,10000)<23)
# |lambda - conjugate(lambda)| / G1 = 4y/(5+y²), y in (14,14.2)
require(1-(56/(5+g*g))**2<F(97,100)**2)
require((1+F(4,325))/g1<F(997,1000)**2)
# exp(2/125) <= 125/123
require(F(125,123)*(1+F(4,H*H))/g1<F(999,1000)**2)
# For L>=20000 all terms are at most 1/(16L) after summation.
L=20000
r=F(999,1000)
require(33*r**L<1)
require(100*r**L*(16*L)<1)
require((L+1)*r<L)
# relative error <= rho^L + 2E + E²/2 < 100 r^L
require(1+2*33+F(33,2)<100)
require(H*H%125==0)
print("Verified fixed margins. n range",L*L,(H*H//125-2)**2-1)
