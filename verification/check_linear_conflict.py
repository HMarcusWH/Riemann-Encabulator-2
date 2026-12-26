"""Independent checker for encabulator/linear-conflict-v1 evidence (issue #52, U9a).

    python3 -B verification/check_linear_conflict.py PROBLEM.json EVIDENCE.json

The problem is an exact rational system A x = b with labelled rows and protected row IDs.
The evidence is the proposer's record. This checker derives every claim from the problem
and the witnesses it is given; it never searches. It checks:

- consistent: A x = b at the supplied point;
- a conflict: y A = 0 and y b != 0, with y supported on the conflict rows;
- inclusion_minimal: in addition, a feasible point after deleting each conflict row, which
  proves no proper subset is inconsistent;
- smallest (optional): a feasible point for every subset of all rows with one row fewer than
  the conflict, which proves no smaller conflict exists anywhere;
- repairs under repair = "rhs_one": every editable row is covered, either excluded by a
  left witness of the full system without it, or repaired by a point of that system with
  the value it forces, unique by a row-span witness lambda (lambda A_rest = a_i) or free
  by two points with different values. The repaired full system is replayed.

Scope: exact rational equations only. LP inequalities and Farkas signs are another domain.
"""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import re
import sys

PROBLEM = "encabulator/linear-conflict-problem-v1"
EVIDENCE = "encabulator/linear-conflict-v1"
MAX_ROWS = 128
MAX_COLUMNS = 1024
MAX_BITS = 16384
MAX_SUBSETS = 4096
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")
ID = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def exact(doc, keys, optional=(), what="record"):
    require(isinstance(doc, dict), f"{what} must be an object")
    require(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def rational(value):
    require(not isinstance(value, bool), "values are integers or canonical rationals")
    if isinstance(value, int):
        q = Fraction(value)
    else:
        require(isinstance(value, str) and _RATIONAL.match(value), "values are integers or canonical rationals")
        q = Fraction(value)
        require(text(q) == value, "fractions must be reduced, with denominator above 1")
    require(max(abs(q.numerator), q.denominator).bit_length() <= MAX_BITS, "a rational exceeds 16,384 bits")
    return q


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def natural(value, bound):
    require(type(value) is int and 0 <= value < bound, "indices are naturals in range")
    return value


def read_problem(doc):
    """Rows as dense coefficient lists over the declared columns, with ids and protection."""
    exact(doc, ("format", "columns", "rows", "protected", "repair"), what="problem")
    require(doc["format"] == PROBLEM, "unknown problem format")
    n = doc["columns"]
    require(type(n) is int and 0 < n <= MAX_COLUMNS, "1 to 1,024 columns")
    rows = doc["rows"]
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_ROWS, "1 to 128 rows")
    ids, A, b = [], [], []
    for row in rows:
        exact(row, ("id", "coefficients", "rhs"), what="row")
        require(isinstance(row["id"], str) and ID.match(row["id"]), "row ids are short labels")
        coefficients = [0] * n
        last = -1
        for entry in row["coefficients"]:
            require(isinstance(entry, list) and len(entry) == 2, "coefficients are [column, value]")
            j, v = natural(entry[0], n), rational(entry[1])
            require(j > last and v != 0, "coefficients are increasing and nonzero")
            coefficients[j], last = v, j
        ids.append(row["id"])
        A.append([Fraction(v) for v in coefficients])
        b.append(rational(row["rhs"]))
    require(len(set(ids)) == len(ids), "row ids repeat")
    protected = doc["protected"]
    require(isinstance(protected, list) and len(set(protected)) == len(protected)
            and set(protected) <= set(ids), "protected ids must be distinct row ids")
    require(doc["repair"] in ("none", "rhs_one"), "repair is none or rhs_one")
    return ids, A, b, set(protected), doc["repair"]


def point(raw, n):
    require(isinstance(raw, list) and len(raw) == n, "a point gives every column")
    return [rational(v) for v in raw]


def residual(A, b, rows, x):
    return [i for i in rows if sum((a * v for a, v in zip(A[i], x)), Fraction(0)) != b[i]]


def multiplier(raw, position):
    require(isinstance(raw, list) and raw, "a multiplier is a nonempty list of [id, value]")
    out = {}
    for entry in raw:
        require(isinstance(entry, list) and len(entry) == 2 and entry[0] in position and entry[0] not in out,
                "multiplier entries are distinct row ids")
        v = rational(entry[1])
        require(v != 0, "multiplier entries are nonzero")
        out[position[entry[0]]] = v
    return out


def left_witness(A, b, y, allowed):
    require(set(y) <= set(allowed), "the witness uses a row outside its system")
    n = len(A[0])
    combo = [sum((y[i] * A[i][j] for i in y), Fraction(0)) for j in range(n)]
    require(not any(combo), "y A is not zero")
    value = sum((y[i] * b[i] for i in y), Fraction(0))
    require(value != 0, "y b is zero")
    return value


