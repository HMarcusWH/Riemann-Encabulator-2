"""Independent checker for encabulator/law-min-support-v1 evidence (issue #52, U6a).

    python3 -IB verification/check_law_support.py PROBLEM.json EVIDENCE.json

The problem is one integer orbit u[k] = c A^k x, a degree cap and a cap on the number of
terms. A law of degree d is a monic vector v of length d + 1 with sum_i v_i u[i + j] = 0 for
j < n. By Cayley-Hamilton those n windows give the law on the whole orbit. The objective is
fewest nonzero taps (the leading 1 included), then lowest degree.

The checker recomputes the moments from the model and trusts no supplied value.

- **Winner.** Monic, nonzero exactly on its support, within both caps, and annihilating every
  window. Rational taps are checked by the cleared-denominator integer identity. A Z goal
  accepts integer taps only.
- **Exclusions.** One record per degree 0..cap, in order. At degree j the columns are
  D_i = (u[i], ..., u[i + n - 1]) and z = e_j. Every subset S of nonzero columns that contains j,
  of size 1..through, is covered in combinations order by:
  - `["single", r]`: the least row met by exactly one column of S, so the kernel of D_S
    lives on a smaller subset, already covered;
  - `["span", y]`: y D_i = 0 on S without j and y D_j = 1, so v_j = 0 on the kernel of D_S;
  - `["unique", {"rows", "taps"}]`, Z only: a nonzero minor on S without j makes the monic
    solution on S unique, and the solution is not integral.
  The Q records are the exhaustion records of `check_linear.py` minimum supports.
- **Coverage.** A winner with k terms at degree d is optimal when every degree j is covered
  through min(k - 1, j + 1) and every j < d through min(k, j + 1). Otherwise the result is
  `best_known` with a proven lower bound on the term count. With no winner, `excluded_through`
  needs every degree through min(max_terms, j + 1); anything less is `open`.

All-state replay uses the output rows c A^i. Single-orbit replay uses moments from the stated initial state.
"""
from fractions import Fraction
from itertools import combinations
import hashlib
import json
from pathlib import Path
import re
import sys

