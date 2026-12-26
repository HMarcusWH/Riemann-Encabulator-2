"""Propose fillings of the corrected nine-sum cycle by degree-three pencils (issue #52, B6-B8).

The proposer for the elliptic pencil family of Beilinson-Soule PR 11. It enumerates the
disjoint equal-sum triples of [-r, r] (B6, `cubic_pencils_221_v1`), builds each five-chain
L(X, Y, w) and its four-times block totals, lifts a projected solution through the
fixed-sum moves and a final cone (B7), and scores every choice of auxiliary marks for a
fixed projected solution (B8). Standard library only; every check is explicit, so -O
changes nothing. Nothing here is a proof: verification/check_pencils.py, which shares no
code with this module, replays every chain it writes.

    python3 -B companions/discovery/pencil_search.py lift --pencils 22,26,34,35 \\
        --weights -1,-1,-1,-1 --marks 2,-1,3,0 --out CHAIN.json
    python3 -B companions/discovery/pencil_search.py scan --pencils 22,26,34,35 \\
        --weights -1,-1,-1,-1 [--limit N] --out SCAN.json
    python3 -B companions/discovery/pencil_search.py discover --linear PATH/encabulator-linear \\
        [--radius 4] --out NEW_DIR
    python3 -B companions/discovery/pencil_search.py export --marks 2,-1,3,0 \\
        --linear PATH/encabulator-linear --out NEW_DIR

`discover` reads no archived data: it enumerates the pencils, solves the projected
system natively, lifts the solution with w = r + 1, solves the full system and publishes
both, checked by verification/check_pencils.py. `export` publishes a fresh directory with chain.json, matrix.json, target.json, a native
solve.json and manifest.json through encabulator_mcp.linear_export: it stages beside
NEW_DIR, reopens every file, replays the solve with `encabulator-linear check`, runs
verification/check_pencils.py and verification/check_linear.py on the reopened files,
and publishes with one no-replace rename.

`scan` visits the product of the allowed marks of each pencil (every integer in [-5, 5]
outside its two triples) in lexicographic order and scores each lift by (collected
terms, union rows, marks). `--limit` stops after N assignments; the result then records
an incumbent and an upper bound only, never a minimum.
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import sys

RADIUS = 4


class Failed(ValueError):
    """A construction step did not produce what the next step needs."""


def need(ok, why):
    if not ok:
        raise Failed(why)


def parity(seq):
    inversions = 0
    for i, a in enumerate(seq):
        for b in seq[i + 1:]:
            need(a != b, "repeated mark")
            inversions += a > b
    return -1 if inversions & 1 else 1


class Chain(dict):
    """Sparse rational combination of labelled cells; zero coefficients are removed."""

    def put(self, key, value):
        value += self.get(key, 0)
        if value:
            self[key] = value
        else:
            self.pop(key, None)

    def add(self, other, scale=1):
        for key, value in other.items():
            self.put(key, scale * value)
        return self

    def oriented(self, family, data, marks, value):
        """Add value times the cell with marks in the given order."""
        self.put((family, data, tuple(sorted(marks))), parity(marks) * value)


def evaluation_label(t, p, U):
    q = sum(U) - p
    need(t not in U, "evaluation point among the marks")
    best = min((t, p), (t, q))
    if p == q:
        lo = 0
        hi = len(U) - 1
        while lo < hi:  # two distinct marks summing to p, by a sorted two-pointer scan
            total = U[lo] + U[hi]
            if total == p:
                best = min(best, (p - t, p))
                break
            lo, hi = (lo + 1, hi) if total < p else (lo, hi - 1)
    return best


def boundary_of(key):
    """Signed four-faces of one five-cell (issue #52 B7 face table)."""
    family, data, S = key
    out = []
    for i, x in enumerate(S):
        e = 1 - 2 * (i & 1)
        U = S[:i] + S[i + 1:]
        if family == "P":
            X, Y, w = data
            if x == w:
                m = sum(X)
                out.append((("J", evaluation_label(sum(U) - m, sum(u for u in U if u in X), U), U), -e))
                out.append((("R", data, U), e))
            else:
                out.append((("P", data, U), -e))
                rest = tuple(u for u in (X if x in X else Y) if u != x)
                out.append((("T", rest, U), e))
        elif family == "Q":
            t, p = data
            if x == t:
                out.append((("J", evaluation_label(t, p, U), U), -e))
            else:
                for other in (sum(U) - t - p, p - x):
                    out.append((("T", (min(t, other), max(t, other)), U), e))
        elif family == "R":
            X, Y, w = data
            out.append((("R", data, U), -e))
            out.append((("F", sum(X) - w - x, U), e))
        elif family == "T":
            out.append((("T", data, U), -e))
            if x != data[0] and x != data[1]:
                out.append((("F", data[0] + data[1] - x, U), e))
        else:
            need(family == "F", f"unknown family {family}")
            out.append((("F", data, U), -e))
    return out


_FACES = {}


def d(chain):
    """The differential, caching the faces of each cell."""
    result = Chain()
    for key, value in chain.items():
        faces = _FACES.get(key)
        if faces is None:
            faces = _FACES[key] = boundary_of(key)
        for face, sign in faces:
            result.put(face, sign * value)
    return result


# --- The corrected target ---------------------------------------------------------------

def laurent_terms():
    """Expand F = (X1 X2 X3)^2 T^-4 prod_I (T - X_I^-1) det(X_i^j - X_i^-j) as {(T, X1, X2, X3): c}."""
    poly = {(-4, 2, 2, 2): 1}
    for mask in product((0, 1), repeat=3):
        nxt = defaultdict(int)
        for (t, *x), v in poly.items():
            nxt[(t + 1, *x)] += v
            nxt[(t, *(a - b for a, b in zip(x, mask)))] -= v
        poly = {k: v for k, v in nxt.items() if v}
    det = defaultdict(int)
    for perm in ((1, 2, 3), (1, 3, 2), (2, 1, 3), (2, 3, 1), (3, 1, 2), (3, 2, 1)):
        for signs in product((1, -1), repeat=3):
            det[tuple(s * j for s, j in zip(signs, perm))] += parity(perm) * signs[0] * signs[1] * signs[2]
    out = defaultdict(int)
    for (t, *x), u in poly.items():
        for e, v in det.items():
            if v:
                out[(t, *(a + b for a, b in zip(x, e)))] += u * v
    return {k: v for k, v in out.items() if v}


def target():
    """c + h_0(R c) in five-cell row labels: T(a, b; S) and F(t; S) four-faces."""
    z = Chain()
    low = Chain()
    for (s, a, b, x), v in laurent_terms().items():
        y = s - x
        if not min(a, s - a) < min(b, s - b) < x < y:
            continue
        z.oriented("T", (min(a, b), max(a, b)), (a, b, x, y), v)
        # R C(a, b; x, y) = F(a + b - x; a, b, y) - F(a + b - y; a, b, x).
        low.oriented("F", a + b - x, (a, b, y), v)
        low.oriented("F", a + b - y, (a, b, x), -v)
    for (_, t, marks), v in low.items():
        if 0 not in marks:
            z.oriented("F", t, (0,) + marks, v)
    return z


# --- Projection and pencils -------------------------------------------------------------

def normal_coordinates(z):
    c = Chain()
    for (family, data, marks), v in z.items():
        if family == "F":
            continue
        need(family == "T" and len(marks) == 4 and data[0] < data[1] and data[0] in marks and data[1] in marks,
             f"not a normal cycle at {(family, data, marks)}")
        x, y = [m for m in marks if m not in data]
        c.put((data[0], data[1], x, y), parity((data[0], data[1], x, y)) * v)
    return c


def totals(z):
    """Four times the block totals of a normal cycle, keeping auxiliary orbits."""
    out = Chain()
    for (a, b, x, y), v in normal_coordinates(z).items():
        s = x + y
        oriented = ((a, s - a), (b, s - b), (x, y))
        orbits = tuple(tuple(sorted(p)) for p in oriented)
        need(len(set(orbits)) == 3 and all(p != q for p, q in orbits), "degenerate orbit")
        out.put((s, tuple(sorted(orbits))), parity(orbits) * parity(oriented[0]) * parity(oriented[1]) * v)
    return out


def pencils(radius=RADIUS):
    """cubic_pencils_221_v1: (X, Y) with X visited lexicographically and Y earlier of its sum."""
    seen = defaultdict(list)
    out = []
    for X in combinations(range(-radius, radius + 1), 3):
        out.extend((X, Y) for Y in seen[sum(X)] if set(X).isdisjoint(Y))
        seen[sum(X)].append(X)
    return out


_LIFTS = {}


def lift(X, Y, w):
    """L(X, Y, w): P(w ^ dX ^ dY) - sum Q + R(X ^ dY), then the first-root normalization."""
    key = (X, Y, w)
    if key in _LIFTS:
        return _LIFTS[key]
    need(len(set(X + Y + (w,))) == 7 and sum(X) == sum(Y), "not a pencil")
    m = sum(X)
    L = Chain()
    for i in range(3):
        U = X[:i] + X[i + 1:]
        for j in range(3):
            V = Y[:j] + Y[j + 1:]
            sign = 1 - 2 * ((i + j) & 1)
            L.oriented("P", key, (w,) + U + V, sign)
            t = sum(U) + sum(V) - m
            L.oriented("Q", (t, sum(U)), (t,) + U + V, -sign)
    for j in range(3):
        L.oriented("R", key, X + Y[:j] + Y[j + 1:], 1 - 2 * (j & 1))
    for (family, roots, S), v in d(L).items():
        need(family in ("T", "F"), f"the pencil leaves {family} faces")
        if family == "T" and roots[0] not in S:
            L.oriented("T", roots, (roots[0],) + S, v)
    _LIFTS[key] = L
    return L


def projected_system(radius=RADIUS, w=None):
    w = radius + 1 if w is None else w
    params = pencils(radius)
    columns = [totals(d(lift(X, Y, w))) for X, Y in params]
    rhs = totals(target())
    rows = sorted(set(rhs).union(*columns))
    return params, columns, rhs, rows


def fixed_sum(residual):
    """Fill a normal cycle with zero block totals by (2,0,-2) and (-2,2,0) moves, then cone at 0."""
    need(not totals(residual), "the residual has nonzero block totals")
    c = normal_coordinates(residual)
    blocks = set()
    for a, b, x, y in c:
        s = x + y
        blocks.add((s, tuple(sorted((tuple(sorted((a, s - a))), tuple(sorted((b, s - b))), (x, y))))))
    out = Chain()
    for s, triple in sorted(blocks):
        slots = []
        for i in range(3):
            (a, _), (b, _), (x, y) = triple[i:] + triple[:i]
            slots.append(parity((a, b)) * c.get((min(a, b), max(a, b), x, y), 0))
        need(sum(slots) == 0, "the slots of a block do not sum to zero")
        for i, amount in enumerate((-slots[2], slots[1])):
            (t, u), A, B = triple[i:] + triple[:i]
            out.oriented("Q", (t, s), (t,) + A + B, Fraction(amount, 2))
            out.oriented("Q", (u, s), (u,) + A + B, -Fraction(amount, 2))
    rest = Chain(residual).add(d(out), -1)
    for (family, t, S), v in rest.items():
        need(family == "F", "a non-F remainder after the fixed-sum moves")
        if 0 not in S:
            out.oriented("F", t, (0,) + S, -v)
    return out


def assemble(z, choices):
    """Y = sum weight * L(X, Y, mark), then the fixed-sum lift of the remainder."""
    Y0 = Chain()
    for (X, Y, mark), weight in choices:
        Y0.add(lift(X, Y, mark), weight)
    rest = Chain(z).add(d(Y0), -1)
    chain = Y0.add(fixed_sum(rest))
    need(d(chain) == z, "the lift does not bound the target")
    return chain


def encode(chain):
    def plain(x):
        return [plain(i) for i in x] if isinstance(x, tuple) else x
    rows = [[f, plain(data), list(S), str(v)] for (f, data, S), v in sorted(chain.items())]
    return (json.dumps(rows, separators=(",", ":")) + "\n").encode()


def union_rows(z, chain):
    rows = set(z)
    for key in chain:
        rows.update(face for face, _ in boundary_of(key))
    return rows


def full_system(z, chain):
    """Rows: z and every individual column support, sorted. Columns: chain labels in order."""
    labels = sorted(chain)
    columns = [d(Chain({k: 1})) for k in labels]
    rows = sorted(set(z).union(*columns))
    index = {r: i for i, r in enumerate(rows)}

    def text(v):
        v = Fraction(v)
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(labels),
              "entries": sorted([index[r], j, text(v)] for j, col in enumerate(columns) for r, v in col.items())}
    rhs = {"format": "encabulator/sparse-vector-v1", "length": len(rows),
           "entries": sorted([index[k], text(v)] for k, v in z.items())}
    return labels, matrix, rhs


