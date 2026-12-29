"""Independent arbitrary-precision checks for the shared exact fixtures.

Uses only the Python standard library. Checks stay active under python -O.
"""
from fractions import Fraction
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ArithmeticError(message)


root = Path(__file__).resolve().parents[1]
path = root / "tests" / "fixtures" / "weighted_gram.tsv"
count = 0
for line in path.read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    values = [Fraction(int(field)) for field in line.split()]
    require(len(values) == 10, "fixture shape")
    w, a, b = values[:2], values[2:4], values[4:6]
    aa = sum(wi * ai * ai for wi, ai in zip(w, a))
    ab = sum(wi * ai * bi for wi, ai, bi in zip(w, a, b))
    bb = sum(wi * bi * bi for wi, bi in zip(w, b))
    det = aa * bb - ab * ab
    require([aa, ab, bb, det] == values[6:], "Gram fixture mismatch")
    count += 1
require(count == 3, "fixture count changed")
# Independent calculation for the example's exact shifted-factor residual.
A = [[5, 2], [2, 5]]
R = [[1, 1], [1, 1]]
tau = 3
fro_sq = sum(
    (A[i][j] - tau * (i == j) - sum(x*y for x, y in zip(R[i], R[j])))**2
    for i in range(2) for j in range(2)
)
require(fro_sq == 0 and fro_sq < tau**2, "positive-factor fixture")
require((0 - 1)**2 == 1**2, "strict inequality boundary")
print(f"PASS: {count} shared Gram fixtures and exact certificate examples")

# Independent exact fractional arithmetic fixtures for the 0.2 extension.
rational_count = 0
for line in (root / "tests" / "fixtures" / "rational.tsv").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    v = [int(field) for field in line.split()]
    require(len(v) == 12, "rational fixture shape")
    a, b = Fraction(*v[:2]), Fraction(*v[2:4])
    got = [a+b, a-b, a*b, a/b]
    expected = [part for value in got for part in (value.numerator, value.denominator)]
    require(expected == v[4:], "rational fixture mismatch or noncanonical form")
    rational_count += 1
require(rational_count == 6, "rational fixture count changed")
a = (Fraction(-1, 2), Fraction(2, 3))
b = (Fraction(1, 4), Fraction(3, 2))
products = [x*y for x in a for y in b]
quotients = [x/y for x in a for y in b]
require((min(products), max(products)) == (Fraction(-3, 4), Fraction(1)), "interval multiplication")
require((min(quotients), max(quotients)) == (Fraction(-2), Fraction(8, 3)), "interval division")
print(f"PASS: {rational_count} shared rational fixtures and interval endpoints")

# Operation-level shared exact cases; independent bounded representation model.
from foundation_reference import run as run_foundation_reference

run_foundation_reference(root)

# v0.3 extends the fixture inventory; the v0.2 checks above remain mandatory.
from algebra_reference import run as run_algebra_reference

run_algebra_reference(root)

# v0.4 extends the reference inventory without replacing earlier checks.
from certificate_reference import run as run_certificate_reference

run_certificate_reference(root)

# v0.5 retains all earlier exact cases and adds ordinary polynomial cases.
from polynomial_reference import run as run_polynomial_reference

run_polynomial_reference(root)

# v0.6 retains all earlier exact cases and adds ordinary block identities.
from block_reference import run as run_block_reference

run_block_reference(root)

# v0.7 retains all earlier exact cases and adds finite tree identities.
from tree_reference import run as run_tree_reference

run_tree_reference(root)

# v0.9 supplementary fixed benchmark correctness cases, not registry replacements.
from benchmark_reference import run as run_benchmark_reference

run_benchmark_reference(root)


# Production finite-polynomial contracts supplement the inherited inventory.
from p19_reference import run as run_p19_reference

run_p19_reference(root)

from p20a_production_reference import run as run_p20a_production_reference

run_p20a_production_reference()

from p20b_reference import run as run_p20b_reference

run_p20b_reference(root)

from p23c_reference import run as run_p23c_reference

run_p23c_reference()

from x16_reference import run as run_x16_reference

run_x16_reference()

from x04_reference import run as run_x04_reference

run_x04_reference(root)

from x19_reference import run as run_x19_reference

run_x19_reference(root)

from p22c_reference import run as run_p22c_reference
from p22_reference import run as run_p22_reference
from x18_reference import run as run_x18_reference

run_p22c_reference()
run_p22_reference()
run_x18_reference()

from x03_reference import run as run_x03_reference

run_x03_reference()

from x17_reference import run as run_x17_reference

run_x17_reference()

from s03_reference import run as run_s03_reference

run_s03_reference(root)

from x02_reference import run as run_x02_reference
from x05_reference import run as run_x05_reference

run_x02_reference()
run_x05_reference(root)

from x09_reference import run as run_x09_reference

run_x09_reference(root)

from x10_x11_reference import run as run_x10_x11_reference

run_x10_x11_reference()

from x06_reference import run as run_x06_reference

run_x06_reference()

from s04_reference import run as run_s04_reference
from x14_reference import run as run_x14_reference

run_s04_reference()
run_x14_reference()

from s07_reference import run as run_s07_reference

run_s07_reference(root)

from s01_reference import run as run_s01_reference

run_s01_reference(root)

from x07_reference import run as run_x07_reference

run_x07_reference()

from s02_reference import run as run_s02_reference
from s09_reference import run as run_s09_reference

run_s02_reference()
run_s09_reference()

from s08_reference import run as run_s08_reference

run_s08_reference(root)

from p16b2_production_reference import run as run_p16b2_production_reference

run_p16b2_production_reference()

from p17_x01_scope_reference import run as run_p17_x01_scope_reference
from p18_production_reference import run as run_p18_production_reference

run_p17_x01_scope_reference()
run_p18_production_reference(root)
from p21_reference import run as run_p21_reference

run_p21_reference()

from s06_reference import run as run_s06_reference

run_s06_reference(root)

from p23b_reference import run as run_p23b_reference

run_p23b_reference(root)

from x20_s05_reference import run as run_x20_s05_reference

run_x20_s05_reference(root)

from x15_reference import run as run_x15_reference

run_x15_reference(root)

from p23a_reference import run as run_p23a_reference

run_p23a_reference(root)

from x12_characteristic_reference import run as run_x12_characteristic_reference

run_x12_characteristic_reference()

from x12_sparse_frequency_reference import run as run_x12_sparse_frequency_reference

run_x12_sparse_frequency_reference(root)

from x13_reference import run as run_x13_reference

run_x13_reference(root)

from x08_reference import run as run_x08_reference

run_x08_reference(root)

from graded_reference import run as run_graded_reference

run_graded_reference(root)

from kernel_projection_reference import main as run_kernel_projection_reference

run_kernel_projection_reference()