def check(problem, evidence):
    ids, A, b, protected, repair = read_problem(problem)
    n, position = len(A[0]), {r: i for i, r in enumerate(ids)}
    everything = list(range(len(ids)))
    exact(evidence, ("format", "problem_sha256", "scope", "assumptions", "status"),
          optional=("point", "conflict", "repair", "smallest"), what="evidence")
    require(evidence["format"] == EVIDENCE, "unknown evidence format")
    require(evidence["problem_sha256"] == digest(problem), "the evidence answers another problem")
    require(evidence["assumptions"] == [], "this domain uses no assumptions")
    status = evidence["status"]
    result = {"status": status, "rows": len(ids), "columns": n}
    if status == "consistent":
        require(set(evidence) == {"format", "problem_sha256", "scope", "assumptions", "status", "point"},
                "a consistent system has a point and nothing else")
        require(not residual(A, b, everything, point(evidence["point"], n)), "A x differs from b")
        return result
    require(status in ("inclusion_minimal", "conflict_found"), "unknown status")
    conflict = exact(evidence.get("conflict"), ("support", "multiplier", "deletion_points"), what="conflict")
    support = conflict["support"]
    require(isinstance(support, list) and support and len(set(support)) == len(support)
            and all(s in position for s in support), "the support is a list of distinct row ids")
    require([position[s] for s in support] == sorted(position[s] for s in support), "the support keeps input order")
    rows = [position[s] for s in support]
    y = multiplier(conflict["multiplier"], position)
    left_witness(A, b, y, rows)
    require(set(y) == set(rows), "the multiplier and the support differ")
    deletions = conflict["deletion_points"]
    require(isinstance(deletions, dict) and set(deletions) <= set(support), "deletion points name support rows")
    for name, raw in deletions.items():
        rest = [i for i in rows if i != position[name]]
        require(not residual(A, b, rest, point(raw, n)), f"the point for deleting {name} is not feasible")
    if status == "inclusion_minimal":
        require(set(deletions) == set(support), "inclusion-minimality needs a point for every deletion")
    result.update(conflict=support, minimal=status == "inclusion_minimal")
    if "smallest" in evidence:
        result["smallest"] = check_smallest(A, b, ids, len(support), evidence["smallest"], n)
    if repair == "none":
        require("repair" not in evidence, "repair = none takes no repair record")
        return result
    result["repair"] = check_repair(A, b, ids, position, protected, evidence.get("repair"), n)
    return result


def check_smallest(A, b, ids, size, record, n):
    """No inconsistent subset with fewer rows: every (size - 1)-subset of all rows is feasible."""
    exact(record, ("points",), what="smallest")
    k = size - 1
    subsets = list(combinations(range(len(ids)), k))
    require(len(subsets) <= MAX_SUBSETS, "the exhaustive check exceeds 4,096 subsets")
    points = record["points"]
    require(isinstance(points, list) and len(points) == len(subsets), "one point per subset, in order")
    for rows, raw in zip(subsets, points):
        require(not residual(A, b, list(rows), point(raw, n)), f"subset {[ids[i] for i in rows]} is not feasible")
    return {"cardinality": size, "subsets_checked": len(subsets)}


def check_repair(A, b, ids, position, protected, record, n):
    exact(record, ("mode", "locations", "verdict"), what="repair")
    require(record["mode"] == "rhs_one", "unknown repair mode")
    editable = [r for r in ids if r not in protected]
    locations = record["locations"]
    require(isinstance(locations, list) and [loc.get("id") for loc in locations] == editable,
            "every editable row is covered once, in input order")
    everything = list(range(len(ids)))
    repaired = []
    for loc in locations:
        i = position[loc["id"]]
        rest = [k for k in everything if k != i]
        if loc.get("status") == "excluded":
            exact(loc, ("id", "status", "witness"), what="exclusion")
            left_witness(A, b, multiplier(loc["witness"], position), rest)
            continue
        require(loc.get("status") == "repairable", "a location is excluded or repairable")
        exact(loc, ("id", "status", "point", "value", "uniqueness"), what="repair location")
        x = point(loc["point"], n)
        require(not residual(A, b, rest, x), f"the point for {loc['id']} misses another row")
        value = sum((a * v for a, v in zip(A[i], x)), Fraction(0))
        require(rational(loc["value"]) == value, f"the value for {loc['id']} is not a_i x")
        require(value != b[i], f"row {loc['id']} is already satisfied")
        u = loc["uniqueness"]
        if u.get("kind") == "row_span":
            exact(u, ("kind", "lambda"), what="row-span witness")
            lam = {} if u["lambda"] == [] else multiplier(u["lambda"], position)
            require(i not in lam, "the row-span witness uses the edited row")
            for j in range(n):
                require(sum((lam[k] * A[k][j] for k in lam), Fraction(0)) == A[i][j],
                        f"lambda A_rest differs from row {loc['id']}")
            require(sum((lam[k] * b[k] for k in lam), Fraction(0)) == value, "lambda b_rest differs from the value")
            repaired.append((loc["id"], value, "unique"))
        else:
            exact(u, ("kind", "second_point"), what="free witness")
            require(u["kind"] == "free", "uniqueness is row_span or free")
            x2 = point(u["second_point"], n)
            require(not residual(A, b, rest, x2), "the second point misses another row")
            other = sum((a * v for a, v in zip(A[i], x2)), Fraction(0))
            require(other != value, "the second point forces the same value")
            repaired.append((loc["id"], value, "free"))
    for name, value, _ in repaired:  # replay each repaired original system
        i = position[name]
        fixed = list(b)
        fixed[i] = value
        loc = next(loc for loc in locations if loc["id"] == name)
        require(not residual(A, fixed, everything, point(loc["point"], n)), f"the repaired system for {name} fails")
    if not editable:
        verdict = "no_allowed_repair"
    elif not repaired:
        verdict = "no_allowed_repair"
    elif len(repaired) == 1 and repaired[0][2] == "unique":
        verdict = "unique_repair"
    else:
        verdict = "alternatives"
    require(record["verdict"] == verdict, f"the verdict is {verdict}, not {record['verdict']}")
    return {"verdict": verdict, "repairs": [[r, text(v), kind] for r, v, kind in repaired],
            "excluded": [loc["id"] for loc in locations if loc["status"] == "excluded"]}


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    import hashlib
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
    except (Rejected, json.JSONDecodeError, KeyError, TypeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
