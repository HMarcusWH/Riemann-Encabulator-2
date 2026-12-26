"""Independent check of the conditional disjoint-translate rank test (issue #52, B11).

Standard library only; every check is explicit, so -O changes nothing. Run from the
repository root:

    python3 -IB verification/check_translate_rank.py case CASE.json
    python3 -IB verification/check_translate_rank.py residues P N

**rank_only.** A case gives a finite rational matrix A (known boundaries and base chains
in a common row basis) and the translate matrix T_n, with n translates of each input in
translate-major, then input-major, order. The checker replays
r_n = rank [A | T_n] - rank A exactly. A witness T_n = A X + L Y with at most n - 1
columns in L proves r_n <= columns(L), an upper bound only. For one input a nonzero
vector a with T_n a = A x is a dependence and proves r_n <= n - 1; for several inputs a
dependence alone proves nothing about each input.

**Conclusions.** The conclusion is a matrix statement. The implication "upper bound
strictly below n across the whole batch => the classes come from the base field" holds only under
the comparison hypotheses of BS CLOSURE sections 3-4. Those are returned as open
obligations, never as passed checks. r_n >= n is inconclusive: A may be incomplete.

**chain_pilot.** Turning actual higher Chow chains into A and T_n needs audited charts,
face tables, flat pullbacks and substitutions. RE2 has no audited encoder yet, so every
chain pilot is refused with the missing obligations named.

**residues P N.** The wrong-degree control {t, x1} in H^2_2: in characteristic P each
prime t + u^j, j = 1..N, detects only its own translate, with residue -[x1]. The checker
computes the valuation of every translate at every prime and returns the diagonal
pattern. The control is refused by the degree-one production rule.
"""
from fractions import Fraction
import json
from pathlib import Path
import sys

CLOSURE_HYPOTHESES = [
    "compatible chain comparison with the cycle model (BS CLOSURE section 3)",
    "localization sequence and residue naturality (BS CLOSURE section 3)",
    "injectivity under purely transcendental extension (BS CLOSURE section 4)",
    "disjointness of the translates of non-base residue supports (BS CLOSURE section 4)",
]


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def rational(v):
    require(isinstance(v, (int, str)) and not isinstance(v, bool), "entries are integers or rational strings")
    return Fraction(v)


def columns_of(doc, rows=None):
    """encabulator/sparse-matrix-v1 to a list of {row: Fraction} columns."""
    require(isinstance(doc, dict) and doc.get("format") == "encabulator/sparse-matrix-v1", "matrices are sparse-matrix-v1")
    m, n = doc["rows"], doc["columns"]
    require(type(m) is int and type(n) is int and m >= 0 and n >= 0, "bad shape")
    require(rows is None or m == rows, "the matrices have different row counts")
    out, seen = [dict() for _ in range(n)], set()
    for i, j, v in doc["entries"]:
        require(type(i) is int and type(j) is int and 0 <= i < m and 0 <= j < n, "index out of range")
        require((i, j) not in seen, "repeated entry")
        seen.add((i, j))
        q = rational(v)
        require(q != 0, "zero entries are not stored")
        out[j][i] = q
    return m, out


def rank(columns):
    basis, count = {}, 0
    for col in columns:
        v = dict(col)
        for p in sorted(basis):
            f = v.get(p)
            if f:
                for k, x in basis[p].items():
                    v[k] = v.get(k, 0) - f * x
                v = {k: x for k, x in v.items() if x}
        if v:
            p = min(v)
            basis[p] = {k: x / v[p] for k, x in v.items()}
            count += 1
    return count


def combine(columns, coefficients, rows):
    out = {}
    for j, c in coefficients.items():
        require(0 <= j < len(columns), "coefficient index out of range")
        for i, v in columns[j].items():
            out[i] = out.get(i, 0) + c * v
    return {i: v for i, v in out.items() if v}


def sparse_vector(pairs):
    out = {}
    for j, v in pairs:
        require(type(j) is int and j not in out, "sparse vectors use unique integer indices")
        q = rational(v)
        require(q != 0, "zero entries are not stored")
        out[j] = q
    return out