def projected_documents(radius=RADIUS, w=None):
    """Candidates, projected matrix and target, built from definitions alone."""
    w = radius + 1 if w is None else w
    params, columns, rhs, rows = projected_system(radius, w)
    index = {r: i for i, r in enumerate(rows)}

    def text(v):
        v = Fraction(v)
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    candidates = {"format": "encabulator/pencil-candidates-v1", "enumerator": "cubic_pencils_221_v1",
                  "parameters": {"radius": radius, "w": w}, "count": len(params), "exhausted": True,
                  "candidates": [[list(X), list(Y)] for X, Y in params]}
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns),
              "entries": sorted([index[r], j, text(v)] for j, col in enumerate(columns) for r, v in col.items())}
    target = {"format": "encabulator/sparse-vector-v1", "length": len(rows),
              "entries": sorted([index[k], text(v)] for k, v in rhs.items())}
    return params, candidates, matrix, target


def _solve_in(bundle, prefix, linear, timeout):
    """Native solve of PREFIX/matrix.json and PREFIX/target.json, replayed natively from disk."""
    from encabulator_mcp.linear_export import ExportFailed
    args = [bundle.path(prefix + "matrix.json"), bundle.path(prefix + "target.json")]
    summary = json.loads(bundle.run([linear, "solve", *args, "--out", bundle.path(prefix + "solve.json")],
                                    timeout, prefix + "solve"))
    bundle.adopt(prefix + "solve.json")
    native = json.loads(bundle.run([linear, "check", bundle.path(prefix + "solve.json"), *args], timeout,
                                   prefix + "check"))
    if native.get("checked") is not True or native.get("replay") != summary.get("replay"):
        raise ExportFailed("verify", "the native replay of the reopened solve disagrees", prefix + "solve.json")
    return native["replay"], bundle.read_json(prefix + "solve.json")


