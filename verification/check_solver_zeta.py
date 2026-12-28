"""Independent finite-model replay for the solver's Zeta and coverage providers.

No producer, archive, Lean or network dependency. Signed-window formulas are
specified by Zeta23 PR 346 PROJECT_GUIDE. The proof graph is caller-declared.
No theorem admission follows from validating a model, pin or implication.
"""

import json
import re
from fractions import Fraction as Q
from hashlib import sha256
from math import comb, gcd, isqrt, lcm


def need(ok):
    if not ok:
        raise ValueError("invalid or inconsistent Zeta/fixture evidence")


def fields(obj, *keys):
    need(type(obj) is dict and obj.keys() == set(keys))


def ident(v):
    need(type(v) is str and re.fullmatch(r"[a-zA-Z0-9._/-]{1,192}", v))
    return v


def index(v, start=0, end=1_000_000_000):
    need(type(v) is int and start <= v <= end)
    return v


def array(v, low, high):
    need(type(v) is list and low <= len(v) <= high)
    return v


def names(v, low, high):
    unique = {ident(k) for k in array(v, low, high)}
    need(len(v) == len(unique))
    return unique


def rational(v):
    need(
        type(v) is str
        and re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", v)
        and len(v) <= 96
    )
    q = Q(v)
    need(str(q) == v)
    return q


def report(route, scope, conclusion, proof):
    return {"route": route, "scope": scope, "conclusion": conclusion, "proof": proof}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def first_hit(origin, stride, threshold):
    start = max(origin, threshold)
    return start + (origin - start) % stride


def receiver(v, common):
    if v["kind"] == "S5":
        fields(v, "kind", "horizon", "epsilon_num", "epsilon_den", "growth")
        need(index(v["horizon"], 81, 2_000_000_000) == common)
        a, b = index(v["epsilon_num"], 1, 64), index(v["epsilon_den"], 1, 64)
        y = index(v["growth"])
        return {
            "type": "S5",
            "absolute": y**b <= common**a,
            "contraction": (1 + y) ** b <= common**a,
        }
    if v["kind"] == "shared_window":
        fields(v, "kind", "level", "n", "epsilon", "delta", "full", "positive")
        level = index(v["level"], 2, 1_000_000)
        need(level == common)
        n = index(v["n"], 1, 64)
        y, x = level**2, level**3
        need(Q(7 * x.bit_length(), 10) ** 2 <= level)
        need(Q(2, 3) * (y.bit_length() - 1) >= n + 2)
        delta = rational(v["delta"])
        t = min(delta / 12, Q(1, 8))
        eta = min(t, rational(v["epsilon"]))
        need(0 < eta < delta and eta.denominator <= 64)
        full = rational(v["full"])
        need(0 <= rational(v["positive"]) <= full)
        need(full**eta.denominator <= y**eta.numerator)
        return {
            "type": "conditional_window",
            "Y": y,
            "X": x,
            "exponent": str(eta),
            "margin": str(delta - 3 * t),
            "subwindow_contained": True,
            "positive_le_full": True,
            "full_le_power": True,
            "obligations": [
                "literal_energy_identification",
                "cofinal_one_sided_cross_bound",
                "S5_transport",
                "C1_both_parity_comparison",
            ],
        }
    fields(v, "kind", "n", "delta", "even", "odd")
    n = index(v["n"], 1, 8190)
    need(v["kind"] == "C1" and n + 2 <= common <= 8192)
    d = rational(v["delta"])
    t = min(d / 12, Q(1, 8))
    need(0 < t < d / 3)
    eps = Q(1, n)
    observed = []
    for key in ["even", "odd"]:
        p = v[key]
        fields(p, "aperture", "cutoff", "error")
        need(
            index(p["aperture"]) == common
            and index(p["cutoff"], 0, 8192**4) == common**4
        )
        e = rational(p["error"])
        need(e >= 0)
        observed.append(e)
    return {
        "type": "C1",
        "both": max(observed) <= eps,
        "exponent": str(t),
        "margin": str(d - 3 * t),
        "tolerance": str(eps),
    }