PROBLEM = "encabulator/law-min-support-problem-v1"
EVIDENCE = "encabulator/law-min-support-v1"
MAX_DIMENSION = 64
MAX_DEGREE = 64
MAX_TERMS = 6
MAX_BITS = 16384
WORK = 2_000_000
_INTEGER = re.compile(r"^(0|-?[1-9][0-9]*)$")
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def exact(doc, keys, optional=(), what="record"):
    require(isinstance(doc, dict), f"{what} must be an object")
    require(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def integer(value):
    require(isinstance(value, str) and _INTEGER.match(value) and len(value) <= 41, "model entries are decimal strings")
    return int(value)


def rational(value):
    require(isinstance(value, str) and _RATIONAL.match(value), "taps are canonical rational strings")
    q = Fraction(value)
    require(text(q) == value, "fractions must be reduced, with denominator above 1")
    require(max(abs(q.numerator), q.denominator).bit_length() <= MAX_BITS, "a rational exceeds 16,384 bits")
    return q


def natural(value, bound, what):
    require(type(value) is int and 0 <= value < bound, f"{what} must be a natural number below {bound}")
    return value


def read_problem(doc):
    exact(doc, ("format", "model", "degree_cap", "max_terms", "domain", "scope"), what="problem")
    require(doc["format"] == PROBLEM, "unknown problem format")
    model = exact(doc["model"], ("matrix", "output", "initial"), what="model")
    A = model["matrix"]
    require(isinstance(A, list) and 1 <= len(A) <= MAX_DIMENSION, "dimension 1 to 64")
    n = len(A)
    require(all(isinstance(r, list) and len(r) == n for r in A), "the matrix is square")
    require(isinstance(model["output"], list) and len(model["output"]) == n
            and isinstance(model["initial"], list) and len(model["initial"]) == n, "output and initial have length n")
    A = [[integer(v) for v in row] for row in A]
    c = [integer(v) for v in model["output"]]
    x = [integer(v) for v in model["initial"]]
    cap = doc["degree_cap"]
    require(type(cap) is int and 0 <= cap <= MAX_DEGREE, "degree_cap is 0 to 64")
    terms = doc["max_terms"]
    require(type(terms) is int and 1 <= terms <= MAX_TERMS, "max_terms is 1 to 6")
    require(doc["domain"] in ("Q", "Z"), "domain is Q (rational monic) or Z (integer monic)")
    require(doc["scope"] in ("given_initial_state", "all_states"), "unsupported law scope")
    return A, c, x, cap, terms, doc["domain"]


def moments(A, c, x, count):
    """u[k] = c A^k x for k < count, with the arithmetic charged and bounded."""
    n = len(A)
    require(n * n * count <= WORK, "the moment computation exceeds 2,000,000 work units")
    out, state = [], list(x)
    for _ in range(count):
        out.append(sum(ci * si for ci, si in zip(c, state)))
        state = [sum(a * s for a, s in zip(row, state)) for row in A]
        require(max((abs(v).bit_length() for v in state), default=0) <= MAX_BITS,
                "a moment exceeds 16,384 bits")
    return out


def orbit_data(A, c, x, cap, scope):
    if scope == "given_initial_state":
        return moments(A, c, x, len(A) + cap)
    # c p(A) vanishes on every initial vector iff this row is zero.
    require(len(A)**2*(cap+1) <= WORK, "all-state budget exceeded")
    rows = []
    for _ in range(cap+1):
        require(all(abs(a).bit_length()<=MAX_BITS for a in c), "all-state bit limit")
        rows.append(c)
        c = [sum(a*b for a,b in zip(c,col)) for col in zip(*A)]
    return rows


def column(u, n, i):
    if isinstance(u[0], list):
        return u[i]
    return [u[i + j] for j in range(n)]


def law_holds(u, n, taps):
    """Cleared denominators: sum_i (L v_i) u[i + j] = 0 in the integers for every j < n."""
    lcm = 1
    for t in taps:
        lcm = lcm * t.denominator // _gcd(lcm, t.denominator)
    scaled = [int(t * lcm) for t in taps]
    return all(sum(a*b for a,b in zip(scaled,row)) == 0 for row in zip(*(column(u,n,i) for i in range(len(taps)))))


def _gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def single_row(cols, subset):
    seen, repeated = set(), set()
    for i in subset:
        nonzero = {r for r, v in enumerate(cols[i]) if v}
        repeated |= seen & nonzero
        seen |= nonzero
    lonely = seen - repeated
    return min(lonely) if lonely else None


def determinant(rows):
    a = [[Fraction(v) for v in r] for r in rows]
    det, size = Fraction(1), len(a)
    for k in range(size):
        p = next((r for r in range(k, size) if a[r][k]), None)
        if p is None:
            return Fraction(0)
        if p != k:
            a[k], a[p], det = a[p], a[k], -det
        det *= a[k][k]
        for r in range(k + 1, size):
            f = a[r][k] / a[k][k]
            a[r] = [v - f * w for v, w in zip(a[r], a[k])]
    return det


def replay_degree(u, n, j, record, domain, terms):
    exact(record, ("degree", "through", "records", "counts"), what="exclusion")
    require(record["degree"] == j, "the exclusions are missing, repeated or out of order")
    through = record["through"]
    require(type(through) is int and 0 <= through <= min(terms, j + 1), "through is within both caps")
    cols = [column(u, n, i) for i in range(j + 1)]
    live = [i for i in range(j + 1) if any(cols[i])]
    if through >= 1:
        require(j in live, f"the leading column at degree {j} is zero, so t^{j} itself is a law")
    records = record["records"]
    require(isinstance(records, list), "records are a list")
    position, counts = 0, []
    for size in range(1, through + 1):
        tested = 0
        for subset in combinations(live, size):
            if j not in subset:
                continue
            tested += 1
            require(position < len(records), f"the records at degree {j} end early")
            entry = records[position]
            position += 1
            require(isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], str), "a record is [tag, data]")
            tag, data = entry
            if tag == "single":
                lonely = single_row(cols, subset)
                require(lonely is not None, "no row of this subset is met exactly once")
                require(natural(data, n, "the row") == lonely, "the named row is not the least row met once")
            elif tag == "span":
                require(isinstance(data, list) and data, "a span witness is a nonempty list of [row, value]")
                y, seen = {}, set()
                for item in data:
                    require(isinstance(item, list) and len(item) == 2, "a span entry is [row, value]")
                    r = natural(item[0], n, "the row")
                    require(r not in seen and (not seen or r > max(seen)), "span rows are increasing")
                    seen.add(r)
                    y[r] = rational(item[1])
                    require(y[r] != 0, "span entries are nonzero")
                for i in subset:
                    value = sum((y[r] * cols[i][r] for r in y), Fraction(0))
                    require(value == (1 if i == j else 0), "y D_S differs from e_j on the subset")
            elif tag == "modular":
                require(domain=="Z" and isinstance(data,list) and len(data)==2,"modular record")
                require(isinstance(data[1],list) and len(data[1])==n,"modular shape")
                raw=[data[0], *data[1]]
                require(all(isinstance(a,str) and len(a)<=4096 and _INTEGER.fullmatch(a) for a in raw),
                        "modular integers")
                modulus,*z=map(int,raw)
                require(modulus>1 and all(0<=a<modulus for a in z),"modular multiplier")
                for i in subset:
                    hit=sum(a*b for a,b in zip(z,cols[i]))%modulus
                    require(bool(hit)==(i==j),"bad integer obstruction")
            elif tag == "unique":
                require(domain == "Z", "a nonintegral solution excludes a support only over Z")
                exact(data, ("rows", "taps"), what="unique record")
                rows = data["rows"]
                rest = [i for i in subset if i != j]
                require(isinstance(rows, list) and len(rows) == len(rest)
                        and all(natural(r, n, "a row") is not None for r in rows) and rows == sorted(set(rows)),
                        "the minor names |S| - 1 increasing rows")
                require(determinant([[cols[i][r] for i in rest] for r in rows]) != 0, "the minor is singular")
                taps = data["taps"]
                require(isinstance(taps, list) and len(taps) == j + 1, "taps give every coefficient")
                v = [rational(t) for t in taps]
                require(v[j] == 1 and all(v[i] == 0 for i in range(j + 1) if i not in subset), "taps are monic on S")
                require(law_holds(u, n, v), "the taps do not annihilate the orbit")
                require(any(t.denominator != 1 for t in v), "the unique solution is integral, so it is a law")
            else:
                raise Rejected(f"unknown exclusion tag {tag!r}")
        counts.append(tested)
    require(position == len(records), f"unused records at degree {j}")
    require(record["counts"] == counts, "the subset counts differ")
    return through, sum(counts)


