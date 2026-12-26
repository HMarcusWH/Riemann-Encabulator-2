"""Reduce four-cycles of defect at most two in the DEFECT dictionary, with a replayable trace.

    python3 -B companions/discovery/cubical.py reduce PROBLEM.json --out TRACE.json
    python3 -B companions/discovery/cubical.py example NAME --out PROBLEM.json

Issue #52, B3. A problem is {"domain", "ordered_marks", "input_cycle"} with compact cells
["T", [a, b], [marks]] and ["F", t, [marks]]. The reducer follows DEFECT §3-§5:

1. **Root pairs.** For each root pair with a term that is not C(a, b; x, y), subtract the
   boundary of -T(a, b; h_a z), where h_a prepends a and a repeated mark gives zero. What
   remains for that pair is h_a partial z, made of C terms. The lower F terms are kept.
2. **Orbit blocks.** The C part is rebuilt from the three slots of each block. A block of
   total zero is filled by Q_t - Q_t' and Q_a - Q_b, the DEFECT (8) fillings, with
   coefficients -w_2/2 and w_1/2. Their faces and J_t = J_(s-t) are recorded as premises.
3. **Lower chain.** Each F label is contracted by a fresh mark with the minus sign.

A block with nonzero total stops the trace with a residual claim; nothing is zeroed by
declaration. verification/check_cubical.py replays every trace without this module.
"""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import importlib.util
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
PREMISES = [
    {"id": "defect3-q-faces", "statement": "DEFECT (8): the faces of the defect-three five-cube Q_t with ordered "
     "marks t, a, b, c, d; the modification at t splits", "source": "DEFECT.md#5-fixed-sum-cycles-bound-in-defect-three"},
    {"id": "j-face-identification", "statement": "DEFECT §5: the deletions J_t and J_(s-t) are the same oriented "
     "four-cube", "source": "DEFECT.md#5-fixed-sum-cycles-bound-in-defect-three"},
]
MIXED = ("a filling for blocks of nonzero total: DEFECT §5 fills fixed-sum cycles only, and SUMS separates at most "
         "eight sums")


