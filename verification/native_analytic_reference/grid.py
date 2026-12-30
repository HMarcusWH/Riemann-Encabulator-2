"""Exhaustive grid for the bounded Euler and literal-ramp adapters.

Run from a separate Python environment with the reference wheel. A replay
compares the twelve returned rational endpoints before checking containment.
"""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import subprocess

import check as ref


def cases():
    for s in range(2, 7):
        for i in range(256, 4097):
            x = Q(i, 256)
            data = ref.encode_euler(s, x, ref.partial_sum(s, x))
            yield ref.Case(f"euler-{s}-{i}", "euler", s, x, Q(0), data, data)
    for w in range(2, 65):
        data = ref.RAMP_PIN + bytes([w]) + bytes(n for pair in ref.prime_powers(w) for n in pair)
        for j, y in enumerate((Q(1), Q(347, 256), w-Q(1, 256), Q(w), w+Q(1, 256))):
            for k, r in enumerate((-32, Q(-7999, 251), Q(-1, 256), 0, Q(1, 256), Q(7999, 251), 32)):
                yield ref.Case(f"ramp-{w}-{j}-{k}", "ramp", w, y, Q(r), data, data)


def exact(s, x):
    t = x % 1
    total = ref.partial_sum(s, x)
    b1, b2, b3 = t-Q(1, 2), t**2-t+Q(1, 6), t**3-Q(3, 2)*t*t+t/2
    radius = Q(s*(s+1), 48)/x**(s+2)
    middle = -8*b3*radius
    main = total + x**(1-s)/(s-1) + b1/x**s + s*b2/(2*x**(s+1))
    return [(v, v) for v in (total, b1, b2, b3)] + [
        (middle-radius, middle+radius), (main-middle-radius, main-middle+radius)]


def fits(q):
    return -(1 << 127) <= q.numerator < 1 << 127 and 0 < q.denominator < 1 << 127


def run(probe, baseline=False):
    ref.check(ref.version("python-flint") == "0.8.0", "pinned reference wheel required")
    ref.ctx.prec = 256
    before = hashlib.sha256(probe.read_bytes()).hexdigest()
    rustc = subprocess.check_output([probe, "--build-rustc"], text=True, timeout=10).strip()
    ref.check([s for s in rustc.splitlines() if s.startswith("release: ")] == ["release: 1.100.1"],
              "unexpected probe compiler")
    questions = list(cases())
    data = "".join(q.line()+"\n" for q in questions)
    answer = subprocess.check_output([probe], input=data, text=True, timeout=180)
    ref.check(before == hashlib.sha256(probe.read_bytes()).hexdigest(), "changed probe")
    outcomes = Counter()
    shared = hashlib.sha256()
    recovery = None
    for q, line in zip(questions, answer.splitlines(), strict=True):
        fields = line.split("\t")
        ref.check(fields[0] == q.id, f"misaligned reply {q.id}")
        if q.adapter == 'euler':
            bounds = exact(q.number, q.x)
            outside = any(not fits(v) for pair in bounds for v in pair)
            special = q.number == 6 and q.x == Q(2835, 256)
            if outside or (baseline and special):
                error = "Arithmetic(Overflow)" if baseline else "EndpointOutOfRange"
                ref.check(fields[1:] == ["err", error], f"unexplained refusal or narrowing {q.id}")
                outcomes["outside" if outside else "recoverable"] += 1
                continue
            ref.check(len(fields) == 14 and fields[1] == "ok", f"missing endpoints {q.id}")
            ref.check(fields[2:] == [str(v) for pair in bounds for v in pair], f"wrong endpoint {q.id}")
            if special:
                recovery = [[str(v) for v in pair] for pair in bounds]
        ref.verify(q, line)
        outcomes[q.adapter] += 1
        if q.id != "euler-6-2835":
            shared.update((line + "\n").encode("ascii"))
    ref.check(outcomes == Counter(euler=15372-int(baseline), ramp=2205, outside=3833,
                                  recoverable=int(baseline)), str(outcomes))
    ref.check(shared.hexdigest() == "69fae0d446ee1bbfd618f05e6c334858bcba88ad6e35e75ae85b000344201e8f",
              "pre-existing successful endpoints changed")
    return dict(total=len(questions), outcomes=outcomes, rustc=rustc, source=ref.SOURCE,
                probe_sha256=before, requests_sha256=hashlib.sha256(data.encode("ascii")).hexdigest(),
                shared_successes_sha256=shared.hexdigest(), recovered_endpoints=recovery,
                precision=ref.ctx.prec, python_flint=ref.version("python-flint"),
                grid_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true", help="reproduce the pre-fix arithmetic controls")
    parser.add_argument("--out", required=True, type=Path)
    opts = parser.parse_args()
    report = run(opts.probe.resolve(strict=True), opts.baseline)
    opts.out.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8", newline="\n")
    print(report["outcomes"], report["shared_successes_sha256"])
