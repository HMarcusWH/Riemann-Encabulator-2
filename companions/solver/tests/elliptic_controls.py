"""Optional #56 controls, outside the height-six chart.

Execute only against a trusted pinned checkout. The research scripts supply
their own raw order-15 words. RE2 solves the resulting rational equations.
"""
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REVISION = "d155398c7563dec22581098e3346fc12f9fbb527"


def check_column_family(cli, cols, target, wanted):
    from check_solver import check
    # Keep one representative per equal augmented row during construction.
    # A supported obstruction extends by zero. A solution must work again
    # on every original ordered label (including exterior rows).
    keys = sorted(set(target).union(*cols))
    rows = [tuple(c.get(k, 0) for c in cols) + (target.get(k, 0),) for k in keys]
    basis = sorted(set(rows))

    def terms(j):
        return [[f"r{i}", str(row[j])] for i, row in enumerate(basis) if row[j]]

    request = json.loads((HERE.parent / "examples" / "request.json").read_text())
    goal = request["goal"]
    goal["variables"] = [f"c{j}" for j in range(len(cols))]
    goal["blocks"] = [dict(id="odd", columns=[terms(j) for j in range(len(cols))], target=terms(-1))]
    request["limits"]["construct_work"] = 10000000
    with TemporaryDirectory() as work:
        path = Path(work) / "request.json"
        path.write_text(json.dumps(request))
        answer = json.loads(subprocess.check_output([cli, "solve", "--request", path], timeout=120))
    assert answer["status"] == "checked", answer["status"]
    conclusion, _ = check(goal, answer["evidence"], 1024)
    assert conclusion["member"] is wanted
    if wanted:
        vector = answer["evidence"]["leaf"]["certificate"]["solution"]
        x = {i: Fraction(t) for i, t in vector}
        assert all(sum(row[i]*c for i, c in x.items()) == row[-1] for row in rows)
    return len(keys)


def main(bs, cli):
    if not __debug__:
        raise ValueError("assertions required")
    if subprocess.check_output(["git", "-C", bs, "rev-parse", "HEAD"], text=True).strip() != REVISION:
        raise ValueError("expected BS #56")
    if subprocess.check_output(["git", "-C", bs, "status", "--porcelain"]):
        raise ValueError("use a clean checkout")
    sys.path.insert(0, str(bs / "roadmap"))
    sys.path.insert(0, str(HERE.parents[2] / "verification"))
    import odd_star as odd
    import trace_fibres

    assert odd.check(full=True)[-1] == (1800, 360, 21)
    pool = odd.rt.POOL
    incoming = odd.sk.marks({pool: 1}, 2, 6)
    cols = [odd.mixed_column(k) for k in incoming]
    cycle = {odd.omit(pool, i): odd.sign(pool, i) for i in pool}
    v = odd.sk.d(odd.sk.marks(cycle, 2, 6))
    target = odd.project(v)
    assert check_column_family(cli, cols, target, True) == 2160
    check_column_family(cli, cols[1:], target, False)
    check_column_family(cli, cols, odd.project(v, 1), False)
    print("Odd star passed on 1800 target and 360 exterior rows, 21 columns, two negative controls", flush=True)
    assert trace_fibres.check()[-3:] == (506, 506, 2)
    print("Trace fibres passed with 506 of 506 covered and abstract defect 2")


if __name__ == "__main__":
    main(*(Path(t).resolve() for t in sys.argv[1:]))
