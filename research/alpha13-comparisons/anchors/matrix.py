"""Same synthetic input as the kit, no RE2 code. SciPy floating FFT and FLINT real-ball convolution."""
import flint,numpy as np,scipy,json
from flint import arb,arb_poly
from scipy.linalg import matmul_toeplitz
if not __debug__:raise RuntimeError('Assertions required')
flint.ctx.prec=176
def test(n):
    k=n//2
    xs=list(range(-k,k+1))
    v=[(37*i*i+17*i+1)%101-50 for i in xs]
    psi=[i**3+3*i for i in xs]
    d=[3*i*i+4 for i in xs]
    # The closed form is an independent integer row oracle only for this polynomial source.
    # Off diagonal M_ij = i^2 + i*j + j^2 + 3. Add identity.
    b=sum(v)
    c=sum(i*z for i,z in zip(xs,v))
    e=sum(i*i*z for i,z in zip(xs,v))
    exact=[(i*i+3)*b + i*c + e + z for i,z in zip(xs,v)]
    if n==257:
        assert all(sum((i*i+i*j+j*j+3+int(i==j))*a for j,a in zip(xs,v))==entry for i,entry in zip(xs,exact))
    # Two structured actions in a batched FFT. Inspect the error against exact integers.
    h=np.r_[0.,1./np.arange(1,n)]
    pv=[p*z for p,z in zip(psi,v)]
    fft=matmul_toeplitz((h,-h),np.array([v,pv],dtype=float).T,workers=1)
    estimate=np.array(d)*np.array(v) + np.array(psi)*fft[:,0] - fft[:,1]
    assert max(map(abs,exact)) < 2**53
    err=abs(estimate-np.array(exact,dtype=float))
    # Direct ball coefficients, no explicit dyadic rounding recipe.
    kern=arb_poly([arb(1)/j if j else arb(0) for j in range(1-n,n)])
    r=kern*arb_poly(v)
    s=kern*arb_poly(pv)
    cells=0
    reverse=0
    for j,want in enumerate(exact):
        diag=d[j]*v[j]
        off=psi[j]*r[n-1+j]-s[n-1+j]
        y=diag+off
        assert y.contains(want) and y.unique_fmpz()==want
        cells+=1
        reverse+=not (diag-off).contains(want)
    assert reverse>0
    return dict(n=n,flint_enclosures=cells,reversed_kernel_mismatches=reverse,
        scipy_max_abs_error=float(err.max()),scipy_nearest_integer_disagreements=int((np.rint(estimate)!=np.array(exact)).sum()))
print(json.dumps(dict(scipy=scipy.__version__,numpy=np.__version__,flint=flint.__version__,
    bits=flint.ctx.prec,cases=[test(n) for n in (257,1025,4097,34423)]),indent=2))