def check_case(doc):
    require(isinstance(doc, dict) and doc.get("format") == "encabulator/translate-rank-case-v1", "unknown case format")
    allowed = {"format", "mode", "n", "inputs", "A", "T", "witness", "dependence", "allow_conditional"}
    require(set(doc) <= allowed and {"format", "mode", "n", "inputs", "A", "T"} <= set(doc), "unknown or missing fields")
    require(type(doc.get("allow_conditional", False)) is bool, "conditional mode requires a boolean")
    if doc["mode"] == "chain_pilot":
        return {"status": "blocked", "conclusion": None,
                "open_obligations": ["audited chart and face tables for the inputs",
                                     "flat pullback and substitution t -> t + u^j on cycles",
                                     "admissibility and proper intersection of every chain",
                                     *CLOSURE_HYPOTHESES]}
    require(doc["mode"] == "rank_only", "mode is rank_only or chain_pilot")
    n, inputs = doc["n"], doc["inputs"]
    require(type(n) is int and n >= 1 and type(inputs) is int and inputs >= 1, "n and inputs are positive integers")
    rows, A = columns_of(doc["A"])
    _, T = columns_of(doc["T"], rows)
    require(len(T) == n * inputs, "T_n needs n columns per input, translate-major")
    rank_a = rank(A)
    r_n = rank(A + T) - rank_a
    result = {"n": n, "inputs": inputs, "rank_A": rank_a, "r_n": r_n, "bounds": []}
    if "witness" in doc:
        w = doc["witness"]
        require(isinstance(w, dict) and set(w) == {"X", "L", "Y"}, "a witness has X, L and Y")
        _, L = columns_of(w["L"], rows)
        require(len(L) < n, "a translate upper-bound witness must have fewer than n columns")
        X = [sparse_vector(c) for c in w["X"]]
        Y = [sparse_vector(c) for c in w["Y"]]
        require(len(X) == len(T) == len(Y), "X and Y give one column per column of T_n")
        for j in range(len(T)):
            total = combine(A, X[j], rows)
            for k, v in combine(L, Y[j], rows).items():
                total[k] = total.get(k, 0) + v
            total = {k: v for k, v in total.items() if v}
            require(total == T[j], f"T_n differs from A X + L Y in column {j}")
        result["bounds"].append({"route": "factorization", "r_n_at_most": len(L)})
    if "dependence" in doc:
        dep = doc["dependence"]
        require(isinstance(dep, dict) and set(dep) == {"a", "x"}, "a dependence has a and x")
        a, x = sparse_vector(dep["a"]), sparse_vector(dep["x"])
        require(a, "a zero dependence proves nothing")
        require(combine(T, a, rows) == combine(A, x, rows), "T_n a differs from A x")
        if inputs == 1:
            result["bounds"].append({"route": "single_input_dependence", "r_n_at_most": n - 1})
        else:
            result["bounds"].append({"route": "batch_dependence", "r_n_at_most": None,
                                     "note": "a dependence among several inputs does not bound each input"})
    for bound in result["bounds"]:
        if bound["r_n_at_most"] is not None:
            require(r_n <= bound["r_n_at_most"], "a verified bound is below the exact rank")
    # Each non-base direction contributes n independent translates, even for a batch.
    if r_n < n:
        conditional = {"implication": "the supplied classes come from the base field",
                       "hypotheses": CLOSURE_HYPOTHESES, "status": "conditional"}
        result["conclusion"] = conditional if doc.get("allow_conditional") else "matrix_only"
        if not doc.get("allow_conditional"):
            result["open_obligations"] = CLOSURE_HYPOTHESES
    else:
        result["conclusion"] = "inconclusive"
    result["status"] = "replayed"
    return result


def residues(p, n):
    """Valuations of t + u^j at the prime t + u^k over F_p(u), and the residue pattern of {t + u^j, x1}."""
    require(p in (2, 3, 5, 7) and 1 <= n <= 12, "a small prime and n up to 12")

    def at_prime(j, k):
        # Substitute t = -u^k: the value u^j - u^k vanishes in F_p[u] exactly when j = k.
        value = {j: 1}
        value[k] = (value.get(k, 0) - 1) % p
        return 1 if not any(c % p for c in value.values()) else 0
    pattern = [[(-1 if at_prime(j, k) else 0) for j in range(1, n + 1)] for k in range(1, n + 1)]
    require(all(pattern[k][j] == (-1 if j == k else 0) for j in range(n) for k in range(n)),
            "a translate is detected at a prime other than its own")
    return {"characteristic": p, "n": n, "residue_of_x1": pattern, "production_rule": "refused: degree 2, weight 2"}


def main(argv):
    try:
        if argv[:1] == ["case"] and len(argv) == 2:
            result = check_case(json.loads(Path(argv[1]).read_bytes()))
        elif argv[:1] == ["residues"] and len(argv) == 3:
            result = residues(int(argv[1]), int(argv[2]))
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (Rejected, KeyError, TypeError, ValueError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