def checker():
    spec = importlib.util.spec_from_file_location("_cubical_checker", ROOT / "verification" / "check_cubical.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


class Registry:
    """Cells declared once each, with the factor that converts a new presentation to the stored one."""

    def __init__(self, ck, space):
        self.ck, self.space, self.records, self.by_key, self.key_of = ck, space, [], {}, {}

    def cell(self, family, params, marks):
        marks = tuple(marks)
        if family == "F":
            key, sign = self.space.key("F", params, marks)
            parameters = {"t": params}
        elif family == "T":
            key, sign = self.space.key("T", params, marks)
            parameters = {"roots": sorted(params)}
        else:
            t, line = params
            s_marks, sign = self.space.sorted_marks(marks)
            key = (family, t, (min(line), max(line)), s_marks)
            parameters = {"t": t, "line": list(line)}
        if key in self.by_key:
            cid, stored = self.by_key[key]
            return cid, sign * stored
        cid = f"c{len(self.records)}"
        self.by_key[key] = (cid, sign)
        self.key_of[cid] = (key, sign)
        self.records.append({"id": cid, "degree": len(marks), "family": family, "parameters": parameters,
                             "orientation": sign, "marks": list(marks), "defect": self.ck.FILTRATION[family]})
        return cid, 1

    def present(self, key):
        """Register a canonical formal key in its sorted presentation."""
        if key[0] == "F":
            return self.cell("F", key[1], key[2])
        return self.cell("T", key[1], key[2])


def column(entries):
    merged = Counter()
    for cid, q in entries:
        merged[cid] += q
    return [[cid, text(q)] for cid, q in merged.items() if q]


def subtract_image(ck, space, r, entries, registry, geometric, ident):
    image = Counter()
    for cid, q in entries:
        key, orientation = registry.key_of[cid]
        for k, v in ck.boundary5(space, geometric, key).items():
            image[k] += orientation * q * v
    return ident.collect(ck.subtract(r, ident.collect(image)))


def reduce(problem):
    """A trace document for one input cycle, or ValueError with the reason it cannot be built."""
    ck = checker()
    for key in ("domain", "ordered_marks", "input_cycle"):
        if key not in problem:
            raise ValueError(f"the problem needs {key}")
    group = ck.Group(problem["domain"])
    space = ck.Space(group, problem["ordered_marks"])
    reg = Registry(ck, space)
    z_entries = []
    for cell, q in problem["input_cycle"]:
        family, params, marks = cell
        cid, factor = reg.cell(family, params, marks)
        z_entries.append((cid, factor * ck.rational(q)))
    z_cells = {r["id"]: (reg_key(reg, r["id"]), r["orientation"], r) for r in reg.records}
    z = ck.canonical_chain(z_cells, z_entries)
    if ck.boundary4(space, z):
        raise ValueError("the input is not a cycle: d4 z is not zero")
    geometric, ident = {}, ck.Identified()
    r, phases, faces, idents = dict(z), [], [], []
    # Phase 1: root pairs.
    steps = []
    pairs = sorted({k[1] for k in r if k[0] == "T" and not ck.is_c(k)})
    for roots in pairs:
        a = roots[0]
        if a not in space.rank:
            raise ValueError(f"root {a} is not a declared mark: enlarge the marks (R2) to prepend it")
        entries = []
        for k, v in sorted(r.items()):
            if k[0] == "T" and k[1] == roots and a not in k[2]:
                cid, factor = reg.cell("T", roots, (a,) + k[2])
                entries.append((cid, -v * factor))
        if entries:
            steps.append({"columns": column(entries)})
            r = subtract_image(ck, space, r, [(c, Fraction(q)) for c, q in steps[-1]["columns"]], reg, geometric, ident)
    phases.append({"id": "root_pairs", "steps": steps})
    bad = [k for k in r if k[0] == "T" and not ck.is_c(k)]
    if bad:
        raise ValueError(f"a surviving incompatible term {ck.jsonable(bad[0])}: the input is not a cycle")
    # Phase 2: orbit blocks.
    c = {k: v for k, v in r.items() if k[0] == "T"}
    claim = {"status": "reduced"}
    if c:
        report, slots, _ = ck.quadruple(space, c)
        if slots is None:
            raise ValueError("B_C c is not zero")
        steps, residual = [], []
        for s, pairs_, w in slots:
            if not any(w):
                continue
            if sum(w):
                residual.append((s, pairs_, w))
                continue
            alpha, beta = -w[2] / 2, w[1] / 2
            p0, p1, p2 = pairs_
            entries = []
            for coeff, (t, tp), line, other in ((alpha, p0, p1, p2), (beta, p1, p2, p0)):
                if not coeff:
                    continue
                for m in tuple(p0) + tuple(p1) + tuple(p2):
                    if m not in space.rank:
                        raise ValueError(f"mark {m} of a filling is not declared: enlarge the marks (R2)")
                for sign, root in ((1, t), (-1, tp)):
                    q_id, f = q_cell(ck, space, reg, root, line, other, faces, geometric)
                    entries.append((q_id, sign * coeff * f))
                j1, _ = reg.cell("J", (t, line), line + other)
                j2, _ = reg.cell("J", (tp, line), line + other)
                idents.append({"left": j1, "right": j2, "sign": 1, "evidence_ref": "j-face-identification"})
                ident.union(reg_key(reg, j1), reg_key(reg, j2), 1)
            steps.append({"columns": column(entries)})
            r = subtract_image(ck, space, r, [(cc, Fraction(q)) for cc, q in steps[-1]["columns"]], reg, geometric,
                               ident)
        phases.append({"id": "orbit_blocks", "steps": steps})
        if residual:
            claim = {"status": "residual", "missing_premise": MIXED, "blocks": None}
    else:
        phases.append({"id": "orbit_blocks", "steps": []})
    # Phase 3: the lower chain.
    if claim["status"] == "reduced":
        steps = []
        for t in sorted({k[1] for k in r}):
            w = {k: v for k, v in r.items() if k[1] == t}
            used = {m for k in w for m in k[2]}
            fresh = next((m for m in space.marks if m not in used), None)
            if fresh is None:
                claim = {"status": "residual", "missing_premise": "a fresh mark for the F cone: enlarge the marks (R2)",
                         "blocks": None}
                break
            entries = []
            for k, v in sorted(w.items()):
                cid, factor = reg.cell("F", t, (fresh,) + k[2])
                entries.append((cid, -v * factor))
            steps.append({"columns": column(entries)})
            r = subtract_image(ck, space, r, [(cc, Fraction(q)) for cc, q in steps[-1]["columns"]], reg, geometric,
                               ident)
        if claim["status"] == "reduced":
            phases.append({"id": "lower_chain", "steps": steps})
    doc = {
        "format": ck.FORMAT, "dictionary": ck.DICTIONARY, "source_refs": {"DEFECT": ck.SOURCE},
        "domain": problem["domain"], "group_law": "additive", "ordered_marks": problem["ordered_marks"],
        "cell_basis": reg.records, "filtration": ck.FILTRATION, "actions": "alternating-marks",
        "face_maps": {"formal": ck.DICTIONARY, "records": faces}, "identifications": idents,
        "premises": PREMISES if faces else [], "allowed_five_cells": ck.ALLOWED,
        "input_cycle": [[cid, text(q)] for cid, q in z_entries], "phases": phases, "claim": claim,
    }
    if claim["status"] == "residual":
        slots = ck.quadruple(space, {k: v for k, v in r.items() if k[0] == "T"})[1] if any(
            k[0] == "T" for k in r) else []
        claim["blocks"] = ck.residual_blocks(space, r, slots)["blocks"] if slots is not None else []
    return doc


def reg_key(reg, cid):
    return reg.key_of[cid][0]


def q_cell(ck, space, reg, t, line, other, faces, geometric):
    """Register Q_t with marks t, line, other, its J face and its ten face records."""
    marks = (t,) + tuple(line) + tuple(other)
    q_id, factor = reg.cell("Q", (t, line), marks)
    if factor != 1:
        raise ValueError("a Q cell was presented twice in different orders")
    if reg_key(reg, q_id) in geometric:
        return q_id, 1
    g = space.group
    s = g.add(*line)
    j_id, jf = reg.cell("J", (t, line), tuple(line) + tuple(other))
    records = [{"cell": q_id, "mark_index": 1, "side": "modify", "target": None, "sign": 0,
                "evidence_ref": "defect3-q-faces", "zero_rule": "split-restriction"},
               {"cell": q_id, "mark_index": 1, "side": "forget", "target": j_id, "sign": jf,
                "evidence_ref": "defect3-q-faces"}]
    for i in range(2, 6):
        x = marks[i - 1]
        rest = (t,) + tuple(m for m in marks[1:] if m != x)
        tid, tf = reg.cell("T", (t, g.sub(s, x)), rest)
        records.append({"cell": q_id, "mark_index": i, "side": "modify", "target": tid, "sign": tf,
                        "evidence_ref": "defect3-q-faces"})
        records.append({"cell": q_id, "mark_index": i, "side": "forget", "target": tid, "sign": -tf,
                        "evidence_ref": "defect3-q-faces"})
    faces.extend(records)
    ids = {q_id} | {r["target"] for r in records if r["target"]}
    cells = {r["id"]: (reg_key(reg, r["id"]), r["orientation"], r) for r in reg.records if r["id"] in ids}
    authorized = {p["id"]: p for p in PREMISES}
    table, _ = ck.faces(space, cells, authorized, {"formal": ck.DICTIONARY, "records": records})
    geometric.update(table)
    return q_id, 1


def thin(trace):
    """A flat witness on an independent subset of the trace's columns, solved again.

    The boundaries of the used five-cells are collected under the identifications. A greedy
    exact elimination keeps an independent subset spanning them, and the input is solved on
    that subset. The cost is at most the rank. The checker replays the result as a flat claim.
    """
    ck = checker()
    space, authorized, cells = ck.read(trace)
    geometric, _ = ck.faces(space, cells, authorized, trace["face_maps"])
    ident, _ = ck.identify(space, cells, authorized, trace["identifications"])
    z = ck.canonical_chain(cells, ck.coefficients(cells, trace["input_cycle"], "the input"))
    used = []
    columns = [c for phase in trace["phases"] for step in phase["steps"] for c in step["columns"]]
    if trace["claim"]["status"] == "flat":
        columns = trace["claim"]["chain"]
    for cid, _ in columns:
        if cid not in used:
            used.append(cid)
    basis, combos, pivots = [], [], []
    for index, cid in enumerate(used):
        key = cells[cid][0]
        vec = dict(ident.collect(ck.boundary5(space, geometric, key)))
        combo = {index: Fraction(1)}
        vec, combo = _reduce(vec, combo, basis, combos, pivots)
        if vec:
            pivot = min(vec, key=repr)
            basis.append(vec)
            combos.append(combo)
            pivots.append(pivot)
    rest, combo = _reduce(dict(z), {}, basis, combos, pivots)
    if rest:
        raise ValueError("the input is not in the span of the trace's columns")
    chain = []
    for index, q in sorted(combo.items()):
        if q:
            cid = used[index]
            chain.append([cid, text(-q * cells[cid][1])])
    flat = dict(trace, phases=[], claim={"status": "flat", "chain": chain})
    return flat, {"columns": len(used), "rank": len(basis), "support": len(chain)}


def _reduce(vec, combo, basis, combos, pivots):
    vec, combo = dict(vec), dict(combo)
    for b, c, p in zip(basis, combos, pivots):
        f = vec.get(p)
        if not f:
            continue
        f = f / b[p]
        for k, v in b.items():
            x = vec.get(k, 0) - f * v
            if x:
                vec[k] = x
            else:
                vec.pop(k, None)
        for k, v in c.items():
            x = combo.get(k, 0) - f * v
            if x:
                combo[k] = x
            else:
                combo.pop(k, None)
    return vec, combo


# --- inputs ------------------------------------------------------------------------------------

def slot_cycle(pairs, values):
    """The C chain of one block from its three slot values, as compact cells."""
    out = []
    for r, w in enumerate(values):
        if not w:
            continue
        (t, u), (a, b), (c, d) = pairs[r:] + pairs[:r]
        for sign, p, q in ((1, t, a), (-1, t, b), (-1, u, a), (1, u, b)):
            out.append((("T", tuple(sorted((p, q))), (p, q, c, d)), sign * Fraction(w)))
    return out


def full_cycle(problem_c, domain, marks, fresh):
    """c + h_m R_C c for a quadruple chain c given as compact entries: a full four-cycle."""
    ck = checker()
    space = ck.Space(ck.Group(domain), marks)
    c = Counter()
    for (family, params, m), q in problem_c:
        key, sign = space.key(family, params, m)
        c[key] += sign * q
    c = {k: v for k, v in c.items() if v}
    rows = Counter()
    for k, v in c.items():
        for _, row, s in ck.formal_faces(space, k):
            rows[row] += s * v
    rows = ck.collect3(space, rows)
    if any(k[0] == "T" for k in rows):
        raise ValueError("B_C c is not zero")
    chain = Counter(c)
    for (_, t, m), v in rows.items():
        if fresh in m:
            raise ValueError("the cone mark is not fresh")
        key, sign = space.key("F", t, (fresh,) + m)
        chain[key] += sign * v
    return [[ck.jsonable(k), text(v)] for k, v in sorted(chain.items(), key=lambda kv: json.dumps(ck.jsonable(kv[0])))
            if v]


def boundary_of(cells, domain, marks):
    """d5 of formal five-cells as a compact four-chain: a cycle by d4 d5 = 0."""
    ck = checker()
    space = ck.Space(ck.Group(domain), marks)
    out = Counter()
    for (family, params, m), q in cells:
        key, sign = space.key(family, params, m)
        for _, k, s in ck.formal_faces(space, key):
            out[k] += sign * s * Fraction(q)
    return [[ck.jsonable(k), text(v)] for k, v in sorted(out.items(), key=lambda kv: json.dumps(ck.jsonable(kv[0])))
            if v]


def add_chains(*chains):
    out = Counter()
    order = []
    for chain in chains:
        for cell, q in chain:
            key = json.dumps(cell)
            if key not in out:
                order.append(key)
            out[key] += Fraction(q)
    return [[json.loads(k), text(out[k])] for k in sorted(order) if out[k]]


def examples():
    """The B3 problems: the zero-sum pilot, a boundary, a double root, mixed sums and the B0 witness."""
    z = {"group": "integer"}
    pilot = [(-3, 3), (-2, 2), (-1, 1)]
    marks7 = list(range(-4, 5))
    out = {}
    for name, w in (("pilot-first", (2, 0, -2)), ("pilot-second", (-2, 2, 0)), ("pilot-half", (1, -1, 0))):
        c = [((f, list(p), list(m)), q) for (f, p, m), q in slot_cycle(pilot, w)]
        out[name] = {"domain": z, "ordered_marks": marks7, "input_cycle": full_cycle(c, z, marks7, 4)}
    marks = list(range(-6, 9))
    t5 = [(("T", [1, 3], [0, 2, 4, 5, 7]), "1"), (("T", [-2, 4], [-1, 0, 3, 5, 6]), "-3/2")]
    out["boundary-T"] = {"domain": z, "ordered_marks": marks, "input_cycle": boundary_of(t5, z, marks)}
    out["double-root"] = {"domain": z, "ordered_marks": marks,
                          "input_cycle": boundary_of([(("T", [2, 2], [-1, 0, 1, 3, 4]), "1")], z, marks)}
    mixed = []
    for s, pairs, w in ((0, [(-3, 3), (-2, 2), (-1, 1)], (1, 2, -3)), (1, [(-2, 3), (-1, 2), (0, 1)], (3, -1, -2)),
                        (2, [(-3, 5), (-1, 3), (0, 2)], (0, 5, -5))):
        mixed += [((f, list(p), list(m)), q) for (f, p, m), q in slot_cycle(pairs, w)]
    mixed_marks = list(range(-6, 7))
    combo = add_chains(full_cycle(mixed, z, mixed_marks, 6),
                       boundary_of([(("T", [0, 1], [-4, -3, 0, 4, 5]), "2")], z, mixed_marks))
    out["mixed-zero-totals"] = {"domain": z, "ordered_marks": mixed_marks, "input_cycle": combo}
    out["cyclic-13"] = {"domain": {"group": "cyclic", "modulus": 13}, "ordered_marks": list(range(13)),
                        "input_cycle": add_chains(
                            full_cycle([((f, list(p), list(m)), q) for (f, p, m), q in
                                        slot_cycle([(1, 12), (2, 11), (3, 10)], (2, -1, -1))],
                                       {"group": "cyclic", "modulus": 13}, list(range(13)), 0),
                            boundary_of([(("T", [4, 9], [0, 2, 4, 6, 7]), "1")], {"group": "cyclic", "modulus": 13},
                                        list(range(13))))}
    out["b0-witness"] = b0_witness()
    return out


def b0_witness():
    """The full-sector Laurent representative of B0 as a C chain plus its F cone at the mark 6."""
    spec = importlib.util.spec_from_file_location("_odd_sums", ROOT / "qa" / "integration" / "beilinson-soule" / "odd_sums.py")
    odd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(odd)
    f = odd.laurent_determinant()
    system = odd.system(dict(odd.ODD_GOAL, sector="full"))
    c = []
    for s, triple in system["blocks"]:
        value = f.get((s, *(p[0] for p in triple)), 0)
        if value:
            c += [((fam, list(p), list(m)), q) for (fam, p, m), q in slot_cycle(list(triple), (value, 0, 0))]
    marks = list(range(-6, 7))
    return {"domain": {"group": "integer"}, "ordered_marks": marks,
            "input_cycle": full_cycle(c, {"group": "integer"}, marks, 6)}


# --- synthetic linear controls -------------------------------------------------------------

def matrix_doc(rows, columns, entries):
    return {"format": "encabulator/sparse-matrix-v1", "rows": rows, "columns": columns,
            "entries": [[i, j, text(v)] for (i, j), v in sorted(entries.items()) if v]}


def rank_certificate(doc, prime=(1 << 61) - 1):
    """Rank, a nonsingular minor and a kernel basis with an identity block, by exact elimination."""
    n, m = doc["rows"], doc["columns"]
    a = [[Fraction(0)] * m for _ in range(n)]
    for i, j, v in doc["entries"]:
        a[i][j] = Fraction(v)
    pivots, r = [], 0
    work = [row[:] for row in a]
    order = list(range(n))
    for col in range(m):
        piv = next((i for i in range(r, n) if work[i][col]), None)
        if piv is None:
            continue
        work[r], work[piv] = work[piv], work[r]
        order[r], order[piv] = order[piv], order[r]
        p = work[r][col]
        work[r] = [x / p for x in work[r]]
        for i in range(n):
            if i != r and work[i][col]:
                f = work[i][col]
                work[i] = [x - f * y for x, y in zip(work[i], work[r])]
        pivots.append(col)
        r += 1
    rows_used = sorted(order[:r])
    free = [c for c in range(m) if c not in pivots]
    kernel = []
    for f in free:
        z = [Fraction(0)] * m
        z[f] = Fraction(1)
        for i, pc in enumerate(pivots):
            z[pc] = -work[i][f]
        kernel.append([[k, text(x)] for k, x in enumerate(z) if x])
    cert = {"rank": r, "minor": {"rows": rows_used, "columns": pivots}, "prime": prime}
    if r < min(n, m):
        cert["kernel"] = {"free_columns": free, "vectors": kernel}
    return cert


def synthetic_controls():
    """B3's linear-only controls on the nine-sum v of B0: never admissible geometric fillings."""
    spec = importlib.util.spec_from_file_location("_odd_sums", ROOT / "qa" / "integration" / "beilinson-soule" / "odd_sums.py")
    odd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(odd)
    ops = odd.operands("full")
    J, S, rep = ops["J.json"], ops["S.json"], ops["representative.json"]
    n, k = S["rows"], S["columns"]
    v = {i: Fraction(x) for i, x in rep["entries"]}
    s_entries = {(i, j): Fraction(x) for i, j, x in S["entries"]}
    appended = dict(s_entries)
    appended.update({(i, k): x for i, x in v.items()})
    s_plus = matrix_doc(n, k + 1, appended)
    spec = importlib.util.spec_from_file_location("_cubical_linear", ROOT / "verification" / "check_linear.py")
    linear = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(linear)
    gap = {"format": "encabulator/linear-certificate-v1", "kind": "gap", "J_sha256": linear.Matrix(J).digest(),
           "S_sha256": linear.Matrix(s_plus).digest(), "old_columns": None,
           "certificate": {"J": rank_certificate(J), "S": rank_certificate(s_plus), "gap": 0,
                           "total": {"representatives": [], "functionals": []}}}
    # One block with nonzero total separates the target from the moves.
    block = next(b for b in range(n // 3) if sum(v.get(3 * b + r, 0) for r in range(3)))
    total = sum(v.get(3 * block + r, 0) for r in range(3))
    row = dict(appended)
    row[(n, k)] = Fraction(1)
    blocked = matrix_doc(n + 1, k + 1, row)
    rhs = {"length": n + 1, "entries": [[i, text(x)] for i, x in sorted(v.items())]}
    witness = [[3 * block + r, "1"] for r in range(3)] + [[n, text(-total)]]
    cancel = dict(row)
    cancel[(n, k + 1)] = Fraction(-1)
    cancelled = matrix_doc(n + 1, k + 2, cancel)
    return {"J": J, "S_plus_v": s_plus, "gap": gap,
            "blocked": {"matrix": blocked, "rhs": rhs, "witness": witness},
            "cancelled": {"matrix": cancelled, "rhs": rhs, "solution": [[k, "1"], [k + 1, "1"]]},
            "note": "synthetic relations: linear tests only, never counted as geometric fillings"}


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("reduce")
    p.add_argument("problem", type=Path)
    p.add_argument("--out", type=Path, required=True)
    t = sub.add_parser("thin")
    t.add_argument("trace", type=Path)
    t.add_argument("--out", type=Path, required=True)
    e = sub.add_parser("example")
    e.add_argument("name")
    e.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    ck = checker()
    if a.command == "example":
        table = examples()
        if a.name not in table:
            ap.error(f"unknown example; choose from {sorted(table)}")
        with a.out.open("xb") as stream:
            stream.write(canonical(table[a.name]))
        return 0
    try:
        if a.command == "thin":
            trace, sizes = thin(ck.strict_load(a.trace.read_bytes()))
            result = dict(ck.check(trace), thinning=sizes)
        else:
            trace = reduce(ck.strict_load(a.problem.read_bytes()))
            result = ck.check(trace)
    except (ValueError, ck.Rejected) as error:
        print(json.dumps({"error": str(error)}))
        return 1
    with a.out.open("xb") as stream:
        stream.write(canonical(trace))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