def discover(destination, linear, radius=RADIUS, w=None, timeout=600):
    """B6 then B7 without archived data: enumerate, solve the projection, lift, solve in full, publish."""
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "companions" / "mcp" / "src"))
    from encabulator_mcp.linear_export import Bundle, ExportFailed, canonical_json, sha256
    params, candidates, matrix, target_doc = projected_documents(radius, w)
    w = candidates["parameters"]["w"]
    z = target()
    with Bundle(destination, {"producer": "pencil_search.py discover", "radius": radius, "w": w}) as bundle:
        bundle.write("candidates.json", canonical_json(candidates))
        bundle.write("projected/matrix.json", canonical_json(matrix))
        bundle.write("projected/target.json", canonical_json(target_doc))
        replay, cert = _solve_in(bundle, "projected/", linear, timeout)
        if replay.get("verdict") != "solution":
            raise ExportFailed("verify", "the pencils do not reach the projected target", "projected/solve.json")
        weights = [(j, Fraction(v)) for j, v in cert["certificate"]["solution"]]
        chain = assemble(z, [((*params[j], w), a) for j, a in weights])
        _, full_matrix, full_target = full_system(z, chain)
        bundle.write("chain.json", encode(chain))
        bundle.write("matrix.json", canonical_json(full_matrix))
        bundle.write("target.json", canonical_json(full_target))
        full_replay, _ = _solve_in(bundle, "", linear, timeout)
        if full_replay.get("verdict") != "solution":
            raise ExportFailed("verify", "the full solve is not a solution", "solve.json")
        checker = root / "verification" / "check_pencils.py"
        independent = json.loads(bundle.run([sys.executable, "-IB", checker, "discovery", bundle.stage], timeout,
                                            "check_pencils"))
        if independent.get("checked") is not True:
            raise ExportFailed("verify", "the independent replay rejected the discovery")
        manifest = {"format": "encabulator/linear-export-v1", "request": bundle.request,
                    "files": {n: bundle.written[n] for n in sorted(bundle.written)},
                    "checks": [{"checker": "encabulator-linear check", "replay": {"projected": replay, "full": full_replay}},
                               {"checker": "verification/check_pencils.py discovery",
                                "replay": {k: v for k, v in independent.items() if k != "checked"}}]}
        bundle.write("manifest.json", canonical_json(manifest))
        bundle.publish()
        return manifest, sha256(canonical_json(manifest))


