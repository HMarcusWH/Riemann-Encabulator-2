"""Cross-check the Rust causal solver and prefixes against exact integral oracles.

Run with the path to encabulator-solver. No optional Python dependencies.
"""
from collections import Counter
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SPEC = spec_from_file_location("check_ic", ROOT / "verification/check_ic.py")
review = module_from_spec(SPEC)
SPEC.loader.exec_module(review)


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def problem(cells, bands, assembly="completion", objective="strong"):
    return dict(kind="causal_complex", objective=objective, assembly=assembly, cells=cells,
                bands=[[[str(t) for t in row] for row in m] for m in bands])


def compare_prefix(q, r, k):
    """Test convolution, independently of cofactors or determinants.

    Both pivot inverses, both chain maps, and both formulas for S must
    agree on unit input impulses. By shift equivariance the same identities
    follow for every input modulo z^k.
    """
    p, x, y = map(sum, zip(*q["cells"]))
    require(set(r) == {"inverse", "inclusion_correction", "projection_correction", "reduced"},
            "unexpected prefix key")
    blocks = {}
    for key, rows, cols in (("inverse", p, p), ("inclusion_correction", p, x),
                            ("projection_correction", y, p), ("reduced", y, x)):
        require(len(r[key]) == k, "wrong coefficient count")
        blocks[key] = [review.matrix(b, rows, cols, 4096) for b in r[key]]
    bands = [review.matrix(b, p+y, p+x, 64) for b in q["bands"]]
    inv, inc = blocks["inverse"], blocks["inclusion_correction"]
    proj, reduced = blocks["projection_correction"], blocks["reduced"]
    for n in range(k):
        indices = range(min(n+1, len(bands)))
        for i in range(p):
            for j in range(p):
                lhs = sum(bands[t][i][l]*inv[n-t][l][j] for t in indices for l in range(p))
                rhs = sum(inv[n-t][i][l]*bands[t][l][j] for t in indices for l in range(p))
                require(lhs == rhs == int(n == 0 and i == j), "inverse identity")
            for j in range(x):
                top = bands[n][i][p+j] if n < len(bands) else 0
                top += sum(bands[t][i][l]*inc[n-t][l][j] for t in indices for l in range(p))
                require(top == 0, "A times inclusion correction plus B")
        for i in range(y):
            for j in range(p):
                bot = bands[n][p+i][j] if n < len(bands) else 0
                bot += sum(proj[n-t][i][l]*bands[t][l][j] for t in indices for l in range(p))
                require(bot == 0, "projection correction times A plus C")
            for j in range(x):
                f = bands[n][p+i][p+j] if n < len(bands) else 0
                via_i = sum(bands[t][p+i][l]*inc[n-t][l][j] for t in indices for l in range(p))
                via_p = sum(proj[n-t][i][l]*bands[t][l][p+j] for t in indices for l in range(p))
                require(f+via_i == f+via_p == reduced[n][i][j], "Schur identity")


