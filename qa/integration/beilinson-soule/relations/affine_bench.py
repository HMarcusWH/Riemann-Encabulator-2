"""Reproducible AF2 apartment measurements on POSIX. No timing thresholds.

CLI timings include parsing, checking and export. The graph and histogram
timings isolate the Python reference operations, outside the native command.
RSS is the cumulative high-water mark for child processes in platform units.
"""

import json
import os
import resource
import subprocess
import sys
import tempfile
from collections import deque
from fractions import Fraction
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "verification"))
import check_linear as linear
from test_affine_support import panels


def proposal(a, b):
    edges = [[] for _ in range(a.columns)]
    for row, y in zip(a.by_row, b, strict=True):
        (i, u), (j, v) = row
        linear.require(u == v and abs(u) == 1, "invalid panel")
        edges[i].append((j, u * y))
        edges[j].append((i, u * y))
    q, values, parity = deque([0]), {0: Fraction(0)}, {0: 1}
    while q:
        i = q.popleft()
        for j, y in edges[i]:
            if j not in values:
                q.append(j)
                values[j] = y - values[i]
                parity[j] = -parity[i]
            else:
                linear.require(
                    values[i] + values[j] == y and parity[j] == -parity[i],
                    "incompatible edge",
                )
    return [values[j] for j in range(a.columns)], [
        Fraction(parity[j]) for j in range(a.columns)
    ]


def benchmark(n):
    stats = {"n": n}

    def timed(label, f, *args):
        start = perf_counter()
        result = f(*args)
        stats[label + "_seconds"] = round(perf_counter() - start, 6)
        return result

    J, signs = timed("panels", panels, n)
    a = linear.Matrix(J)
    rhs = list(map(str, a.apply([i * s for i, s in enumerate(signs)])))
    x, e = timed("proposal", proposal, a, list(map(Fraction, rhs)))
    lower = timed("histogram", linear.arrangement_bound, x, [e], "histogram")
    linear.require(e == signs and lower == a.columns - 1, "wrong graph optimum")
    with tempfile.TemporaryDirectory() as td:
        j, b, cert, rank = (Path(td) / k for k in ("j", "b", "cert", "rank"))
        for path, data in ((j, J), (b, rhs)):
            path.write_text(json.dumps(data))
        exe = os.getenv("ENCABULATOR_LINEAR", "encabulator-linear")
        out = timed(
            "rank_cli", subprocess.check_output, [exe, "rank", j, "--out", rank]
        )
        linear.require(json.loads(out)["rank"] == lower, "rank differs")
        timed(
            "affine_cli",
            subprocess.check_output,
            [exe, "affine-support", j, b, "--out", cert],
        )
        evidence = json.loads(cert.read_bytes())
        replay = timed("replay", lambda: linear.check(evidence, matrix=J, rhs=rhs))
        linear.require(
            replay["status"] == "optimal" and replay["objective"] == lower,
            "bad optimum",
        )
        stats.update(
            rows=a.rows,
            columns=a.columns,
            optimum=lower,
            certificate_bytes=cert.stat().st_size,
            rank_bytes=rank.stat().st_size,
            child_maxrss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        )
        print(json.dumps(stats), flush=True)


if __name__ == "__main__":
    for n in range(3, 7):
        benchmark(n)