def joint(g):
    fields(
        g,
        "format",
        "kind",
        "family",
        "frequent",
        "eventual",
        "threshold",
        *(["receiver"] if "receiver" in g else []),
    )
    family = ident(g["family"])
    e = g["frequent"]
    fields(e, "family", "origin", "stride")
    need(e["family"] == family)
    origin, step = index(e["origin"]), index(e["stride"], 1)
    onset = index(g["threshold"])
    ids = set()
    for t in array(g["eventual"], 1, 128):
        fields(t, "id", "family", "from")
        k = ident(t["id"])
        need(k not in ids and t["family"] == family)
        ids.add(k)
        onset = max(onset, index(t["from"]))
    s = first_hit(origin, step, onset)
    need((s - origin) % step == 0 and s >= origin and (s == origin or s - step < onset))
    conclusion = {
        "type": "joint_witness",
        "family": family,
        "first": s,
        "tails": sorted(ids),
    }
    if "receiver" in g:
        if g["receiver"]["kind"] == "shared_window":
            need(ids == {"S5", "C1"})
        conclusion["receiver"] = receiver(g["receiver"], s)
    return report(
        "frequent_eventual",
        "progression_tail",
        conclusion,
        {"onset": onset, "progression_index": (s - origin) // step, "step": step},
    )


def compare(g):
    fields(
        g,
        "format",
        "kind",
        "context",
        "failure",
        "selector",
        "prices",
        "admissibility",
        "upper",
        "lower",
        "excess",
    )
    ctx, p, c = g["context"], g["prices"], g["admissibility"]
    fields(ctx, "family", "field", "normality", "digit_prime", "scale", "automorphism")
    for k in ("family", "field", "normality", "scale", "automorphism"):
        ident(ctx[k])
    q = index(ctx["digit_prime"], 1_000_000)
    need(all(q % i for i in range(2, isqrt(q) + 1)))
    fields(g["selector"], "threshold", "displacement")
    need(
        0
        < rational(g["selector"]["threshold"])
        < rational(g["selector"]["displacement"])
    )
    fields(p, "H", "J")
    ident(p["H"])
    ident(p["J"])
    fields(c, "prices", "class")
    need(c["prices"] == p)
    label = ident(c["class"])
    u, lower, event = g["upper"], g["lower"], g["excess"]
    fields(u, "context", "prices", "class", "from", "cap")
    fields(lower, "context", "prices", "class", "from", "request")
    fields(event, "context", "origin", "stride")
    need(all(canonical(n["context"]) == canonical(ctx) for n in (u, lower, event)))
    need(all(n["prices"] == p and n["class"] == label for n in (u, lower)))
    need(rational(lower["request"]) - rational(u["cap"]) == 1)
    hit = first_hit(
        index(event["origin"]),
        index(event["stride"], 1),
        max(index(u["from"]), index(lower["from"])),
    )
    return report(
        "gain_contradiction",
        "conditional_comparison",
        {
            "type": "branch_implication",
            "branch": ident(g["failure"]),
            "bounds_incompatible": True,
            "scale": hit,
        },
        {
            "order": ["prices", "admissibility", "cap", "request", "common_scale"],
            "context": ctx,
            "class": label,
            "upper": u["cap"],
            "lower": lower["request"],
            "hypotheses": [
                "fixed_field_data",
                "failure_supplies_progression",
                "upper_on_admissible_excess",
                "lower_builds_admissible",
            ],
        },
    )


def lineage(g, result):
    fields(g, "format", "kind", "declarations", "roots", "forbidden")
    roots, deny = names(g["roots"], 1, 64), names(g["forbidden"], 0, 128)
    declarations = array(g["declarations"], 1, 256)
    n = len(declarations)
    nodes, arcs, hashes = {}, {}, {}
    source_origins = {}
    for d in declarations:
        fields(
            d,
            "id",
            "statement",
            "source_sha256",
            "origin",
            "body",
            "types",
            "structural",
            "schedule",
            "work",
            "open",
        )
        v = ident(d["id"])
        h = ident(d["source_sha256"])
        need(re.fullmatch("[a-f0-9]{64}", h) and v not in nodes)
        if d["origin"] is not None:
            ident(d["origin"])
        index(d["work"], 0, 1_000_000)
        need(type(d["open"]) is bool)
        need(source_origins.setdefault(h, d["origin"]) == d["origin"])
        identity = h, ident(d["statement"])
        desc = [d[k] for k in ("origin", "open", "body", "types", "structural", "work")]
        need(hashes.setdefault(identity, desc) == desc)
        arcs[v] = set.union(
            *(names(d[k], 0, n) for k in ("body", "types", "structural"))
        )
        need(arcs[v] or d["origin"] or d["open"])
        nodes[v] = d
    need(roots <= nodes.keys() and len({nodes[r]["statement"] for r in roots}) == 1)
    proof = result["proof"]
    order = array(proof["dependency_order"], n, n)
    need(names(order, n, n) == nodes.keys())
    # Check every premise and the canonical lexical tie break.
    done = set()
    for v in order:
        need(
            v == min((k for k in nodes.keys() - done if arcs[k] <= done), default=None)
        )
        need(
            arcs[v] <= done and all(nodes[a]["statement"] not in deny for a in arcs[v])
        )
        need(names(nodes[v]["schedule"], 0, n) <= nodes.keys() - {v})
        done.add(v)

    def visit(v):
        seen, todo = set(), [v]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            need(x == v or nodes[x]["statement"] != nodes[v]["statement"])
            todo.extend(arcs[x])
        return seen

    origins, suppliers = {}, {}
    for v in order:
        seen = visit(v)
        if v not in roots:
            continue
        origins[v] = {nodes[x]["origin"] for x in seen} - {None}
        unique = {
            (nodes[x]["source_sha256"], nodes[x]["statement"]): nodes[x]["work"]
            for x in seen
        }
        suppliers[v] = {
            "ancestors": sorted(seen),
            "origins": sorted(origins[v]),
            "open": sorted(x for x in seen if nodes[x]["open"]),
            "cost": sum(unique.values()),
        }
    shared = {
        v: sorted(a for a in origins[v] if any(a in origins[w] for w in roots - {v}))
        for v in roots
    }
    rank = {v: (len(suppliers[v]["open"]), suppliers[v]["cost"], v) for v in roots}
    return report(
        "supplier_audit",
        "declared_graph",
        {
            "type": "supplier_graph",
            "root_count": len(roots),
            "origins": sorted(set.union(*origins.values())),
            "fewest_open": min(roots, key=rank.get),
            "least_work": min(roots, key=lambda x: (rank[x][1], rank[x][0], x)),
            "least_overlap": min(roots, key=lambda x: (len(shared[x]), rank[x])),
        },
        {"dependency_order": order, "suppliers": suppliers, "shared": shared},
    )


def coverage(g):
    fields(g, "format", "kind", "requirements", "fixtures")
    req = names(g["requirements"], 1, 1024)
    fixtures = {}
    for f in array(g["fixtures"], 1, 128):
        fields(f, "id", "covers")
        v = ident(f["id"])
        need(v not in fixtures)
        fixtures[v] = names(f["covers"], 1, len(req))
        need(fixtures[v] <= req)
    missing = req - set.union(*fixtures.values())
    exact = not missing and len(req) <= 16
    if exact:
        # Frontier by reachable subsets. Minimum cardinality then minimum mask.
        positions = dict(zip(sorted(req), range(len(req))))
        scores = {0: (0, 0)}
        for i, v in enumerate(sorted(fixtures)):
            subset = sum(1 << positions[k] for k in fixtures[v])
            for old, (size, mask) in list(scores.items()):
                key = old | subset
                if old != key:
                    scores[key] = min(
                        (size + 1, mask | (1 << i)), scores.get(key, (129, 0))
                    )
        best = scores[(1 << len(req)) - 1][1]
        chosen = {v for i, v in enumerate(sorted(fixtures)) if best & (1 << i)}
    else:
        todo, chosen = req - missing, set()
        while todo:
            v = min(fixtures, key=lambda x: (-len(todo & fixtures[x]), x))
            todo -= fixtures[v]
            chosen.add(v)
    hits = {k: min(v for v in chosen if k in fixtures[v]) for k in req - missing}
    return report(
        "fixture_cover",
        "declared_requirements",
        {
            "type": "fixture_coverage",
            "complete": not missing,
            "minimum_certified": exact,
            "size": len(chosen),
            "missing": sorted(missing),
        },
        {"fixtures": sorted(chosen), "witnesses": hits},
    )


def six(n, den):
    value = (2_000_000 * abs(n) + den) // (2 * den)
    return ("-" if n < 0 else "") + f"{value // 1_000_000}.{value % 1_000_000:06d}"


def fingerprint(values):
    return sha256("".join(f"{n:x}\n" for n in values).encode("ascii")).hexdigest()


def prefix(g):
    fields(g, "format", "kind", "n")
    n = index(g["n"], 2, 7)
    j, m = 4**n, 2 * n
    blocks = (8 * m - 1).bit_length()
    end = j << blocks
    # Mobius by explicit prime factor sieve. Recover both repairs by Cramer's rule.
    mu = [1] * (j + 1)
    prime = [True] * (j + 1)
    for p in range(2, j + 1):
        if prime[p]:
            for d in range(p, j + 1, p):
                mu[d] *= -1
                prime[d] = False
            for d in range(p * p, j + 1, p * p):
                mu[d] = 0
    scale = lcm(*range(1, 2 * j + 1))
    first = j + j // 2
    raw = sum(mu[1:])
    a = sum(mu[i] * (scale // i) for i in range(1, j + 1))
    b = sum(scale // i for i in range(j + 1, first + 1))
    c = sum(scale // i for i in range(first + 1, 2 * j + 1))
    y = Q(j * a - 2 * b * (raw + 2), j * (b - c))
    x = Q(-2 * (raw + 2), j) - y
    need(raw + (x + y) * (j // 2) == -2 and a + x * b + y * c == 0)
    # Summatory floor functions from divisor runs. For small inputs check by
    # direct floor substitution as well, including every cell of the zero prefix.
    from array import array as integers

    events = [integers("i", [0]) * end for _ in range(3)]
    for d in range(1, 2 * j + 1):
        z, inc = (0, mu[d]) if d <= j else (1 + int(d > first), 1)
        if inc:
            row = events[z]
            for k in range(d, end, d):
                row[k] += inc
    prefix_values = [0, 0, 0]
    for k in range(1, j + 1):
        prefix_values[0] += events[0][k]
        need(prefix_values[0] == 1)
    size = 4 * j
    total = size**m
    # Cumulative tuple counts via repeated discrete integration of the signed
    # impulses of (1 - z^size)^m. No binomial evaluation per index.
    state = [0] * (m + 1)
    common = j * (b - c)
    need(common % x.denominator == common % y.denominator == 0)
    w1, w2 = int(common * x), int(common * y)
    trace = [w1, w2, common]
    best, at = 0, [0, 0]
    for block in range(blocks):
        start = j << block
        table = [[0, 0, 0] for _ in range(m)]
        for k in range(start, 2 * start):
            if k != j:
                for i in range(3):
                    prefix_values[i] += events[i][k]
            if j <= 64:
                need(
                    prefix_values
                    == [
                        sum(mu[d] * (k // d) for d in range(1, j + 1)),
                        sum(k // d for d in range(j + 1, first + 1)),
                        sum(k // d for d in range(first + 1, 2 * j + 1)),
                    ]
                )
            if k >= m * size and k < 2 * m * size:
                offset = k - m * size
                if offset % size == 0:
                    i = offset // size
                    state[0] += (-1) ** i * comb(m, i)
                for i in range(1, m + 1):
                    state[i] += state[i - 1]
                # Independent inclusion-exclusion at every small point and
                # at the two ends of each larger piece of the cutoff polynomial.
                if j <= 64 or offset % size in (0, size - 1):
                    need(
                        state[m]
                        == sum(
                            (-1) ** i * comb(m, i) * comb(offset - i * size + m, m)
                            for i in range(offset // size + 1)
                        )
                    )
            factor = 0 if k >= 2 * m * size else total - state[m]
            need(0 <= factor <= total)
            for row in table:
                row[0] += factor * (1 - prefix_values[0])
                row[1] += factor * prefix_values[1]
                row[2] += factor * prefix_values[2]
                factor *= 2 * k + 1 - 3 * start
        for r, (base, v1, v2) in enumerate(table):
            term = base * common - v1 * w1 - v2 * w2
            scaled = term * (end**m // (start ** (r + 1)))
            trace.append(scaled)
            if abs(scaled) > best:
                best = abs(scaled)
                at = [block, r]
    den = common * total * end**m
    trace.append(den)
    return report(
        "same_level_moments",
        "finite_prefix",
        {
            "type": "prefix_moments",
            "n": n,
            "J": j,
            "tests": blocks * m,
            "mass": "-2",
            "reciprocal_moment": "0",
            "zero_through": j,
            "max_abs": six(best, den),
            "argmax": at,
        },
        {"model": "zero-tail-v1", "moments_sha256": fingerprint(trace)},
    )


def window(g):
    """Use rational series and an independent normalization in the audit model."""
    from functools import lru_cache

    fields(g, "format", "kind", "level")
    L = index(g["level"], 2, 10)
    T = L**3
    K = 8 * T.bit_length()
    A = 1 << K

    @lru_cache(None)
    def series(v):
        t = (v - 1) / (v + 1)
        p = t
        s = Q()
        for i in range(K):
            s += p / (2 * i + 1)
            p *= t * t
        return s * 2

    ell = [0] * (T + 1)
    lam = ell.copy()
    mu = [1] * (T + 1)
    for p in range(2, T + 1):
        if ell[p]:
            continue
        e = p.bit_length() - 1
        z = e * series(Q(2)) + series(Q(p, 1 << e))
        lp = (z.numerator * A) // z.denominator
        for n in range(p, T + 1, p):
            mu[n] *= -1
        for n in range(p * p, T + 1, p * p):
            mu[n] = 0
        power = p
        while power <= T:
            lam[power] = lp
            for n in range(power, T + 1, power):
                ell[n] += lp
            power *= p
    N = lcm(*range(1, T + 1))
    harm = [0]
    weighted = [0]
    logs = [0]
    for k in range(1, T + 1):
        harm.append(harm[-1] + N // k)
        weighted.append(weighted[-1] + ell[k] * (N // k))
        logs.append(logs[-1] + ell[k])
    gamma = Q(harm[T], N) - Q(ell[T], A)
    alpha = 1 + gamma
    c = 2 * Q(weighted[T], N * A) - Q(ell[T], A) ** 2 + gamma**2
    I = Q()
    for k in range(1, T + 1):
        v = 1 - Q(k, T)
        h = Q(ell[T] - ell[k], A)
        I += ((Q(ell[k], A) + alpha) * (h - v) - h * h / 2 - c * v * v) / k
    S = Q((T - 1) * (2 * T - 1), 6 * T * T)
    ratio = I / S
    D = N**3 * A**2 * (T - 1) * (2 * T - 1)
    need(D % lcm(A, alpha.denominator, c.denominator, ratio.denominator) == 0)
    u = D // A
    a = int(alpha * D)
    C = int(c * D)
    b = int(ratio * D)
    # Enclose full and positive-part power using direct endpoint sums.
    u_bits = T.bit_length()
    err = 2 * u_bits
    need(Q(2 * u_bits, (2 * K + 1) * 3 ** (2 * K + 1)) * Q(9, 8) <= Q(1, A))
    bounds = [0, 0, 0, 0]
    na = N * A
    upper = na + A * harm[T] - N * ell[T]
    lower = upper - N * err - na // T

    # For one pair (d, floor(x/d)) only x and the logarithm of x vary.
    # Cache five coefficients of the complete piecewise cubic on that band.
    @lru_cache(None)
    def cubic(d, m):
        p = m * (m + 1) // 2
        q = m * (m + 1) * (2 * m + 1) // 6
        coeff_log, rem = divmod(u * harm[m], d * N)
        need(rem == 0)
        coeff_cube, rem = divmod(
            2 * u * weighted[m] + (a + u * ell[d]) * harm[m], d * N
        )
        need(rem == 0)
        return (
            coeff_cube,
            coeff_log,
            m * (b - a - 2 * C) - u * logs[m],
            (2 * C - 4 * b) * p * d,
            3 * b * q * d * d,
        )

    prime_values = [0]
    sum1 = sum2 = 0
    for y in range(1, T + 1):
        sum1 += lam[y] * (N // y)
        sum2 += lam[y]
        prime_values.append(sum1 - sum2 * (N // y))
    signed = diag = allplus = 0
    pairs = 0
    for x in range(L * L, T):
        low = prime_values[x] + lower - (ell[x + 1] + err) * N
        high = prime_values[x + 1] + upper - ell[x] * N + err * harm[T]
        need(low <= high)
        bounds[0] += 0 if low <= 0 <= high else min(low**2, high**2)
        bounds[1] += max(low**2, high**2)
        bounds[2] += max(0, low) ** 2
        bounds[3] += max(0, high) ** 2
        x2 = x * x
        # F(x), H(x/d) and all convolution terms have scale D x^2.
        F = (
            (x * ell[x] * u - a * (x - 1)) * x2
            + 2 * C * (x2 - x)
            - b * (x2 - 4 * x + 3)
        )
        direct = (
            x2
            * (u // N)
            * sum(lam[n] * (x - n) * (N // n) for n in range(1, x + 1) if lam[n])
        )
        H = [0] * (x + 1)
        for d in range(1, x + 1):
            t3, log, t2, t1, t0 = cubic(d, x // d)
            H[d] = (((t3 - log * ell[x]) * x + t2) * x + t1) * x + t0
        if x == L * L or x == T - 1:
            for d in (1, L, x // 2, x):
                test = Q()
                for k in range(1, x // d + 1):
                    y = Q(x, d * k)
                    f = (
                        y * Q(ell[x] - ell[d] - ell[k], A)
                        - alpha * (y - 1)
                        + 2 * c * (1 - 1 / y)
                    )
                    test += Q(ell[k], A) * (y - 1) - f + ratio * (1 - 4 / y + 3 / y**2)
                need(test * D * x2 == H[d])

        @lru_cache(None)
        def B(d, entries=H):
            return sum(entries[d::d])

        nz = [i for i in range(1, isqrt(x) + 1) if mu[i]]
        head = 2 * sum(mu[i] * H[i] for i in nz) - sum(B(i * i) for i in nz)
        blocks = {}
        raw = 0
        for k, i in enumerate(nz):
            for j in nz[k + 1 :]:
                s = i * j // (gcd(i, j) ** 2)
                need(mu[i] * mu[j] == mu[s])
                term = B(i * j)
                blocks[s] = blocks.get(s, 0) + term
                raw += mu[i] * mu[j] * term
                pairs += 1
        need(raw == sum(mu[s] * v for s, v in blocks.items()))
        need(direct - F == head - 2 * raw)
        w = (N // x) ** 6
        signed += w * raw**2
        diag += w * sum(v * v for v in blocks.values())
        allplus += w * sum(blocks.values()) ** 2
        B.cache_clear()
    cubic.cache_clear()
    energy, diagonal, control = signed, diag, allplus
    den = (D * N**3) ** 2
    cross = energy - diagonal
    outward = [
        str((power * 1_000_000 + (i % 2) * (na**2 - 1)) // na**2)
        for i, power in enumerate(bounds)
    ]
    subwindow = (
        "contained"
        if (ell[T] + err) ** 2 <= A * A * L
        else ("outside" if ell[T] ** 2 > A * A * L else "unresolved")
    )
    return report(
        "squarefree_sum",
        "finite_dyadic_window",
        {
            "type": "signed_window",
            "level": L,
            "samples": T - L * L,
            "pairs": pairs,
            "energy": six(energy, den),
            "diagonal": six(diagonal, den),
            "cross": six(cross, den),
            "positive_signs": six(control, den),
            "literal_full_millionths": outward[:2],
            "literal_positive_millionths": outward[2:],
            "s5_subwindow": subwindow,
        },
        {
            "model": "dyadic-atanh-v1",
            "bits": K,
            "exact_totals_sha256": fingerprint((energy, diagonal, cross, control, den)),
        },
    )


def check(goal, result):
    """Rebuild the claimed calculation, rejecting extra fields and altered proofs."""
    try:
        need(type(goal) is dict and goal["format"] == "encabulator/solver-goal-v1")
        kind = ident(goal["kind"])
        fields(result, "route", "scope", "proof", "conclusion")
        if kind == "proof.lineage":
            expected = lineage(goal, result)
        else:
            expected = {
                "witness.joint": joint,
                "witness.compare": compare,
                "audit.coverage": coverage,
                "energy.prefix": prefix,
                "energy.signed_window": window,
            }[kind](goal)
        need(canonical(result) == canonical(expected))
    except (KeyError, TypeError, ArithmeticError, IndexError, RecursionError) as err:
        raise ValueError("invalid or unsupported Zeta goal or proof") from err