def check(problem, evidence):
    A, c, x, cap, terms, domain = read_problem(problem)
    n = len(A)
    exact(evidence, ("format", "problem_sha256", "scope", "assumptions", "status", "exclusions"),
          optional=("winner", "interrupted"), what="evidence")
    require(evidence["format"] == EVIDENCE, "unknown evidence format")
    require(evidence["problem_sha256"] == digest(problem), "the evidence answers another problem")
    require(evidence["assumptions"] == [], "this domain uses no assumptions")
    require(evidence["scope"] == problem["scope"], "wrong state scope")
    u = orbit_data(A, c, x, cap, problem["scope"])
    result = {"status": evidence["status"], "domain": domain, "degree_cap": cap, "max_terms": terms}
    winner = None
    if "winner" in evidence:
        w = exact(evidence["winner"], ("degree", "support", "taps"), what="winner")
        d = natural(w["degree"], cap + 1, "the winner degree")
        taps = w["taps"]
        require(isinstance(taps, list) and len(taps) == d + 1, "the winner gives d + 1 taps")
        v = [rational(t) for t in taps]
        support = [i for i, t in enumerate(v) if t]
        require(w["support"] == support, "the support is not the nonzero taps")
        require(v[d] == 1, "the law is not monic at its degree")
        require(len(support) <= terms, "the winner exceeds max_terms")
        if domain == "Z":
            require(all(t.denominator == 1 for t in v), "a Z goal admits integer taps only")
        require(law_holds(u, n, v), "the taps do not annihilate the orbit")
        winner = (len(support), d)
        result["winner"] = {"degree": d, "terms": len(support), "taps": [text(t) for t in v],
                            "integral": all(t.denominator == 1 for t in v)}
    records = evidence["exclusions"]
    require(isinstance(records, list) and len(records) == cap + 1, "one exclusion record per degree 0..cap")
    through, checked = [], 0
    for j, record in enumerate(records):
        b, tested = replay_degree(u, n, j, record, domain, terms)
        through.append(b)
        checked += tested
    result["subsets_checked"] = checked
    # A law at degree j with t terms needs t > through[j]; t <= j + 1 always.
    open_degrees = [j for j in range(cap + 1) if through[j] < min(terms, j + 1)]
    lower = min((through[j] + 1 for j in open_degrees), default=None)
    status = evidence["status"]
    if winner:
        k, d = winner
        full = all(through[j] >= min(k - 1, j + 1) for j in range(cap + 1)) and \
            all(through[j] >= min(k, j + 1) for j in range(d))
        if status == "optimal":
            require(full, "the exclusions do not cover every cheaper or tie-preferred candidate")
        else:
            require(status == "best_known", "a winner is optimal or best_known")
            result["lower_bound_terms"] = min(lower or k, k)
    else:
        if status == "excluded_through":
            require(not open_degrees, "a negative claim needs every degree covered through min(max_terms, j + 1)")
            result["no_law_at_any_support"] = terms >= cap + 1
        else:
            require(status == "open", "without a winner the status is excluded_through or open")
            result["lower_bound_terms"] = lower
    if "interrupted" in evidence:
        require(status in ("best_known", "open"), "only an incomplete result records an interruption")
        result["interrupted"] = exact(evidence["interrupted"], ("phase", "work"), what="interruption")
    result["scope"] = problem["scope"] + "; " + ("rational" if domain == "Q" else "integer") + " monic laws"
    return result


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_load(data):
    def pairs(items):
        keys = [k for k, _ in items]
        require(len(keys) == len(set(keys)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    if len(argv) != 2:
        print(__doc__ or "usage: PROBLEM.json EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        result = check(strict_load(Path(argv[0]).read_bytes()), strict_load(Path(argv[1]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
