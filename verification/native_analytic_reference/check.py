"""Compare the two public Rust replay functions with independent 256-bit Arb values."""

import argparse
import hashlib
import json
import math
import platform
import subprocess
import sys
from dataclasses import dataclass
from fractions import Fraction as Q
from importlib.metadata import version
from pathlib import Path

import flint
from flint import acb, arb, ctx


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAMP_FIELDS = ("half_autocorrelation", "zero_frequency", "real_frequency",
               "pole_sum", "prime_sum", "normalized_literal")
EULER_FIELDS = ("partial_sum", "bernoulli_1", "bernoulli_2", "bernoulli_3",
                "remainder", "zeta")
SOURCE = "a8f2c5930e79a26657fffeabb6833f68ba0d917b"
RAMP_PIN = (f"encabulator/literal-ramp-v1\n{SOURCE}\n"
            "86cbdf8328abc88da8f388dd24429cabc9cd1c38\n"
            "d98805ad85c39092756f31bac33c181a11d02851\n"
            "4d61d3a0e77bd1770091d16747e380504637e4a3\n").encode("ascii")
EULER_PIN = (f"encabulator/right-power-sum-v1\n{SOURCE}\n"
             "3de2243c14159d56ad109b644bcdd487073cb4a7\n").encode("ascii")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def prime_powers(window):
    """LCM(1,..,n)/LCM(1,..,n-1) equals p at n=p^k and one elsewhere."""
    lcm = 1
    for n in range(2, window + 1):
        enlarged = math.lcm(lcm, n)
        if enlarged != lcm:
            yield n, enlarged // lcm
        lcm = enlarged


def partial_sum(s, x):
    return sum((Q(1, n**s) for n in range(1, math.floor(x) + 1)), Q(0))


def encode_euler(s, x, total):
    fields = (x.numerator, x.denominator, total.numerator, total.denominator)
    return EULER_PIN + bytes([s]) + b"".join(v.to_bytes(16, "big", signed=True) for v in fields)


@dataclass(frozen=True)
class Case:
    id: str
    adapter: str
    number: int
    x: Q
    r: Q
    pin: bytes
    data: bytes
    error: str = ""

    def line(self):
        return "\t".join((self.id, self.adapter, str(self.number), str(self.x),
                          str(self.r), self.pin.hex(), self.data.hex()))


def cases():
    result = []

    def append(adapter, number, x, r, pin, data, error=""):
        result.append(Case(f"{adapter}-{len(result) + 1}", adapter, number,
                           Q(x), Q(r), pin, data, error))

    def ramp(window, y, freq):
        support = bytes(i for pair in prime_powers(window) for i in pair)
        pin = RAMP_PIN + bytes([window]) + support
        append("ramp", window, y, freq, pin, pin)

    def euler(s, x):
        pin = encode_euler(s, x, partial_sum(s, x))
        append("euler", s, x, 0, pin, pin)

    for w in range(2, 65):
        y = (1, Q(3, 2), w, w + 1, Q(9, 4))[w % 5]
        r = (32, Q(-3, 2), 0, Q(7, 4), -32)[w % 5]
        ramp(w, y, r)
    for w, y, r in [(2, 1, -32), (64, 64, 32), (4, Q(15, 4), 1),
                    (4, Q(17, 4), -1), (9, Q(9, 4), 0)]:
        ramp(w, y, r)
    for s in range(2, 7):
        for x in map(Q, (1, "5/4", "7/4", 2, "7/2", 4)):
            euler(s, x)
    for x in map(Q, ("257/256", "511/256", "513/256", 16)):
        euler(2, x)

    pin = RAMP_PIN + bytes([4, 2, 2, 3, 3, 4, 2])
    for w, y, r, error in [(1, 1, 0, "InvalidWindow"), (65, 1, 0, "ResourceLimit"),
                           (4, Q(3, 4), 0, "InvalidWindow"), (4, 1, -33, "ResourceLimit"),
                           (4, 1, 33, "ResourceLimit")]:
        append("ramp", w, y, r, pin, pin, error)
    append("ramp", 4, 1, 0, pin, pin[:-2], "PinMismatch")
    append("ramp", 4, 1, 0, pin[:-2], pin[:-2], "InvalidSupport")
    pin = encode_euler(2, Q(4), partial_sum(2, Q(4)))
    for s, x, error in [(1, 4, "InvalidDomain"), (2, Q(3, 4), "InvalidDomain"),
                        (7, 4, "ResourceLimit"), (2, 17, "ResourceLimit"),
                        (2, Q(258, 257), "ResourceLimit")]:
        append("euler", s, x, 0, pin, pin, error)
    wrong = encode_euler(2, Q(4), partial_sum(2, Q(3)))
    append("euler", 2, 4, 0, pin, wrong, "PinMismatch")
    append("euler", 2, 4, 0, wrong, wrong, "InvalidEvidence")
    return result


def real(value):
    return arb(str(value))


def inverse_root(q):
    n, d = math.isqrt(q.numerator), math.isqrt(q.denominator)
    if n*n == q.numerator and d*d == q.denominator:
        return Q(d, n)
    return 1 / real(q).sqrt()


def scaled(value, factor):
    return value * (factor if isinstance(value, Q) else real(factor))


