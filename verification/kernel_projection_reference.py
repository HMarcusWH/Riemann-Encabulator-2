"""Evaluate the two representations on generators over the rationals."""
from fractions import Fraction
from pathlib import Path


def require(value):
    if not value:
        raise ArithmeticError("incorrect kernel projection reference")


def main():
    path=Path(__file__).resolve().parents[1]/"tests/fixtures/kernel-projection.tsv"
    case,values,answer=path.read_text().strip().split("\t")
    require(case=="REF-SOLVER-KERNEL-PROJECTION")
    (a,b),(p,q,r,s),(u,v)=[list(map(Fraction,m.split(","))) for m in values.split(";")]
    for x,y in ((1,0),(0,1),(b,-a)):
        h,k=p*x+q*y,r*x+s*y
        require(a*h+b*k==0)
        require((h+u*(a*x+b*y),k+v*(a*x+b*y))==(x,y))
        if a*x+b*y==0:
            require((h,k)==(x,y))
    require(answer=="true")
    print(f"REFERENCE_CASE {case}: PASS")


if __name__=="__main__":
    main()
