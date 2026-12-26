"""Optional AF4 cross-replay on a trusted local BS Git repository.

Requires python-flint. Reads three pinned blobs without changing the research
checkout or relying on its active revision. Ordinary RE2 tests stay offline.
"""

import subprocess
import sys
import tempfile
import time
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cube12 as cube

PIN = "70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc"
HASHES = {
    "w3_cube.py": "194d9e3c63d43dd3b3ee72bcfe09aca0c5d09e2f945cb64ec24fd9ad31135078",
    "w3_elliptic.py": "e655bba380c344f15f713cb4c50d192c5e5025d39ff4b63961dc00166ec122c3",
    "encabulator.py": "f6d4382554b7b39e986c95e8edbe6f1c7a45b59539c9f87e1725a0e5d26190bc",
}


def compare(repo, full):
    if not __debug__:
        raise RuntimeError("The pinned BS oracle needs assertions enabled")
    need = cube.ref.need
    with tempfile.TemporaryDirectory() as folder:
        for name, expected in HASHES.items():
            raw = subprocess.check_output(
                ["git", "-C", repo, "show", f"{PIN}:roadmap/{name}"]
            )
            need(sha256(raw).hexdigest() == expected, "source mismatch")
            (Path(folder) / name).write_bytes(raw)
        sys.path.insert(0, folder)
        try:
            import w3_elliptic as e
        finally:
            sys.path.pop(0)
    A = cube.ref.Group(e.ZERO, lambda x, y: x + y, lambda x: -x)
    P = e.Poly
    points = [None] + [
        (P([x]), P([y])) for x, y in [(0, 0), (1, 0), (0, 1), (2, 3), (5, -2), (2, 0)]
    ]
    points.append((P([1, 1]), P([3, -1])))
    points[5], points[7] = points[7], points[5]
    det = e.determinants(points)
    begin = time.perf_counter()
    table = cube.compile_rule()
    print("compile_seconds", time.perf_counter() - begin, flush=True)
    rule = cube.rule()
    original = e.correct
    lift = e.lift
    elapsed = {}
    supports, widths, sizes = [], [], []

    def timed(name, build):
        def correction(p, o, z, zero, weights):
            start = time.perf_counter()
            key = (p, o, z)
            if build is None:
                edges, m = original(p, o, z, zero, weights)
            else:
                edges = {k: Fraction(c, 4) for k, c in build(key).items()}
                m = e.odd(cube.ref.odd_moment(A, key).items())
            elapsed[name] += time.perf_counter() - start
            supports.append(len(edges))
            widths.extend(
                max(w.numerator.bit_length(), w.denominator.bit_length())
                for w in edges.values()
            )
            sizes.append(sum(len(str(w)) for w in edges.values()))
            return edges, m

        return correction

    try:
        for name, build in [
            ("cube12-v1", None),
            ("cube12-compiled-v1", lambda key: cube.column4(A, key, table)),
            ("direct16-v1", lambda key: cube.ref.column4(A, key)),
        ]:
            elapsed[name] = 0.0
            supports.clear()
            widths.clear()
            sizes.clear()
            e.correct = timed(name, build)
            # Repeated faces must agree with their own determinant-derived
            # boundary moments, including all zero-moment faces.
            cached = lru_cache(None)(lambda face: lift(det, face, rule))
            e.lift = lambda _, face, __, cached=cached: cached(face)
            started = time.perf_counter()
            count, omissions = 0, 0
            for six in combinations(range(len(points) if full else 6), 6):
                terms, rejected = e.evaluate(det, six, rule)
                if count == 0:
                    if build is None:
                        need(terms == [6, 899, 2001], "pinned six-face support changed")
                    need(rejected == 6, "missed nonzero deletion")
                    print(name, terms, flush=True)
                count += 1
                omissions += rejected
            need(cached.cache_info().currsize == (56 if full else 6), "missing face")
            need(
                (count, omissions) == ((28, 156) if full else (1, 6)),
                "unexpected omission count",
            )
            print(
                name,
                count,
                omissions,
                "construction_seconds",
                elapsed[name],
                "nontrivial_faces",
                len(supports),
                "mean_specialization_seconds",
                elapsed[name] / len(supports),
                "raw_slots_bound",
                len(supports)
                * {"cube12-v1": 216, "cube12-compiled-v1": 148, "direct16-v1": 208}[
                    name
                ],
                "collected",
                sum(supports),
                "max_coefficient_bits",
                max(widths),
                "coefficient_bytes",
                sum(sizes),
                "total_seconds",
                time.perf_counter() - started,
                flush=True,
            )
    finally:
        e.correct = original
        e.lift = lift


if __name__ == "__main__":
    compare(sys.argv[1], "--full" in sys.argv[2:])