def run(cli, folder):
    counts, grid = Counter(), Counter()

    def invoke(verb, data, invalid=False):
        path = folder / "request.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        answer = subprocess.run([cli, "integral-" + verb, "--request", path],
                                cwd=folder, capture_output=True, timeout=30)
        require(b"panicked" not in answer.stderr and answer.returncode >= 0, "solver crashed")
        require((answer.returncode != 0) == invalid, (verb, data, answer.stderr[:200]))
        if invalid:
            counts["refusals"] += 1
            return
        return json.loads(answer.stdout)

    def solve(s):
        cert = invoke("solve", s)
        require(review.check(s, cert) == cert["conclusion"], "certificate replay")
        counts["solves"] += 1
        return cert

    def prefix(s, k, invalid=False):
        value = invoke("prefix", dict(subject=s, levels=k), invalid)
        if not invalid:
            compare_prefix(s, value, k)
            counts["prefixes"] += 1
        return value

    def refuse(s, proof):
        try:
            review.check(s, proof)
        except ValueError:
            counts["mutations"] += 1
            return
        raise AssertionError("independent checker accepted a changed certificate")

    # 81 proposed reductions with analytic oracle S=1−bc/(1+uz).
    # If u and bc are both nonzero, every positive lag survives.
    for assembly, u, b, c in product(("direct_sum", "product", "completion"),
                                     (-1, 0, 1), (-1, 0, 1), (-1, 0, 1)):
        q = problem([[1, 1, 1]], [[[1, b], [c, 1]], [[u, 0], [0, 0]]], assembly)
        claim = solve(q)["conclusion"]
        if assembly == "direct_sum" and u:
            outcome = "infinite_inverse"
            require(not claim["compression"], "sum cannot support a geometric series")
            require(claim["status"] == "unknown", "failure of one pivot leaves convergence open")
        elif u*b*c:
            outcome = "unknown"
            require(claim["compression"] and claim["convergence"] is None, "nonmonomial tail")
        elif assembly == "direct_sum" and abs(1-b*c) != 1:
            outcome = "incomplete_target"
            require(claim["compression"] and not claim["convergence"]["complete"], "surviving tail")
            require(claim["status"] == "obstructed", "incomplete target")
        else:
            outcome = "certified"
            require(claim["convergence"]["strong"], "complete target")
        require((claim["obstruction"] or claim["status"]) == outcome, (q, claim))
        grid[outcome] += 1
    require(grid == dict(certified=43, unknown=16, infinite_inverse=18, incomplete_target=4), grid)

    # A noncommuting two-lag pivot, det A(0) = −1, with unequal phase ranks.
    q = problem([[1, 0, 1], [1, 1, 1]], [
        [[1, 2, 3], [1, 1, 1], [2, 0, 4], [1, 3, 4]],
        [[0, 1, -1], [1, 0, 2], [0, 1, 2], [0, 1, 3]],
        [[0, 1, 0], [0, 0, 1], [3, 0, 1], [0, 1, -2]],
    ])
    cert = solve(q)
    require(cert["conclusion"]["status"] == "unknown", "unsupported strong claim")
    control = dict(q, objective="compression")
    require(solve(control)["conclusion"]["status"] == "certified", "supported compression")
    refuse(control, cert)
    for k in ("det", "adj", "numerator"):
        bad = deepcopy(cert)
        seq = bad["witness"][k]
        if k == "det":
            seq[-1] = str(int(seq[-1])+1)
        else:
            seq[-1][0][0] = str(int(seq[-1][0][0])+1)
        refuse(q, bad)
    longest = prefix(q, 64)
    for k in (1, 3, 13, 63):
        require(prefix(q, k) == {key: v[:k] for key, v in longest.items()}, "prefix incompatibility")

    # A = B = 1−z, C=1, F=1+2z. The residual is 2z. The first target
    # coordinate is free. A unit in the second coordinate is not in the
    # image, since the first desired coordinate fixes the pivot difference
    # and every remaining residual value must be even.
    q = problem([[1, 1, 1]], [[[1, 1], [1, 1]], [[-1, -1], [0, 2]]])
    cert = solve(q)
    target = cert["conclusion"]["convergence"]
    require(target["delay"] == 1 and target["head_free"] == 1 and target["torsion"] == ["2"],
            "head and repeated torsion")
    r = prefix(q, 64)
    require(r["reduced"] == [[["0"]], [["2"]]] + [[["0"]]]*62, "image obstruction")
    require(r["inverse"] == [[["1"]]]*64, "geometric inverse")
    # Project (e₀, e₀+(1+t)e₁+e₂+...) to t e₁ in the residual target.
    # For even t, adding h(e₀) and i(t/2 e₀) gives a lift in the original
    # coordinates. For odd t, the parity of the second layer separates.
    for t in range(-4, 5):
        y = [1+t if n == 1 else 1 for n in range(64)]
        reduced = [z+int(c[0][0]) for z, c in zip(y, r["projection_correction"])]
        require(reduced == [0, t]+[0]*62, "residual projection")
        if t % 2:
            require(reduced[1] % int(r["reduced"][1][0][0]) == 1, "separator")
        else:
            x = [t//2]+[0]*63
            a = [int(h[0][0])+int(c[0][0])*x[0]
                 for h, c in zip(r["inverse"], r["inclusion_correction"])]
            src = [u+v for u, v in zip(a, x)]
            require([u-v for u, v in zip(src, [0]+src)] == [1]+[0]*63, "pivot lift")
            require([u+2*v for u, v in zip(src, [0]+x)] == y, "original lift")
    refuse(dict(q, assembly="direct_sum"), cert)
    inverse = solve(dict(q, assembly="direct_sum", objective="compression"))["conclusion"]
    require(inverse["status"] == "obstructed" and inverse["obstruction"] == "infinite_inverse",
            "finite support pivot obstruction")
    for key, value in (("head_free", 0), ("complete", 1), ("torsion", []), ("w_zero", False)):
        bad = deepcopy(cert)
        bad["conclusion"]["convergence"][key] = value
        refuse(q, bad)

    # A lag-30 correction is invisible in all quotients through level 30.
    bands = [[[0]*7 for _ in range(7)] for _ in range(7)]
    for i in range(6):
        bands[0][i][i] = 1
        if i < 5:
            bands[6][i][i+1] = -1
    bands[0][5][6] = bands[0][6][0] = 1
    q = problem([[6, 1, 1]], bands, "direct_sum")
    cert = solve(q)
    target = cert["conclusion"]["convergence"]
    require(target["delay"] == 30 and target["strong"] and target["head_free"] == 30,
            "polynomial inverse with a finite target")
    require(prefix(q, 31)["reduced"][30] == [["-1"]], "late effect")
    late = deepcopy(cert)
    late["witness"]["numerator"][30] = [["1"]]
    refuse(q, late)

    for x, y in ((0, 0), (1, 0), (0, 1), (2, 3)):
        m = [[0]*(x+1) for _ in range(y+1)]
        m[0][0] = 1
        q = problem([[1, x, y]], [m])
        target = solve(q)["conclusion"]["convergence"]
        require((target["kernel_free"], target["cokernel_free"]) == (x, y), "empty residual shape")
        prefix(q, 3)

    q = problem([[1, 1, 1]], [[[2, 3], [4, 5]]])
    nonunit = solve(q)["conclusion"]
    require(nonunit["obstruction"] == "pivot_at_zero" and nonunit["status"] == "unknown",
            "nonunit pivot gives no convergence verdict")
    require(solve(dict(q, objective="compression"))["conclusion"]["status"] == "obstructed",
            "nonunit pivot obstruction")
    prefix(q, 5, invalid=True)
    for v in ("-0", "7.0", "1_0", str(2**64), True, 2):
        bad = deepcopy(q)
        bad["bands"][0][0][0] = v
        invoke("solve", bad, invalid=True)
        try:
            review.read_causal(bad)
        except ValueError:
            continue
        raise AssertionError("malformed coefficient accepted")
    auto = dict(q, cells=[[0, 2, 2]])
    require(solve(auto)["conclusion"]["status"] == "unknown", "no eligible coordinate")
    auto["bands"] = [[["2", "3"], ["4", "1"]], [["3", "0"], ["1", "0"]]]
    cert = solve(auto)
    require(cert["conclusion"]["selected"] == [1, 1], "automatic pivot")
    bad = deepcopy(cert)
    bad["witness"]["selected"] = [0, 0]
    refuse(auto, bad)
    r = invoke("prefix", {"subject": auto, "levels": 6})
    require(r.pop("selected") == [1, 1], "prefix pivot")
    compare_prefix(problem([[1, 1, 1]], [[[1, 4], [3, 2]], [[0, 1], [0, 3]]]), r, 6)
    counts["prefixes"] += 1
    for levels in (0, 65, True):
        prefix(auto, levels, invalid=True)
    # I + u 1^T with sum(u)=0, every u_i a nonzero multiple of 3.
    # All proper principal minors have det=1+sum(u_S) != +/-1.
    # Nonprincipal minors vanish or equal a signed entry of u.
    for n in (7, 16, 20):
        block=[[int(i==j)+(3 if i<n-1 else -3*(n-1)) for j in range(n)] for i in range(n)]
        for sign in (1, -1):
            d=[block[0],*block[1:]]
            d[0]=[sign*k for k in d[0]]
            q=problem([[n,0,0]], [d])
            proof=solve(q)
            require(proof["witness"]["det"]==[str(sign)], "large unit")
            prefix(q,2)
            altered=deepcopy(proof)
            altered["witness"]["adj"][0][0][0]="123"
            refuse(q,altered)
            if n==7:
                auto=solve(problem([[0,n,n]], [d]))
                require(auto["witness"]["selected"]==dict(rows=list(range(n)),columns=list(range(n))),"rank seven")
        block[0]=[2*k for k in block[0]]
        require(not solve(problem([[n,0,0]],[block]))["conclusion"]["compression"],"nonunit")
    # Guide boundary cases. A trailing zero band still consumes the work budget.
    for p, bands, bits, accepted in ((42, 1, 1, True), (42, 2, 1, False), (43, 1, 1, False),
                                     (16, 7, 1, True), (17, 7, 1, False),
                                     (42, 1, 41, True), (42, 1, 42, False)):
        matrix = [[int(i == j) for j in range(p)] for i in range(p)]
        if bits > 1:
            matrix[0][-1] = 2 ** (bits - 1)
        zeros = [[0] * p for _ in range(p)]
        q = problem([[p, 0, 0]], [matrix] + [zeros] * (bands - 1))
        if accepted:
            require(solve(q)["witness"]["det"] == ["1"], "boundary determinant")
        else:
            invoke("solve", q, invalid=True)
    print("Causal grid", dict(grid))
    print("Causal CLI", dict(counts))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