def export(chain, z, destination, linear, timeout=600):
    """Publish chain, full system, native solve and manifest as one checked fresh bundle."""
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "companions" / "mcp" / "src"))
    from encabulator_mcp.linear_export import Bundle, ExportFailed, canonical_json, sha256
    labels, matrix, rhs = full_system(z, chain)
    request = {"producer": "companions/discovery/pencil_search.py export", "terms": len(chain)}
    with Bundle(destination, request) as bundle:
        bundle.write("chain.json", encode(chain))
        bundle.write("matrix.json", canonical_json(matrix))
        bundle.write("target.json", canonical_json(rhs))
        args = [bundle.path("matrix.json"), bundle.path("target.json")]
        summary = json.loads(bundle.run([linear, "solve", *args, "--out", bundle.path("solve.json")], timeout, "solve"))
        bundle.adopt("solve.json")
        if bundle.read("chain.json") != encode(chain) or bundle.read_json("matrix.json") != matrix:
            raise ExportFailed("read back", "a staged operand differs from the request")
        if summary.get("replay", {}).get("verdict") != "solution":
            raise ExportFailed("verify", "the native solve is not a solution", "solve.json")
        native = json.loads(bundle.run([linear, "check", bundle.path("solve.json"), *args], timeout, "native check"))
        if native.get("checked") is not True or native.get("replay") != summary.get("replay"):
            raise ExportFailed("verify", "the native replay of the reopened solve disagrees", "solve.json")
        checker = root / "verification" / "check_pencils.py"
        independent = json.loads(bundle.run([sys.executable, "-IB", checker, "bundle", bundle.stage], timeout,
                                            "check_pencils"))
        if independent.get("checked") is not True or independent.get("terms") != len(chain):
            raise ExportFailed("verify", "the independent pencil replay rejected the bundle")
        manifest = {"format": "encabulator/linear-export-v1", "request": request,
                    "files": {n: bundle.written[n] for n in sorted(bundle.written)},
                    "checks": [{"checker": "encabulator-linear check", "replay": native["replay"]},
                               {"checker": "verification/check_pencils.py bundle",
                                "replay": {k: v for k, v in independent.items() if k != "checked"}}]}
        bundle.write("manifest.json", canonical_json(manifest))
        bundle.verify_inventory()
        bundle.publish()
        return manifest, sha256(canonical_json(manifest))


