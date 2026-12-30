"""Offline exact endpoint audit over every admissible reduced rational cutoff.

This exhaustive comparison checks the public finite arithmetic. The independent
Arb comparison in grid.py separately checks the analytic containment.
"""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
from itertools import batched
import json
from math import gcd
from pathlib import Path
import subprocess

from grid import exact, fits, ref


def questions():
    for s in range(2, 7):
        for d in range(1, 257):
            for n in range(d, 16*d+1):
                if gcd(n, d) == 1:
                    x = Q(n, d)
                    bounds = exact(s, x)
                    data = ref.encode_euler(s, x, bounds[0][0])
                    q = ref.Case(f"{s}-{n}-{d}", "euler", s, x, Q(0), data, data)
                    if all(fits(v) for pair in bounds for v in pair):
                        yield q, ["ok", *(str(v) for pair in bounds for v in pair)]
                    else:
                        yield q, ["err", "EndpointOutOfRange"]


def run(probe):
    before = hashlib.sha256(probe.read_bytes()).hexdigest()
    rustc = subprocess.check_output([probe, "--build-rustc"], text=True, timeout=10).strip()
    ref.check([s for s in rustc.splitlines() if s.startswith("release: ")] == ["release: 1.100.1"],
              "unexpected probe compiler")
    counts = {s: Counter() for s in range(2, 7)}
    inputs, outputs = hashlib.sha256(), hashlib.sha256()
    for i, batch in enumerate(batched(questions(), 4096)):
        data = "".join(q.line()+"\n" for q, _ in batch)
        answer = subprocess.check_output([probe], input=data, text=True, timeout=90)
        inputs.update(data.encode("ascii"))
        outputs.update(answer.encode("ascii"))
        for (q, expected), line in zip(batch, answer.splitlines(), strict=True):
            ref.check(line.split("\t") == [q.id, *expected], q.id)
            counts[q.number][expected[0]] += 1
        if i % 32 == 0:
            print("Checked", sum(c.total() for c in counts.values()), flush=True)
    ref.check(before == hashlib.sha256(probe.read_bytes()).hexdigest(), "changed probe")
    # There are phi(d) reduced offsets per unit interval, plus the endpoint 16.
    expected = 1 + 15*sum(gcd(n, d) == 1 for d in range(1, 257) for n in range(d))
    ref.check(all(c.total() == expected for c in counts.values()), "cutoff coverage")
    return dict(total=expected*5, by_exponent=counts, rustc=rustc, source=ref.SOURCE,
                probe_sha256=before, requests_sha256=inputs.hexdigest(),
                answers_sha256=outputs.hexdigest(),
                audit_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    opts = parser.parse_args()
    report = run(opts.probe.resolve(strict=True))
    opts.out.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8", newline="\n")
    print(report["by_exponent"])
