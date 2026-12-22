"""Store python-flint replies for the dependency-free replay in CI.

    ENCABULATOR_SOURCE=. python -IB qa/integration/polynomial/export.py qa/integration/polynomial/replies.json
"""
import json, os, sys
os.environ["ENCABULATOR_POLYNOMIAL_PROPOSER"] = "flint"
from encabulator_mcp import algebra as A
calls = [
    ("polynomial_factor", A.EXAMPLES["polynomial_factor"]),
    ("polynomial_factor", {"polynomial": "(1-a)*(1-b)*t*((t-a)*(t-b))^2*(t^2+a*b+1)", "variables": ["t", "a", "b"]}),
    ("polynomial_factor", {"polynomial": "(t-a)^2*(t+b)^3*(t^2-a)", "mode": "squarefree"}),
    ("polynomial_factor", {"polynomial": "x^6 + x^5*y - 3*x^2*y^3 + 7*y^4 - 2"}),
    ("polynomial_gcd", A.EXAMPLES["polynomial_gcd"]),
    ("polynomial_resultant", A.EXAMPLES["polynomial_resultant"]),
    ("polynomial_resultant", {"f": "t^5 - 3*a*t^2 + b*t - 1", "variable": "t"}),
    ("parametric_solve", A.EXAMPLES["parametric_solve"]),
    ("parametric_solve", {"matrix": [["1", "a"], ["1", "a"]], "rhs": ["1", "2"]}),
]
replies = []
for name, args in calls:
    r = getattr(A, name)(**args)
    r.pop("checked"); r.pop("verified", None); r.pop("proposer", None)
    replies.append(r)
doc = {"format": "riemann-encabulator/polynomial-replies-v1",
       "note": "Replies proposed by python-flint 0.9.0 and replayed by verification/check_polynomial.py alone.",
       "replies": replies}
open(sys.argv[1], "w").write(json.dumps(doc, indent=1) + "\n")