def ramp_reference(window, y, r):
    w = Q(window)
    half = Q(0) if y >= w else scaled(inverse_root(y), (1 - y/w)/2)
    zero = 2 * (1 - inverse_root(w)) ** 2
    log_window = real(w).log()
    if r:
        # Integrate the compact exponential against exp(i*r*t); then take |F|²/2.
        z = acb(real(Q(-1, 2)), real(r))
        transform = ((z * log_window).exp() - 1) / z
        frequency = abs(transform) ** 2 / 2
    else:
        frequency = zero
    pole = log_window * real(1 - 1/w)
    prime = sum((real(p).log() * real(Q(1, n) - 1/w)
                 for n, p in prime_powers(window) if n < window), arb(0))
    return (half, zero, frequency, pole, prime, prime - log_window + 1 + arb.const_euler())


def euler_reference(s, x):
    total = partial_sum(s, x)
    t = x - math.floor(x)
    b1 = t - Q(1, 2)
    b2 = t**2 - t + Q(1, 6)
    b3 = t**3 - Q(3, 2)*t**2 + t/2
    main = total + x**(1-s)/(s-1) + b1/x**s + s*b2/(2*x**(s+1))
    zeta = arb(s).zeta()
    return (total, b1, b2, b3, real(main) - zeta, zeta)


def dyadic(exact):
    mantissa, exponent = map(int, exact.man_exp())
    return mantissa * Q(2)**exponent


def bounds(value):
    if isinstance(value, Q):
        return value, value
    # lower and upper return finite exact binary endpoints, rounded outwards.
    return dyadic(value.lower()), dyadic(value.upper())


def contains(native, reference):
    lo, hi = native
    left, right = reference
    return lo <= left <= right <= hi


def containment_controls():
    reference = (Q(1, 3), Q(2, 3))
    check(contains(reference, reference), "closed endpoints must pass")
    for interval in [(0, Q(1, 2)), (Q(1, 2), 1), (Q(1, 2), Q(1, 2)), (1, 0)]:
        check(not contains(interval, reference), "partial intersection passed as containment")


def verify(case, line):
    fields = line.split("\t")
    check(fields[:1] == [case.id], f"missing or out-of-order result for {case.id}")
    result = {"id": case.id, "adapter": case.adapter, "number": case.number,
              "x": str(case.x), "frequency": str(case.r),
              "trusted_sha256": hashlib.sha256(case.pin).hexdigest(),
              "candidate_sha256": hashlib.sha256(case.data).hexdigest()}
    if case.error:
        check(fields[1:] == ["err", case.error], f"{case.id} expected {case.error}, got {fields}")
        return {**result, "rejected": case.error}
    check(len(fields) == 14 and fields[1] == "ok", f"{case.id} failed: {fields}")
    if case.adapter == "ramp":
        names, values = RAMP_FIELDS, ramp_reference(case.number, case.x, case.r)
    else:
        names, values = EULER_FIELDS, euler_reference(case.number, case.x)
    checked = {}
    for index, (name, value) in enumerate(zip(names, values, strict=True)):
        native = tuple(map(Q, fields[2 + 2*index:4 + 2*index]))
        ref = bounds(value)
        check(contains(native, ref), f"{case.id}.{name}: {native} fails to contain {ref}")
        if case.adapter == "euler" and index < 4:
            check(native == ref, f"{case.id}.{name}: exact value changed")
        checked[name] = {"native": list(map(str, native)), "reference": list(map(str, ref))}
    return {**result, "enclosures": checked}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    check(version("python-flint") == "0.8.0", "use the pinned test wheel")
    probe = args.probe.resolve(strict=True)
    checksum = hashlib.sha256(probe.read_bytes()).hexdigest()
    compiler = subprocess.check_output([str(probe), "--build-rustc"], text=True, timeout=10).strip()
    releases = [line for line in compiler.splitlines() if line.startswith("release: ")]
    check(releases == ["release: 1.100.1"], "unexpected probe compiler, rebuild with Rust 1.100.1")
    ctx.prec = 256
    containment_controls()
    test_cases = cases()
    raw = subprocess.run([str(probe)],
                         input="".join(c.line() + "\n" for c in test_cases),
                         capture_output=True, encoding="utf-8", timeout=90)
    check(raw.returncode == 0, f"native probe exited {raw.returncode}: {raw.stderr}")
    check(hashlib.sha256(probe.read_bytes()).hexdigest() == checksum, "probe changed during replay")
    rows = [verify(case, line) for case, line in zip(test_cases, raw.stdout.splitlines(), strict=True)]
    source_files = [ROOT / "profiles/validated-real/src" / name
                    for name in ("literal_ramp.rs", "euler_maclaurin.rs")]
    source_files.extend(HERE / name for name in
                        ("check.py", "grid.py", "cutoffs.py", "stage.py", "build.rs.in", "src/main.rs", "Cargo.toml.in", "Cargo.lock", "requirements.txt"))
    source_files.extend(ROOT / name for name in
                        ("Cargo.toml", "profiles/validated-real/Cargo.toml",
                         "profiles/validated-real/src/lib.rs", "src/wide.rs",
                         "src/arithmetic/rational128.rs"))
    count = sum(len(row.get("enclosures", {})) for row in rows)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {
        "format": 1, "commit": commit, "source_math_commit": SOURCE, "precision_bits": ctx.prec,
        "python": sys.version, "platform": platform.platform(),
        "python_flint": version("python-flint"), "flint": str(flint.__FLINT_VERSION__),
        "rustc": compiler,
        "probe_sha256": checksum,
        "source_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in source_files},
        "accepted": sum(not c.error for c in test_cases), "rejected": sum(bool(c.error) for c in test_cases),
        "enclosures": count, "cases": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Checked {count} interval containments across {report['accepted']} successful replays "
          f"and {report['rejected']} typed rejections at {ctx.prec} bits.")


if __name__ == "__main__":
    main()