def allowed_marks(X, Y, span=5):
    return [m for m in range(-span, span + 1) if m not in X and m not in Y]


SCAN_POLICY = {"rule": "elliptic-fill-v1: prepend the first root, fixed sum, cone at 0",
               "cost_order": ["terms", "rows", "marks"], "enumeration": "lexicographic product of the mark domains"}


def _digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def scan_binding(z, selected, weights, domains):
    """Digests that a resume cursor is bound to: the input and the scoring policy."""
    params = pencils()
    data = {"target_sha256": hashlib.sha256(encode(z)).hexdigest(),
            "pencils": [[list(params[i][0]), list(params[i][1])] for i in selected],
            "weights": [str(Fraction(w)) for w in weights], "domains": domains}
    return {"input_sha256": _digest(data), "policy_sha256": _digest(SCAN_POLICY)}


def scan(z, selected, weights, limit=None, resume=None):
    """Score assignments of auxiliary marks for a fixed projected solution.

    `limit` is the ordinal at which the run stops (the budget). An incomplete result carries
    a cursor bound to the input and policy digests; passing that result back as `resume`
    continues from the cursor. A resume with another input or policy is refused. The
    incumbent of an interrupted run is kept, and it is only an upper bound.
    """
    params = pencils()
    _, columns, _, _ = projected_system()
    domains = []
    for i in selected:
        X, Y = params[i]
        marks = allowed_marks(X, Y)
        for m in marks:
            need(totals(d(lift(X, Y, m))) == columns[i], f"pencil {i} with mark {m} changes its projection")
        domains.append(marks)
    binding = scan_binding(z, selected, weights, domains)
    records, start = [], 0
    if resume is not None:
        cursor = resume.get("cursor")
        need(isinstance(cursor, dict), "only an incomplete scan with a cursor can be resumed")
        need(cursor.get("input_sha256") == binding["input_sha256"], "the resume cursor belongs to another input")
        need(cursor.get("policy_sha256") == binding["policy_sha256"], "the resume cursor belongs to another policy")
        records = [dict(r) for r in resume["records"]]
        start = cursor.get("next_ordinal")
        need(start == len(records) and [r["ordinal"] for r in records] == list(range(start)),
             "the resumed records do not end at the cursor")
    total = 1
    for dom in domains:
        total *= len(dom)
    for ordinal, marks in enumerate(product(*domains)):
        if ordinal < start:
            continue
        if limit is not None and ordinal >= limit:
            break
        choices = [((*params[i], m), w) for i, m, w in zip(selected, marks, weights)]
        chain = assemble(z, choices)
        records.append({"ordinal": ordinal, "marks": list(marks), "terms": len(chain),
                        "rows": len(union_rows(z, chain)), "chain_sha256": hashlib.sha256(encode(chain)).hexdigest()})
    best = min(((r["terms"], r["rows"], tuple(r["marks"])) for r in records), default=None)
    complete = len(records) == total
    ties = sum(1 for r in records if best and r["terms"] == best[0])
    out = {"assignments": total, "visited": len(records), "complete": complete,
           "domains": domains, "incumbent": {"terms": best[0], "rows": best[1], "marks": list(best[2])} if best else None,
           "term_ties": ties, "status": "minimum_in_domain" if complete else "upper_bound", "records": records}
    if not complete:
        out["cursor"] = dict(binding, next_ordinal=len(records))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("lift", "scan", "projected", "export", "discover"))
    ap.add_argument("--pencils", default="22,26,34,35")
    ap.add_argument("--weights", default="-1,-1,-1,-1")
    ap.add_argument("--marks")
    ap.add_argument("--limit", type=int, help="the ordinal at which a scan stops")
    ap.add_argument("--resume", type=Path, help="an incomplete scan to continue from its cursor")
    ap.add_argument("--radius", type=int, default=RADIUS)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--linear", help="the encabulator-linear binary, for export")
    a = ap.parse_args(argv)
    selected = [int(x) for x in a.pencils.split(",")]
    weights = [Fraction(x) for x in a.weights.split(",")]
    need(len(selected) == len(weights), "one weight per pencil")
    z = target()
    if a.command == "projected":
        params, columns, rhs, rows = projected_system()
        print(json.dumps({"rows": len(rows), "columns": len(columns),
                          "nonzeros": sum(len(c) for c in columns)}))
        return 0
    if a.command == "discover":
        need(a.out is not None and a.linear, "discover needs --out NEW_DIR and --linear")
        manifest, digest = discover(a.out, a.linear, a.radius)
        print(json.dumps({"published": str(a.out), "manifest_sha256": digest,
                          "checks": manifest["checks"][1]["replay"]}))
        return 0
    if a.command == "export":
        need(a.out is not None and a.linear, "export needs --out NEW_DIR and --linear")
        marks = [int(x) for x in a.marks.split(",")]
        params = pencils()
        chain = assemble(z, [((*params[i], m), w) for i, m, w in zip(selected, marks, weights)])
        manifest, digest = export(chain, z, a.out, a.linear)
        print(json.dumps({"published": str(a.out), "files": manifest["files"], "manifest_sha256": digest}))
        return 0
    if a.command == "lift":
        marks = [int(x) for x in a.marks.split(",")]
        params = pencils()
        chain = assemble(z, [((*params[i], m), w) for i, m, w in zip(selected, marks, weights)])
        data = encode(chain)
        summary = {"terms": len(chain), "rows": len(union_rows(z, chain)),
                   "chain_sha256": hashlib.sha256(data).hexdigest()}
        if a.out:
            with open(a.out, "xb") as stream:
                stream.write(data)
        print(json.dumps(summary))
        return 0
    resume = json.loads(a.resume.read_bytes()) if a.resume else None
    result = scan(z, selected, [w for w in weights], a.limit, resume)
    if a.out:
        with open(a.out, "x") as stream:
            json.dump(result, stream, separators=(",", ":"))
            stream.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "records"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
