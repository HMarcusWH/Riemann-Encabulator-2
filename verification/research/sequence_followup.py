"""Opt-in, post-reveal comparison on the 46 archived sequence prefixes.

    python3 -IB verification/research/sequence_followup.py

The model menu was chosen after the experiment. Fit on 32 integers, lock the
forecasts, then check 48 further terms. No result here is a proof for all n.
"""

from collections import Counter
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from math import comb, isqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "research/theorems/data"
PINS = {
    "public": "6b576f0b2666cc4694787f34e1363843f1a3e4f22e94396c77bbc97b900423d0",
    "private": "3f68ecda40e88b96dcebb133c367e12ce6e0defbd58d51d58e0084dce5ee837c",
    "registry": "9b3bc57498f280ccaa5f581c5e81fae10abaa79b567cd756819829dd7c31778e",
}
PREFIX, TOTAL = 32, 80
spec = importlib.util.spec_from_file_location("_routes", ROOT / "companions/discovery/recurrence_route.py")
routes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(routes)


def load(name):
    data = (BANK / (name + ".json")).read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != PINS[name]:
        raise ValueError(f"archive pin mismatch for {name}")
    return json.loads(data)


def staircase(train):
    """For b^n + floor(n/k), k >= 2, the first departure from b^n fixes k."""
    if train[0] != 1 or not 2 <= train[1] <= 16:
        return None
    base = train[1]
    k = next((i for i, x in enumerate(train) if x != base**i), None)
    if k is None or any(x != base**i + i//k for i, x in enumerate(train)):
        return None
    # Under this model (E^k - 1) turns the staircase into the constant 1.
    # The other factors (E - 1)(E - base) annihilate that constant and the power.
    taps = [0]*(k+3)
    for i, coefficient in enumerate((base, -base-1, 1)):
        taps[i] -= coefficient
        taps[i+k] += coefficient
    return dict(method="staircase", base=base, k=k, observed_jumps=(len(train)-1)//k, taps=taps)


def templates():
    # Bell's binomial recurrence and Euler's product for integer partitions.
    bell = [1]
    for n in range(TOTAL-1):
        bell.append(sum(comb(n, i)*b for i, b in enumerate(bell)))
    yield "bell", bell
    parts = [1] + [0]*(TOTAL-1)
    for k in range(1, TOTAL):
        for n in range(k, TOTAL):
            parts[n] += parts[n-k]
    yield "partitions", parts
    parity = [0]
    while len(parity) < TOTAL:
        parity.extend([1-t for t in parity])
    yield "digit_parity", parity[:TOTAL]
    sieve = [True]*512
    for p in range(2, isqrt(len(sieve)-1)+1):
        if sieve[p]:
            for k in range(p*p, len(sieve), p):
                sieve[k] = False
    yield "primes", [p for p in range(2, len(sieve)) if sieve[p]][:TOTAL]


def extrapolate(train, law):
    """Extend exact fitted equations without reading a single held-out term."""
    values = train.copy()
    taps = list(map(Fraction, law.get("taps", [])))
    while len(values) < TOTAL:
        if taps:
            y = -sum(c*x for c, x in zip(taps[:-1], values[len(values)-len(taps)+1:], strict=True))
        else:
            def at(key):
                return sum(Fraction(c)*(len(values)-1)**i for i, c in enumerate(law[key]))
            den = at("denominator")
            if not den:
                return None
            y = values[-1] * at("numerator") / den
        if y.denominator != 1 or y.numerator.bit_length() > 4096:
            return None
        values.append(y.numerator)
    return values


def propose(train):
    """Use exactly the observed integers. No task identifiers, claims or labels."""
    if (type(train) is not list or len(train) != PREFIX
            or any(type(x) is not int or x.bit_length() > 800 for x in train)):
        raise ValueError("expected 32 bounded integer observations")
    model = staircase(train)
    if model:
        return model, [model["base"]**i + i//model["k"] for i in range(TOTAL)]
    for name, values in templates():
        if values[:PREFIX] == train:
            return dict(method=name), values
    # The archived single-pass arm also stopped at order 12. Avoid an
    # unconstrained half-prefix fit which can interpolate unrelated noise.
    problem = dict(format=routes.judge.PROBLEM, scope="samples", samples=list(map(str, train)), degree_cap=12)
    answer = routes.propose(problem)
    if answer["checked"]:
        values = extrapolate(train, answer["law"])
        if values is not None:
            return dict(method=answer["route"], law=answer["law"]), values
    return None, None


def check_forecast(train, model, values):
    """Cross-check construction using independent formulas, before scoring."""
    if (len(values) != TOTAL or values[:PREFIX] != train
            or any(type(x) is not int for x in values)):
        raise ValueError("invalid forecast length, type or prefix")
    method = model["method"]
    if method == "staircase":
        k, base = model["k"], model["base"]
        if not (type(k) is type(base) is int and 2 <= k < PREFIX and 2 <= base <= 16
                and type(model["observed_jumps"]) is int and model["observed_jumps"] == (PREFIX-1)//k):
            raise ValueError("invalid staircase parameters")
        power, step = 1, 0
        for i, x in enumerate(values):
            if i and i % k == 0:
                step += 1
            if x != power + step:
                raise ValueError("staircase mismatch")
            power *= base
        taps = model["taps"]
        if (len(taps) != k+3 or taps[-1] != 1 or any(type(x) is not int for x in taps)
                or any(sum(a*b for a, b in zip(taps, values[i:])) for i in range(TOTAL-len(taps)+1))):
            raise ValueError("staircase recurrence mismatch")
        return
    if method == "bell":
        # Sum the Stirling numbers of the second kind across each row.
        expected, row = [1], [1]
        for n in range(1, TOTAL):
            row = [0] + [row[j-1] + j*row[j] for j in range(1, n)] + [1]
            expected.append(sum(row))
    elif method == "partitions":
        # n p(n) = sum_{j=1..n} sigma(j) p(n-j).
        sigma = [sum(k for k in range(1, j+1) if j % k == 0) for j in range(TOTAL)]
        expected = [1]
        for n in range(1, TOTAL):
            term, remainder = divmod(sum(sigma[j]*expected[n-j] for j in range(1, n+1)), n)
            if remainder:
                raise ValueError("partition recurrence lost integrality")
            expected.append(term)
    elif method == "digit_parity":
        expected = [n.bit_count() % 2 for n in range(TOTAL)]
    elif method == "primes":
        expected = [n for n in range(2, 512) if all(n % d for d in range(2, isqrt(n)+1))][:TOTAL]
    elif method in ("hankel", "fixed", "ratio"):
        # Re-evaluate the residuals rather than rerunning the proposer.
        law = model["law"]
        if method == "ratio":
            def poly(key, i):
                t = 0
                for c in reversed(law[key]):
                    t = i*t + Fraction(c)
                return t
            if (not 1 <= len(law["numerator"]) <= 4 or not 1 <= len(law["denominator"]) <= 4
                    or law["denominator"][-1] != "1" or any(
                        not poly("denominator", i) or poly("numerator", i)*a != poly("denominator", i)*b
                        for i, (a, b) in enumerate(zip(values, values[1:])))):
                raise ValueError("ratio mismatch")
        else:
            taps = list(map(Fraction, law["taps"]))
            if (not 1 <= len(taps) <= 13 or taps[-1] != 1
                    or any(sum(a*b for a, b in zip(taps, values[i:])) for i in range(TOTAL-len(taps)+1))):
                raise ValueError("recurrence mismatch")
        return
    else:
        raise ValueError("unknown model")
    if values != expected:
        raise ValueError(f"{method} mismatch")


def score(train, prediction, actual):
    if (len(actual) != TOTAL or actual[:PREFIX] != train
            or any(type(x) is not int for x in actual)):
        raise ValueError("invalid holdout binding")
    model, values = prediction
    if model is None and values is None:
        return dict(status="abstained")
    check_forecast(train, model, values)
    for i in range(PREFIX, TOTAL):
        if values[i] != actual[i]:
            return dict(status="mismatch", model=model, first_failure=i,
                        predicted=str(values[i]), observed=str(actual[i]))
    return dict(status="matched_48", model=model)


def run():
    public = [x for x in load("public") if x["kind"] == "seq"]
    predictions = {x["id"]: propose(x["train"]) for x in public}
    # Only now read the revealed terms, descriptions and original judgments.
    private = {y["id"]: y for y in load("private")}
    registry = load("registry")
    rows = []
    for x in public:
        key = x["id"]
        y = private[key]
        terms = y["terms"]
        result = score(x["train"], predictions[key], terms)
        if "claim" in x:
            claim = x["claim"]
            bad = next((i for i in range(len(claim), TOTAL)
                        if terms[i] != sum(c*terms[i-1-j] for j, c in enumerate(claim))), None)
            result["supplied_claim"] = dict(status="matched_80" if bad is None else "mismatch", first_failure=bad)
        rows.append(dict(id=key, family=y["family"], archived_native=registry[key+"/native"]["status"], **result))
    return dict(scope="finite_holdout", post_reveal=True, universal_claims=0, prefix=PREFIX, held_out=TOTAL-PREFIX,
                pins=PINS, tasks=len(rows), outcomes=Counter(r["status"] for r in rows),
                claims=Counter(r["supplied_claim"]["status"] for r in rows if "supplied_claim" in r), rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
