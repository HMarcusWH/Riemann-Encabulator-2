"""Check signed cubical boundaries and reduction traces for elliptic cubes of defect at most two.

    python3 -IB verification/check_cubical.py TRACE.json

Issue #52, B3. The formal dictionary is DEFECT §2-§5 of Beilinson-Soule at f503121
(https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/DEFECT.md).
A cell with ordered marks m_1..m_p has boundary sum_i (-1)^(i-1) (modify_i - forget_i).

- **Formal cells.** F(t; S) has defect one, alternates in S, and has boundary -partial: every
  modification has defect zero. T(a, b; S) has defect two, is symmetric in its roots and
  alternates in S. Forgetting gives -partial. Modifying at x gives F(a + b - x; S - x) with the
  positive sign, and zero at a root. The checker computes these faces itself.
- **Degree three.** T rows are collected under relation (3), T(a, b; a, u, v) = T(a, u + v - b;
  a, u, v), double roots included. F rows have no identification.
- **Geometric cells.** The defect-three five-cubes Q_t and their deletions J_t are not computed.
  Their faces and the identification J_t = J_{s-t} are caller-supplied records citing a premise
  the caller authorized. For the premises named in DEFECT (8) and §5 the records must also match
  the table that DEFECT states. A missing face is never zero.

The trace binds the domain, the group law, the ordered marks, the cells with their
orientations, the face records, the identifications, the filtration, the allowed five-cells
and the input cycle. Replay:

1. **Input.** d4 z = 0 on every row it touches, exterior rows included.
2. **Phases.** Root pairs, then orbit blocks, then the lower chain. Each step expands all its
   columns, collects identified cells and recomputes the remainder from the original input.
   The phase key must decrease strictly at each completed step, and each phase must meet its
   exit condition.
3. **Flattened chain.** All columns are summed and their faces replayed once more. The
   boundary must equal the input minus the final remainder.
4. **Composites.** d4 d5 = 0 on each formal column and on each step after collection. A step
   whose collected image keeps a J term is reported as a missing dimension.
5. **Quadruple part.** After the root pairs the T terms are C(a, b; x, y) = T(a, b; a, b, x, y).
   B_C is computed from the face table and from equations (6)-(7), and the two must agree.
   R_C c must be closed. The chain is rebuilt from the three slots of each orbit block.
6. **Residual.** A block with nonzero total is returned with its slot vector, a separator and
   the missing premise. It is never zeroed by declaration.

A finite trace certifies that input under the stated premises. It is not the bundle
interpretation, and it is no vanishing theorem.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
import hashlib
import json
from pathlib import Path
import re
import sys

FORMAT = "encabulator/cubical-trace-v1"
DICTIONARY = "elliptic-defect-v1"
SOURCE = ("https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/"
          "f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/DEFECT.md")
FILTRATION = {"F": 1, "T": 2, "Q": 3, "J": 3}
FORMAL = ("F", "T")
PHASES = ("root_pairs", "orbit_blocks", "lower_chain")
ALLOWED = {"root_pairs": ["T"], "orbit_blocks": ["Q"], "lower_chain": ["F"]}
RULES = {"T-forget", "T-modify", "T-modify-split-at-root", "F-forget", "F-modify-defect-zero", "relation-3"}
KNOWN_PREMISES = {
    "defect3-q-faces": "DEFECT (8): the faces of Q_t, with the modification at t split",
    "j-face-identification": "DEFECT §5: J_t = J_{s-t} as oriented four-cubes",
}
LIMITS = {"cells": 20_000, "faces": 100_000, "steps": 10_000, "columns": 100_000, "marks": 512, "terms": 200_000}
INT32 = 1 << 31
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


def rational(value):
    require(isinstance(value, str) and _RATIONAL.match(value) and len(value) <= 2000, "coefficients are rational strings")
    q = Fraction(value)
    require(text(q) == value and q != 0, "coefficients are reduced and nonzero")
    return q


def sort_sign(seq, rank):
    return -1 if sum(rank[x] > rank[y] for x, y in combinations(seq, 2)) % 2 else 1


# --- the group ---------------------------------------------------------------------------

class Group:
    """Exact addition and equality on integer labels: Z, Z/n, or a supplied finite table."""

    def __init__(self, doc):
        require(isinstance(doc, dict) and doc.get("group") in ("integer", "cyclic", "table"), "unknown group")
        self.kind = doc["group"]
        if self.kind == "integer":
            exact(doc, ("group",), what="domain")
            self.n = None
        elif self.kind == "cyclic":
            exact(doc, ("group", "modulus"), what="domain")
            n = doc["modulus"]
            require(type(n) is int and 2 <= n <= 1 << 20, "the modulus is an integer from 2 to 2^20")
            self.n = n
        else:
            exact(doc, ("group", "order", "zero", "add"), what="domain")
            n, table = doc["order"], doc["add"]
            require(type(n) is int and 1 <= n <= 64, "a table group has order 1 to 64")
            require(isinstance(table, list) and len(table) == n
                    and all(isinstance(r, list) and len(r) == n and all(type(x) is int and 0 <= x < n for x in r)
                            for r in table), "the addition table is n by n over 0..n-1")
            zero = doc["zero"]
            require(type(zero) is int and 0 <= zero < n and all(table[zero][x] == x for x in range(n)), "bad zero")
            require(all(table[x][y] == table[y][x] for x in range(n) for y in range(n)), "the table is not abelian")
            require(all(table[table[x][y]][z] == table[x][table[y][z]]
                        for x in range(n) for y in range(n) for z in range(n)), "the table is not associative")
            require(all(zero in table[x] for x in range(n)), "an element has no inverse")
            self.n, self.table, self.zero = n, table, zero
            self.inverse = [table[x].index(zero) for x in range(n)]

    def label(self, x, what="label"):
        require(type(x) is int, f"{what} must be an integer")
        if self.kind == "integer":
            require(-INT32 <= x < INT32, f"{what} leaves the signed 32-bit range")
        else:
            require(0 <= x < self.n, f"{what} must be a canonical element 0..{self.n - 1}")
        return x

    def add(self, a, b):
        if self.kind == "integer":
            return a + b
        if self.kind == "cyclic":
            return (a + b) % self.n
        return self.table[a][b]

    def neg(self, a):
        if self.kind == "integer":
            return -a
        if self.kind == "cyclic":
            return (-a) % self.n
        return self.inverse[a]

    def sub(self, a, b):
        return self.add(a, self.neg(b))

    def free(self, x):
        """The free projection of a label: its integer coordinate in Z, nothing in a finite group."""
        return (x,) if self.kind == "integer" else ()


# --- cells ---------------------------------------------------------------------------------

class Space:
    """Ordered marks, the group and canonical cell keys with their orientation signs."""

    def __init__(self, group, marks):
        require(isinstance(marks, list) and 1 <= len(marks) <= LIMITS["marks"], "ordered marks are a nonempty list")
        for m in marks:
            group.label(m, "a mark")
        require(len(set(marks)) == len(marks), "ordered marks repeat")
        self.group, self.marks, self.rank = group, marks, {m: k for k, m in enumerate(marks)}

    def sorted_marks(self, marks):
        require(len(set(marks)) == len(marks), f"repeated mark in {list(marks)}")
        for m in marks:
            require(m in self.rank, f"mark {m} is outside the declared ordered marks; enlargement is R2's job")
        return tuple(sorted(marks, key=self.rank.__getitem__)), sort_sign(marks, self.rank)

    def key(self, family, params, marks):
        """Canonical key and sign of a presented cell; F and T rows of degree three too."""
        g = self.group
        s_marks, sign = self.sorted_marks(tuple(marks))
        if family == "F":
            return ("F", g.label(params, "an F label"), s_marks), sign
        if family == "T":
            a, b = (g.label(x, "a root") for x in params)
            return ("T", (min(a, b), max(a, b)), s_marks), sign
        t, (a, b) = params
        return (family, t, (a, b), s_marks), sign


def parse_cell(space, rec):
    exact(rec, ("id", "degree", "family", "parameters", "orientation", "marks", "defect"), what="cell")
    g = space.group
    fam, params, marks = rec["family"], rec["parameters"], rec["marks"]
    require(fam in FILTRATION, f"unknown family {fam!r}")
    require(isinstance(marks, list) and rec["degree"] == len(marks), "the degree is the number of marks")
    require(rec["defect"] == FILTRATION[fam], f"family {fam} sits at filtration level {FILTRATION[fam]}")
    for m in marks:
        g.label(m, "a mark")
    if fam == "F":
        exact(params, ("t",), what="F parameters")
        require(len(marks) in (4, 5), "declared F cells have four or five marks")
        key, sign = space.key("F", params["t"], marks)
    elif fam == "T":
        exact(params, ("roots",), what="T parameters")
        roots = params["roots"]
        require(isinstance(roots, list) and len(roots) == 2 and roots == sorted(roots), "roots are a sorted pair")
        require(len(marks) in (4, 5), "declared T cells have four or five marks")
        key, sign = space.key("T", roots, marks)
    else:
        exact(params, ("t", "line"), what=f"{fam} parameters")
        t, line = g.label(params["t"], "t"), params["line"]
        require(isinstance(line, list) and len(line) == 2 and all(type(x) is int for x in line), "line is a pair")
        a, b = line
        require(len(marks) == (5 if fam == "Q" else 4), f"a {fam} cell has {5 if fam == 'Q' else 4} marks")
        rest = list(marks)
        if fam == "Q":
            require(marks[0] == t and marks[1:3] == line, "present Q_t with marks t, a, b, c, d and line [a, b]")
            rest = marks[1:]
        require(marks[-4:-2] == line, f"present {fam} with the line pair first among a, b, c, d")
        require(t not in marks[-4:] and a != b, "t is not among a, b, c, d, and a differs from b")
        c, d = rest[2], rest[3]
        require(g.add(a, b) == g.add(c, d), "a + b differs from c + d")
        require(g.sub(g.add(a, b), t) != t, "t and s - t must form a two-element orbit")
        s_marks, sign = space.sorted_marks(tuple(marks))
        key = (fam, t, (min(a, b), max(a, b)), s_marks)
    require(rec["orientation"] == sign, f"cell {rec['id']}: the orientation is {sign}, not {rec['orientation']}")
    return key, sign


def formal_faces(space, key):
    """Boundary of a canonical F or T cell as (rule, canonical key, sign) contributions."""
    g = space.group
    fam, par, marks = key
    out = []
    for i, x in enumerate(marks):
        rest = marks[:i] + marks[i + 1:]
        alt = -1 if i % 2 else 1
        if fam == "F":
            k, s = space.key("F", par, rest)
            out.append(("F-forget", k, -alt * s))
        else:
            k, s = space.key("T", par, rest)
            out.append(("T-forget", k, -alt * s))
            if x not in par:
                k, s = space.key("F", g.sub(g.add(par[0], par[1]), x), rest)
                out.append(("T-modify", k, alt * s))
    return out


def classes(space, keys):
    """Representatives of degree-three T rows under relation (3)."""
    g, rep = space.group, {}
    for start in keys:
        if start[0] != "T" or start in rep:
            continue
        seen, todo = {start}, [start]
        while todo:
            _, (p, q), marks = todo.pop()
            for r, o in ((p, q), (q, p)):
                if r in marks:
                    u, v = [m for m in marks if m != r]
                    w = g.sub(g.add(u, v), o)
                    nk = ("T", (min(r, w), max(r, w)), marks)
                    if nk not in seen:
                        seen.add(nk)
                        todo.append(nk)
        least = min(seen)
        for k in seen:
            rep[k] = least
    return rep


def collect3(space, chain):
    rep = classes(space, [k for k in chain if k[0] == "T"])
    out = Counter()
    for k, v in chain.items():
        out[rep.get(k, k)] += v
    return {k: v for k, v in out.items() if v}


def boundary4(space, chain):
    """d4 of a degree-four chain of formal cells, collected under relation (3)."""
    out = Counter()
    for k, v in chain.items():
        require(k[0] in FORMAL, "d4 is only computed on formal cells")
        for _, row, s in formal_faces(space, k):
            out[row] += s * v
    return collect3(space, out)


# --- identifications -----------------------------------------------------------------------

class Identified:
    """Signed union-find over degree-four geometric cells, with forced-zero classes."""

    def __init__(self):
        self.parent, self.zero = {}, set()

    def find(self, x):
        sign = 1
        path = []
        while self.parent.setdefault(x, (x, 1))[0] != x:
            nxt, s = self.parent[x]
            path.append((x, s))
            sign *= s
            x = nxt
        return x, sign

    def union(self, a, b, sign):
        """Record a = sign * b."""
        ra, sa = self.find(a)
        rb, sb = self.find(b)
        if ra == rb:
            if sa != sign * sb:
                self.zero.add(ra)
            return
        self.parent[ra] = (rb, sa * sign * sb)
        if ra in self.zero:
            self.zero.discard(ra)
            self.zero.add(rb)

    def collect(self, chain):
        out = Counter()
        for k, v in chain.items():
            if k[0] in FORMAL:
                out[k] += v
                continue
            r, s = self.find(k)
            if r not in self.zero:
                out[r] += s * v
        return {k: v for k, v in out.items() if v}


# --- the trace -----------------------------------------------------------------------------

def coefficients(cells, entries, what):
    require(isinstance(entries, list) and len(entries) <= LIMITS["columns"], f"{what} is a list")
    out, seen = [], set()
    for e in entries:
        require(isinstance(e, list) and len(e) == 2 and e[0] in cells, f"{what}: entries are [cell id, coefficient]")
        require(e[0] not in seen, f"{what}: cell {e[0]} repeats")
        seen.add(e[0])
        out.append((e[0], rational(e[1])))
    return out


def canonical_chain(cells, entries):
    out = Counter()
    for cid, q in entries:
        key, sign, _ = cells[cid]
        out[key] += sign * q
    return {k: v for k, v in out.items() if v}


def premise_table(space, rec):
    """The face table that DEFECT (8) states for Q_t presented as t, a, b, c, d."""
    g = space.group
    t, (a, b) = rec["parameters"]["t"], rec["parameters"]["line"]
    marks = rec["marks"]
    s = g.add(a, b)
    j_marks, j_sign = space.sorted_marks(tuple(marks[1:]))
    table = {(1, "modify"): None, (1, "forget"): (("J", t, (min(a, b), max(a, b)), j_marks), j_sign)}
    for i in range(2, 6):
        x = marks[i - 1]
        rest = (t,) + tuple(m for m in marks[1:] if m != x)
        k, sg = space.key("T", (t, g.sub(s, x)), rest)
        table[(i, "modify")] = (k, sg)
        table[(i, "forget")] = (k, -sg)
    return table


def read(doc):
    exact(doc, ("format", "dictionary", "source_refs", "domain", "group_law", "ordered_marks", "cell_basis",
                "filtration", "actions", "face_maps", "identifications", "premises", "allowed_five_cells",
                "input_cycle", "phases", "claim"), what="trace")
    require(doc["format"] == FORMAT, "unknown trace format")
    require(doc["dictionary"] == DICTIONARY, "unknown dictionary")
    require(isinstance(doc["source_refs"], dict) and doc["source_refs"].get("DEFECT") == SOURCE,
            "source_refs.DEFECT must be the pinned DEFECT.md")
    require(doc["group_law"] == "additive", "the group law is additive with exact equality")
    require(doc["filtration"] == FILTRATION, "the filtration is the dictionary's: F 1, T 2, Q 3, J 3")
    require(doc["actions"] == "alternating-marks", "marks act by the sign of the permutation")
    require(doc["allowed_five_cells"] == ALLOWED, "allowed five-cells: T for root pairs, Q for blocks, F below")
    space = Space(Group(doc["domain"]), doc["ordered_marks"])
    premises = doc["premises"]
    require(isinstance(premises, list) and all(isinstance(p, dict) for p in premises), "premises are records")
    authorized = {}
    for p in premises:
        exact(p, ("id", "statement", "source"), what="premise")
        require(isinstance(p["id"], str) and p["id"] not in authorized and p["id"] not in RULES, "premise ids are unique")
        authorized[p["id"]] = p
    basis = doc["cell_basis"]
    require(isinstance(basis, list) and len(basis) <= LIMITS["cells"], "the cell basis is a list")
    cells, by_key = {}, {}
    for rec in basis:
        cid = rec.get("id") if isinstance(rec, dict) else None
        require(isinstance(cid, str) and cid not in cells, "cell ids are unique strings")
        key, sign = parse_cell(space, rec)
        require(key not in by_key, f"cells {by_key.get(key)} and {cid} present the same cell")
        by_key[key] = cid
        cells[cid] = (key, sign, rec)
    return space, authorized, cells


def faces(space, cells, authorized, face_maps):
    """Signed faces of every geometric cell, from its records, checked for completeness."""
    exact(face_maps, ("formal", "records"), what="face maps")
    require(face_maps["formal"] == DICTIONARY, "formal faces come from the dictionary")
    records = face_maps["records"]
    require(isinstance(records, list) and len(records) <= LIMITS["faces"], "face records are a list")
    table, used = {}, set()
    for r in records:
        exact(r, ("cell", "mark_index", "side", "target", "sign", "evidence_ref"), optional=("zero_rule",),
              what="face record")
        cid = r["cell"]
        require(cid in cells, f"face record for unknown cell {cid}")
        key, _, rec = cells[cid]
        require(key[0] not in FORMAL, f"cell {cid}: formal faces are computed, not supplied")
        require(key[0] != "J", f"cell {cid}: d4 of J is a missing dimension in this dictionary")
        p = len(rec["marks"])
        i = r["mark_index"]
        require(type(i) is int and 1 <= i <= p, f"cell {cid}: mark index out of range")
        require(r["side"] in ("forget", "modify"), "sides are forget and modify")
        require((cid, i, r["side"]) not in table, f"cell {cid}: two {r['side']} faces at mark {i}")
        require(r["evidence_ref"] in authorized, f"cell {cid}: evidence {r['evidence_ref']!r} is not an authorized premise")
        used.add(r["evidence_ref"])
        if r["target"] is None:
            require(isinstance(r.get("zero_rule"), str) and r["sign"] == 0,
                    f"cell {cid}: a killed face needs a named zero rule and sign 0")
            table[(cid, i, r["side"])] = None
            continue
        require("zero_rule" not in r and r["sign"] in (1, -1), f"cell {cid}: a face has sign 1 or -1")
        require(r["target"] in cells, f"cell {cid}: unknown face target {r['target']}")
        tkey, tsign, trec = cells[r["target"]]
        require(len(trec["marks"]) == p - 1, f"cell {cid}: a face has degree {p - 1}")
        require(sorted(trec["marks"]) == sorted(rec["marks"][:i - 1] + rec["marks"][i:]),
                f"cell {cid}: the face at mark {i} must carry the other marks")
        table[(cid, i, r["side"])] = (tkey, r["sign"] * tsign)
    out = {}
    for cid, (key, sigma, rec) in cells.items():
        if key[0] in FORMAL or key[0] == "J":
            continue
        p = len(rec["marks"])
        for i in range(1, p + 1):
            for side in ("forget", "modify"):
                require((cid, i, side) in table, f"cell {cid}: the {side} face at mark {i} is missing")
        expected = premise_table(space, rec) if "defect3-q-faces" in {
            r["evidence_ref"] for r in records if r["cell"] == cid} else None
        contributions = []
        for i in range(1, p + 1):
            alt = -1 if (i - 1) % 2 else 1
            for side, sgn in (("modify", 1), ("forget", -1)):
                face = table[(cid, i, side)]
                if expected is not None:
                    require(face == expected[(i, side)], f"cell {cid}: the {side} face at mark {i} differs from DEFECT (8)")
                if face is not None:
                    contributions.append((face[0], sigma * alt * sgn * face[1]))
        out[key] = contributions  # the canonical cell is sigma times the presented one
    return out, used


def boundary5(space, geometric, key):
    """d5 of a canonical five-cell (not of its presentation), over canonical degree-four keys."""
    out = Counter()
    if key[0] in FORMAL:
        for _, k, s in formal_faces(space, key):
            out[k] += s
    else:
        require(key in geometric, f"the faces of {key} are missing")
        for k, s in geometric[key]:
            out[k] += s
    return out


def identify(space, cells, authorized, records):
    require(isinstance(records, list), "identifications are a list")
    ident, used = Identified(), set()
    g = space.group
    for r in records:
        exact(r, ("left", "right", "sign", "evidence_ref"), what="identification")
        require(r["left"] in cells and r["right"] in cells, "identifications name declared cells")
        require(r["evidence_ref"] in authorized, "an identification cites an authorized premise")
        require(r["sign"] in (1, -1), "identification signs are 1 or -1")
        (lk, ls, lrec), (rk, rs, rrec) = cells[r["left"]], cells[r["right"]]
        require(lk[0] == rk[0] == "J", "only J cells are identified by premise")
        if r["evidence_ref"] == "j-face-identification":
            t, u, line = lk[1], rk[1], lk[2]
            s = g.add(*line)
            require(rk[2] == line and lk[3] == rk[3], "J_t and J_{s-t} share their line and marks")
            require(u == g.sub(s, t) and u != t, f"J_{t} = J_{u} is not of the form J_t = J_(s-t) with s = {s}")
            require(lrec["marks"] == rrec["marks"] and r["sign"] == 1, "DEFECT §5 identifies J_t and J_(s-t) with sign +1")
        used.add(r["evidence_ref"])
        ident.union(lk, rk, r["sign"] * ls * rs)
    return ident, used


# --- the quadruple part -----------------------------------------------------------------------

def is_c(key):
    return key[0] == "T" and key[1][0] != key[1][1] and key[1][0] in key[2] and key[1][1] in key[2]


def w_value(space, c, a, b, x, y):
    """W(a, b; x, y): the coefficient of the presented cell T(a, b; a, b, x, y)."""
    if len({a, b, x, y}) < 4:
        return Fraction(0)
    try:
        key, sign = space.key("T", (a, b), (a, b, x, y))
    except Rejected:
        return Fraction(0)
    return sign * c.get(key, 0)


def c_formulas(space, a, b, x, y):
    """B_C and R_C of C(a, b; x, y) from the displayed equations, as degree-three chains."""
    g = space.group
    out = Counter()
    for sign, roots, marks in ((-1, (a, b), (b, x, y)), (1, (a, b), (a, x, y)), (-1, (a, b), (a, b, y)),
                               (1, (a, b), (a, b, x))):
        k, s = space.key("T", roots, marks)
        out[k] += sign * s
    for sign, t, marks in ((1, g.sub(g.add(a, b), x), (a, b, y)), (-1, g.sub(g.add(a, b), y), (a, b, x))):
        k, s = space.key("F", t, marks)
        out[k] += sign * s
    return out


def blocks_of(space, c):
    """Orbit blocks (s, three sorted pairs) of the C chain, keyed as in B0."""
    g = space.group
    out = set()
    for (_, (a, b), marks) in c:
        x, y = [m for m in marks if m not in (a, b)]
        s = g.add(x, y)
        pairs = []
        for p in (a, b, x):
            q = g.sub(s, p)
            pairs.append((min(p, q), max(p, q)))
        if len(set(pairs)) == 3 and all(p[0] != p[1] for p in pairs):
            out.add((s, tuple(sorted(pairs))))
    return sorted(out)


def slot_chain(space, pairs, r, w):
    (t, u), (a, b), (c, d) = pairs[r:] + pairs[:r]
    out = Counter()
    for sign, p, q in ((1, t, a), (-1, t, b), (-1, u, a), (1, u, b)):
        k, s = space.key("T", (p, q), (p, q, c, d))
        out[k] += sign * s * w
    return out


def quadruple(space, c):
    """Check the C chain: B_C both ways, R_C closed, slot reconstruction, block totals."""
    g = space.group
    original = Counter()
    for k, v in c.items():
        for _, row, s in formal_faces(space, k):
            original[row] += s * v
    original = collect3(space, original)
    b_rows = {k: v for k, v in original.items() if k[0] == "T"}
    r_chain = {k: v for k, v in original.items() if k[0] == "F"}
    displayed = Counter()
    for k, v in c.items():
        a, b = k[1]
        x, y = [m for m in k[2] if m not in (a, b)]
        sign = space.key("T", (a, b), (a, b, x, y))[1]
        for row, s in c_formulas(space, a, b, x, y).items():
            displayed[row] += sign * s * v
    require(collect3(space, displayed) == original, "the displayed B_C and R_C differ from the face table")
    # Compressed form: equations (6) and (7) on W.
    eq6, eq7 = [], Counter()
    for k in c:
        a, b = k[1]
        x, y = [m for m in k[2] if m not in (a, b)]
        for p, q in ((a, b), (b, a)):
            for u, v in ((x, y), (y, x)):
                partner = g.sub(g.add(u, v), q)
                total = w_value(space, c, p, q, u, v) + w_value(space, c, p, partner, u, v)
                if total:
                    eq6.append([p, q, u, v])
                w = w_value(space, c, p, q, u, v)
                eq7[(p, q, u)] += w
                eq7[(p, u, q)] -= w
                eq7[(u, p, q)] += w
    eq7 = {k: v for k, v in eq7.items() if v}
    require((not b_rows) == (not eq6 and not eq7), "the face-table boundary and equations (6)-(7) disagree")
    result = {"B_C_zero": not b_rows, "eq6_failures": len(eq6), "eq7_failures": len(eq7)}
    if b_rows:
        return result, None, r_chain
    closed = Counter()
    for (_, t, marks), v in r_chain.items():
        for i in range(len(marks)):
            closed[(t, marks[:i] + marks[i + 1:])] += (-1 if i % 2 else 1) * v
    require(not any(closed.values()), "R_C c is not closed")
    blocks = blocks_of(space, c)
    rebuilt, slots = Counter(), []
    for s, pairs in blocks:
        values = []
        for r in range(3):
            p = list(pairs[r:] + pairs[:r])
            values.append(w_value(space, c, p[0][0], p[1][0], p[2][0], p[2][1]))
            rebuilt.update(slot_chain(space, list(pairs), r, values[-1]))
        slots.append((s, pairs, values))
    require({k: v for k, v in rebuilt.items() if v} == c, "the chain is not the sum of its orbit-block slots")
    result.update({"R_C_closed": True, "R_C_terms": len(r_chain), "blocks": len(blocks),
                   "nonzero_total_blocks": sum(1 for *_, w in slots if sum(w))})
    return result, slots, r_chain


def separation(sums, form):
    """Eight-sum guard: distinct free projections, a separating form, and a unique top permutation.

    sums are free-coordinate vectors, at most eight. Row j has exponent -j * form(s_k) in
    column k. All m! permutations are enumerated and the largest total must be attained once.
    """
    m = len(sums)
    require(m <= 8, "the guard covers at most eight sums")
    if m == 0:
        return {"sums": 0, "separated": True, "permutations": 1, "note": "empty: nothing to separate"}
    require(all(isinstance(s, (list, tuple)) and len(s) == len(form) for s in sums), "coordinates match the form")
    if len({tuple(s) for s in sums}) < m:
        return {"sums": m, "separated": False, "reason": "the free projections are not distinct"}
    values = [sum(a * b for a, b in zip(s, form)) for s in sums]
    if m == 1:
        return {"sums": 1, "separated": True, "permutations": 1, "note": "one sum"}
    best, count, total = None, 0, 0
    for perm in permutations(range(m)):
        total += 1
        e = sum(-j * values[k] for j, k in enumerate(perm))
        if best is None or e > best:
            best, count = e, 1
        elif e == best:
            count += 1
    if count != 1:
        return {"sums": m, "separated": False, "permutations": total,
                "reason": f"collision after specialization: the top exponent {best} occurs {count} times"}
    return {"sums": m, "separated": True, "permutations": total, "top_exponent": best}


def representative(space, c, r_chain, f):
    """Compare the actual lower chain f with the cone c + h_m R_C c at the first fresh mark m."""
    used = {m for k in r_chain for m in k[2]}
    m = next((x for x in space.marks if x not in used), None)
    if m is None:
        return {"cone_mark": None, "note": "no fresh mark among the ordered marks"}
    cone = Counter()
    for (_, t, marks), v in r_chain.items():
        key, sign = space.key("F", t, (m,) + marks)
        cone[key] += sign * v
    cone = {k: v for k, v in cone.items() if v}
    difference = subtract(f, cone)
    check_closed = Counter()
    for (_, t, marks), v in difference.items():
        for i in range(len(marks)):
            check_closed[(t, marks[:i] + marks[i + 1:])] += (-1 if i % 2 else 1) * v
    require(not any(check_closed.values()), "the lower chain differs from the cone by a non-cycle")
    return {"cone_mark": m, "representative_terms": len(c) + len(cone), "lower_terms": len(f),
            "difference_terms": len(difference)}


def reversal(doc, group):
    """PAIRS stable corner: a disjoint reversal of {a, b}, {c, d} through lambda.

    The pairs are unordered, doubles allowed. Sums must differ, the two pairs must be
    disjoint and 2 lambda = a + b + c + d. The result is {lambda - c, lambda - d},
    {lambda - a, lambda - b}, which keeps the first sum first. Other flags need a transport
    certificate; without one the conversion stays conditional.
    """
    exact(doc, ("pairs", "lambda", "result", "other_flags"), what="reversal")
    pairs = doc["pairs"]
    require(isinstance(pairs, list) and len(pairs) >= 2, "a reversal needs at least the two reversed pairs")
    norm = []
    for p in pairs:
        require(isinstance(p, list) and len(p) == 2, "pairs have two labels")
        a, b = (group.label(x) for x in p)
        norm.append((min(a, b), max(a, b)))
    sums = [group.add(*p) for p in norm]
    require(len(set(sums)) == len(sums), "the pairs must have distinct sums")
    labels = [x for p in norm for x in set(p)]
    require(len(labels) == len(set(labels)), "the pairs intersect or repeat a label")
    (a, b), (c, d) = norm[:2]
    lam = group.label(doc["lambda"], "lambda")
    require(group.add(lam, lam) == group.add(group.add(a, b), group.add(c, d)), "2 lambda differs from a + b + c + d")
    want = [sorted((group.sub(lam, c), group.sub(lam, d))), sorted((group.sub(lam, a), group.sub(lam, b)))]
    require(doc["result"] == want, f"the transported pairs are {want}")
    require(group.add(*want[0]) == sums[0] and group.add(*want[1]) == sums[1], "the orientation is not kept")
    others = doc["other_flags"]
    if len(norm) == 2 and others is None:
        return {"status": "checked", "result": want}
    require(isinstance(others, dict) and set(others) <= {"certificate"}, "other flags need a transport record")
    if "certificate" not in others:
        return {"status": "conditional", "result": want,
                "missing_premise": "a certificate for the transported other flags: the two pairs do not compute it"}
    return {"status": "conditional", "result": want, "premise": others["certificate"]}


def fixed_mark_bound(marks, q, premises):
    """TREE-BOUNDS §3: 4 binom(|S|, 4) (q + 1)^4 rows, conditional on five premises."""
    from math import comb
    require(type(marks) is int and marks >= 0 and type(q) is int and q >= 3 and q % 2, "|S| >= 0 and odd q >= 3")
    need = ["field", "good-place", "fixed-set", "comparison", "stable-corner"]
    return {"bound": 4 * comb(marks, 4) * (q + 1) ** 4, "kind": "conditional upper bound on rows",
            "premises": need, "missing": [p for p in need if p not in premises],
            "note": "an upper bound, not an observed support or a proved minimum; O(q^4) does not meet o(log log p)"}


# --- the replay ------------------------------------------------------------------------------

def jsonable(key):
    if key[0] in FORMAL:
        return [key[0], list(key[1]) if key[0] == "T" else key[1], list(key[2])]
    return [key[0], [key[1], list(key[2])], list(key[3])]


def chain_json(chain):
    return [[jsonable(k), text(v)] for k, v in sorted(chain.items(), key=lambda kv: json.dumps(jsonable(kv[0])))]


def phase_key(phase, r):
    if phase == "root_pairs":
        return (len({k[1] for k in r if k[0] == "T" and not is_c(k)}),)
    if phase == "orbit_blocks":
        return (sum(1 for k in r if k[0] not in FORMAL), sum(1 for k in r if k[0] == "T"))
    return (len({k[1] for k in r}),)


def exit_ok(phase, r):
    if phase == "root_pairs":
        return all(k[0] == "F" or is_c(k) for k in r)
    if phase == "orbit_blocks":
        return all(k[0] == "F" for k in r)
    return not r


def subtract(r, image):
    out = Counter(r)
    for k, v in image.items():
        out[k] -= v
    return {k: v for k, v in out.items() if v}


def check(doc):
    space, authorized, cells = read(doc)
    geometric, used_faces = faces(space, cells, authorized, doc["face_maps"])
    ident, used_ident = identify(space, cells, authorized, doc["identifications"])
    z_entries = coefficients(cells, doc["input_cycle"], "the input cycle")
    for cid, _ in z_entries:
        require(cells[cid][0][0] in FORMAL and len(cells[cid][2]["marks"]) == 4,
                "the input is a degree-four chain of defect at most two")
    z = canonical_chain(cells, z_entries)
    require(z, "the input cycle is zero")
    dz = boundary4(space, z)
    if dz:
        raise Rejected(f"d4 z is not zero: {len(dz)} rows, for example {jsonable(min(dz, key=repr))}")
    phases = doc["phases"]
    require(isinstance(phases, list) and len(phases) <= 3, "at most three phases")
    order = [p.get("id") if isinstance(p, dict) else None for p in phases]
    require(order == list(PHASES[:len(order)]), "phases run root_pairs, orbit_blocks, lower_chain in that order")
    r, flat, raw, report, d4d5 = dict(z), Counter(), 0, [], {"columns": 0, "groups": 0, "missing": []}
    c_report, residual, slots = None, None, None
    for p_index, phase in enumerate(phases):
        exact(phase, ("id", "steps"), what="phase")
        pid = phase["id"]
        steps = phase["steps"]
        require(isinstance(steps, list) and len(steps) <= LIMITS["steps"], "steps are a list")
        if pid == "orbit_blocks":
            c = {k: v for k, v in r.items() if k[0] == "T"}
            c_report, slots, r_chain = quadruple(space, c)
            if slots is not None:
                c_report["representative"] = representative(space, c, r_chain, {k: v for k, v in r.items() if k[0] == "F"})
        keys = [phase_key(pid, r)]
        for s_index, step in enumerate(steps):
            exact(step, ("columns",), what="step")
            columns = coefficients(cells, step["columns"], f"step {pid}[{s_index}]")
            require(columns, f"step {pid}[{s_index}] is empty")
            image = Counter()
            for cid, q in columns:
                key, sign, rec = cells[cid]
                require(len(rec["marks"]) == 5, f"step {pid}[{s_index}]: column {cid} is not a five-cell")
                require(key[0] in ALLOWED[pid], f"step {pid}[{s_index}]: {key[0]} cells are not allowed in {pid}")
                col = boundary5(space, geometric, key)
                if key[0] in FORMAL:
                    d4d5["columns"] += 1
                    require(not boundary4(space, {k: v for k, v in col.items() if v}),
                            f"d4 d5 is not zero on column {cid}")
                for k, v in col.items():
                    image[k] += sign * q * v
                flat[key] += sign * q
                raw += 1
            image = ident.collect(image)
            if any(k[0] not in FORMAL for k in image):
                d4d5["missing"].append(f"{pid}[{s_index}]")
            elif image:
                d4d5["groups"] += 1
                require(not boundary4(space, image), f"d4 d5 is not zero on step {pid}[{s_index}]")
            r = ident.collect(subtract(r, image))
            keys.append(phase_key(pid, r))
            require(keys[-1] < keys[-2], f"step {pid}[{s_index}] does not decrease the key {keys[-2]} -> {keys[-1]}")
        complete = exit_ok(pid, r)
        last = p_index == len(phases) - 1
        require(complete or last, f"phase {pid} ends before its exit condition")
        report.append({"id": pid, "steps": len(steps), "keys": [list(k) for k in keys], "complete": complete})
    flat = {k: v for k, v in flat.items() if v}
    image = Counter()
    for key, q in flat.items():
        for k, v in boundary5(space, geometric, key).items():
            image[k] += q * v
    require(ident.collect(image) == subtract(z, r), "the flattened five-chain does not reproduce the input")
    flat_steps = dict(flat)
    if c_report is None and all(k[0] == "F" or is_c(k) for k in r) and any(k[0] == "T" for k in r):
        c_report, slots, _ = quadruple(space, {k: v for k, v in r.items() if k[0] == "T"})
    claim = doc["claim"]
    require(isinstance(claim, dict) and claim.get("status") in ("reduced", "residual", "flat"),
            "claim is reduced, residual or flat")
    if claim["status"] == "flat":
        exact(claim, ("status", "chain"), what="claim")
        require(not phases, "a flat witness has no phases")
        flat = Counter()
        for cid, q in coefficients(cells, claim["chain"], "the flat chain"):
            key, sign, rec = cells[cid]
            require(len(rec["marks"]) == 5, f"flat column {cid} is not a five-cell")
            col = boundary5(space, geometric, key)
            if key[0] in FORMAL:
                d4d5["columns"] += 1
                require(not boundary4(space, {k: v for k, v in col.items() if v}), f"d4 d5 is not zero on column {cid}")
            flat[key] += sign * q
            raw += 1
        flat = {k: v for k, v in flat.items() if v}
        image = Counter()
        for key, q in flat.items():
            for k, v in boundary5(space, geometric, key).items():
                image[k] += q * v
        image = ident.collect(image)
        if not any(k[0] not in FORMAL for k in image):
            d4d5["groups"] += 1
        require(image == z, "the flat five-chain does not reproduce the input")
        r = {}
    elif claim["status"] == "reduced":
        exact(claim, ("status",), what="claim")
        require(not r and len(report) == 3 and report[-1]["complete"], "the trace does not reduce the input to zero")
    else:
        exact(claim, ("status", "missing_premise", "blocks"), what="claim")
        require(r, "a residual claim needs a nonzero remainder")
        require(isinstance(claim["missing_premise"], str) and claim["missing_premise"], "name the missing premise")
        residual = residual_blocks(space, r, slots if c_report else None)
        require(claim["blocks"] == residual["blocks"], "the residual blocks differ from the remainder")
    used = sorted(used_faces | used_ident)
    if claim["status"] != "flat":
        flat = flat_steps
    by_family = Counter(k[0] for k in flat)
    out = {
        "status": claim["status"], "conditional_on": used,
        "input": {"terms": len(z), "d4_zero": True, "families": dict(sorted(Counter(k[0] for k in z).items()))},
        "phases": report,
        "flattened": {"raw_support": raw, "collected_support": len(flat), "by_family": dict(sorted(by_family.items())),
                      "max_output_defect": max((FILTRATION[k[0]] for k in flat), default=0)},
        "d4d5": d4d5, "forced_zero_classes": len(ident.zero),
        "support_budget": {"complex_id": DICTIONARY, "cost_unit": "five-cube", "marks_id": digest(space.marks),
                           "orbit_basis": "B0-slot-v1", "coefficient_field": "Q", "reduction_place": None, "q": None,
                           "sector": "full", "raw_support": raw, "collected_support": len(flat)},
        "scope": "this finite input in the formal dictionary of DEFECT §2-§5"
                 + (", conditional on the geometric premises listed" if used else ""),
    }
    if c_report is not None:
        out["quadruple"] = c_report
        if slots is not None:
            sums = sorted({s for s, _, w in slots if any(w)})
            if len(sums) <= 8:
                form = [1] if space.group.kind == "integer" else []
                guard = separation([space.group.free(s) for s in sums], form)
                out["separation"] = guard
                require(not guard["separated"] or not any(sum(w) for _, _, w in slots),
                        "a nonzero block total contradicts the separated sums")
            else:
                out["separation"] = {"sums": len(sums), "separated": None, "reason": "more than eight sums"}
    if residual is not None:
        out["residual"] = residual
        out["missing_premise"] = claim["missing_premise"]
    return out


def residual_blocks(space, r, slots):
    """The nonzero-total blocks of the remainder, each with a separator on its three slots."""
    require(slots is not None and all(k[0] == "T" and is_c(k) for k in r if k[0] == "T"),
            "a residual is reported only after the root pairs are consumed")
    blocks = []
    remaining = {k: v for k, v in r.items() if k[0] == "T"}
    _, current, _ = quadruple(space, remaining) if remaining else (None, [], None)
    require(current is not None, "the remainder's quadruple part is not a cycle")
    for s, pairs, w in current:
        total = sum(w)
        if total:
            blocks.append({"sum": s, "pairs": [list(p) for p in pairs], "slots": [text(x) for x in w],
                           "total": text(total), "separator": ["1", "1", "1"]})
    return {"blocks": blocks, "terms": len(r),
            "note": "each separator sums the block's three slots: it vanishes on both fillings and equals the total here"}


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
    if len(argv) != 1:
        print((__doc__ or "usage: TRACE.json").partition("\n")[0], file=sys.stderr)
        return 2
    try:
        result = check(strict_load(Path(argv[0]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
