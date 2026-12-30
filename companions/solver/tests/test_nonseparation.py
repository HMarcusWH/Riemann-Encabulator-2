"""A stress family on Z[z]^3, at both fixed and automatic pivot ranks."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "discovery"))
import composition as api

v = api.v


def question(a,b,k,m,p):
    # A=1-az, B=(b,b+z), C=(1,b+z)^t, T=[[m,2m],[3m,6m+1]].
    # D = [[A,B],[CA,CB+z^k T]]. Subtract C times row 0 from rows 1 and 2.
    # A polynomial inverse of A exists precisely at a=0. det(T)=m.
    q = api.read(HERE.parent / "examples/composition/contracted_convergence.json")
    q["objective"].update(formal=False, required_rule=None)
    q["policy"]["allowed_operations"] += api.read(HERE/"alpha11/IF2-P.request.json")["policy"]["allowed_operations"]
    rows = [[[1,b,b],[1,b,b],[b,b*b,b*b]], [[-a,0,1],[-a,0,1],[1-a*b,b,2*b]],
            [[0,0,0],[0,0,0],[-a,0,1]]]+[[[0]*3 for _ in range(3)] for _ in range(max(k-2,0))]
    for i, block in enumerate(((m,2*m),(3*m,6*m+1))):
        for j, entry in enumerate(block):
            rows[k][i+1][j+1] += entry
    source = dict(assembly="direct_sum",kind="causal_complex",objective="strong",cells=[[p,3-p,3-p]],
                  bands=[[list(map(str,row)) for row in band] for band in rows])
    q["objects"]["problem"].update(source=source,target="colimit")
    return q


def reject(q,proof):
    try:
        v.check(q,proof)
    except ValueError:
        return
    raise AssertionError("altered class, projection or target")


def controls(q,proof):
    wrong = deepcopy(q)
    wrong["objects"]["problem"]["target"] = "limit"
    reject(wrong,proof)
    wrong = deepcopy(q)
    wrong["objects"]["problem"]["source"]["bands"][-1][2][2] = "0"
    reject(wrong,proof)
    nodes = proof["candidate"]["nodes"]
    witness = nodes[0]["evidence"]["witness"]
    n = 2
    if "nonseparation" in witness:
        for field in ("evaluation","functional","shift_factor","class","shear","pivot_unit"):
            edited = deepcopy(nodes[0]["evidence"])
            fact = edited["witness"]["nonseparation"]
            if field == "functional":
                fact[field][1] = str(Fraction(fact[field][1])+1)
            elif field == "shear":
                fact[field][0][0][0] = "0"
            elif field == "class":
                fact[field][1] = "1"
            else:
                fact[field] = "0"
            # Check arithmetic directly, without relying on an enclosing hash.
            try:
                v.load("check_ic").check(q["objects"]["problem"]["source"],edited,chosen=True)
            except ValueError:
                n += 1
            else:
                raise AssertionError(field)
    if "projection" in witness:
        for field in ("correction","residual"):
            edited = deepcopy(nodes[0]["evidence"])
            m = edited["witness"]["projection"][field][0][0]
            m[0] = str(1+int(m[0]))
            try:
                v.load("check_ic").check(q["objects"]["problem"]["source"],edited,chosen=True)
            except ValueError:
                n += 1
            else:
                raise AssertionError(field)
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    native = api.backend(args.solver.resolve(strict=True))
    counts = [Counter(), Counter()]
    data = []
    for a,b,k,m,p in product((0,1,2,-3,2147483647),(1,-2),(1,3,6),(1,2,5,2**60),(1,0)):
        q = question(a,b,k,m,p)
        ts = time.perf_counter()
        out = api.solve(q,native)
        elapsed = time.perf_counter()-ts
        assert out["status"] == "checked", (a,b,k,m,p,out["missing"])
        check = v.check(q,out["proof"])
        c = check["conclusion"]
        assert c["strong_convergence"] is check["objective_met"] is (a == 0 and m == 1)
        assert not check["formal"] and c["formal_scope"] == "computational"
        status = c.get("reason",c["status"])
        if a and m == 1:
            assert status == "nonseparated_target"
            assert "head_free" not in c and "torsion" not in c
        else:
            assert c["head_free"] == 2*k and c["torsion"] == ([] if m == 1 else [str(m)])
            assert status == ("certified" if m == 1 else "incomplete_target")
        counts[p][status] += 1
        refusals = controls(q,out["proof"])
        data.append(dict(id=len(data), request_sha256=v.digest(q), status=status, work=out["work"],
                         strategy=out["proof"]["candidate"]["strategy"], seconds=elapsed,
                         proof_sha256=check["proof_sha256"], mutations_refused=refusals))
    assert counts[0] == counts[1] == dict(certified=6,incomplete_target=90,nonseparated_target=24)
    if args.out:
        args.out.write_bytes(v.raw(data))
    print("automatic / given",counts, "rejections",sum(r["mutations_refused"] for r in data))


if __name__ == "__main__":
    main()
