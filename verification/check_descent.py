"""Replay finite descent witnesses for elliptic cubes of defect four and three (issue #52, B10).

    python3 -IB verification/check_descent.py WITNESS.json

Standard library only; every check is explicit, so -O changes nothing. The rules follow
DESCENT sections 1 and 2 at the pinned commit 14e8ede. The defect bookkeeping is the line
calculus of DEFECT section 1:

    delta_L = deg D - 2 deg L + #{marks transverse to L},   defect <= min over supplied L.

- **Faces and reversal.**
  - Deleting a mark lowers delta_L by one where the mark is transverse to L.
  - Modifying at a mark lowers deg D by one, and keeps L where it is aligned.
    Otherwise L becomes L(-x). So delta_L drops by one exactly at aligned marks.
  - Reversal at a mark keeps delta_L and toggles the alignment of every line there.
  - A twist adds k to every line and 2k to deg D.
- **What a witness proves.** The supplied lines give upper bounds only. A witness therefore
  proves "every other face has defect at most r - 1" from the stated lines. The existence
  of the lines and zeros is a geometric premise, listed in the output; this checker never
  verifies it.

Rules (the `rule` field):

- **`defect4_prepend` (DESCENT section 1).** It also serves as `evaluation_prepend` for
  the evaluation case of section 2, at r = 3.
  - The cell needs an aligned presentation: the distinguished line has degree 0, is
    aligned at every mark, and deg D = r.
  - The line M has degree two and is aligned at no mark.
  - The point z is listed in the zero divisor of M -> A, which has degree r - 2, and lies
    outside the marks.
  - Prepending z gives a five-cube. It is simple by DEFECT section 1, which needs
    p > deg A > 0, distinct marks and a nonsplit premise.
  - Its face forgetting z is the original cell, with coefficient -1. Every other face must
    have defect at most r - 1. Refused: a reused mark, failed simplicity, or a surviving
    defect-r face.
- **`two_pair_reorientation` (DESCENT section 2).**
  - Fibres (a, b, c) and (d, e, f) must be disjoint. Residual roots may repeat (ramified).
  - The lifts N = O(c) and P = O(f) have degree one and are aligned at their pairs.
  - Reversing one pair has sign +1. The twist normalizes the line that becomes aligned
    everywhere. The other lift then has degree two, aligned at no mark, and the cell is
    an evaluation cell. The prepend rule is replayed at the stated zero.
- **`fixed_pencil` (DESCENT section 2).** For one nonevaluation pencil with explicit fibres:
  - b = boundary of the ordinary four-mark chain a. Its rows with three distinct fibres
    must cancel separately; otherwise the surviving rows are returned as a residual.
  - The supplied filling a' uses lists on at most two fibres and has boundary b.
  - a - a' is a cycle and is coned at a fresh point.
  - The terms of a' are classified as 2+2, which the reorientation rule removes, or as
    3+1, which is returned.

The output lists the premises the conclusion rests on. Nothing here asserts a universal
cross-pencil or elliptic statement.
"""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import sys

FORMAT = "encabulator/descent-witness-v1"
SOURCE = "https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/14e8edefacce635bdb15bb309a4efbd45f609fba/roadmap/DESCENT.md"
GEOMETRIC = {
    "defect4_prepend": ["saturated-degree-two-line", "zero-of-M-to-A", "nonsplit-extension"],
    "evaluation_prepend": ["evaluation-lift-of-A(-t)", "nonsplit-extension"],
    "two_pair_reorientation": ["fibre-lift-criterion", "zero-of-P-to-A", "nonsplit-extension"],
    "fixed_pencil": ["base-point-free-cubic-pencil", "fibres-as-supplied", "two-plus-two-removal",
                     "deletion-defect-of-pencil-cells"],
}
LIMITS = {"marks": 16, "lines": 16, "cells": 256, "chain": 4096, "points": 64}


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


# --- the line calculus ------------------------------------------------------------------------

class Presentation:
    """Bundle degree, ordered marks and saturated lines with degree and aligned marks."""

    def __init__(self, degree, marks, lines, distinguished=None):
        self.degree, self.marks = degree, tuple(marks)
        self.lines = {k: (d, frozenset(a)) for k, (d, a) in lines.items()}
        self.distinguished = distinguished

    def delta(self, line):
        d, aligned = self.lines[line]
        return self.degree - 2 * d + sum(1 for m in self.marks if m not in aligned)

    def bound(self):
        return min(self.delta(k) for k in self.lines)

    def face(self, i, side):
        x = self.marks[i]
        marks = self.marks[:i] + self.marks[i + 1:]
        if side == "forget":
            lines = {k: (d, a - {x}) for k, (d, a) in self.lines.items()}
            return Presentation(self.degree, marks, lines, self.distinguished)
        lines = {k: (d if x in a else d - 1, a - {x}) for k, (d, a) in self.lines.items()}
        return Presentation(self.degree - 1, marks, lines, self.distinguished)

    def reverse(self, x):
        require(x in self.marks, f"cannot reverse {x}: not a mark")
        lines = {k: (d, a - {x}) if x in a else (d - 1, a | {x}) for k, (d, a) in self.lines.items()}
        return Presentation(self.degree - 1, self.marks, lines, self.distinguished)

    def twist(self, k):
        return Presentation(self.degree + 2 * k, self.marks, {n: (d + k, a) for n, (d, a) in self.lines.items()},
                            self.distinguished)

    def same(self, other):
        return (self.degree, self.marks, self.lines) == (other.degree, other.marks, other.lines)

    def json(self):
        return {"bundle_degree": self.degree, "marks": list(self.marks), "distinguished": self.distinguished,
                "lines": {k: {"degree": d, "aligned": [m for m in self.marks if m in a]}
                          for k, (d, a) in sorted(self.lines.items())},
                "defect_bound": self.bound()}


def read_presentation(doc):
    require(isinstance(doc, dict) and set(doc) == {"bundle_degree", "marks", "lines", "distinguished"},
            "a cell is {bundle_degree, marks, lines, distinguished}")
    marks = doc["marks"]
    require(isinstance(marks, list) and 1 <= len(marks) <= LIMITS["marks"]
            and all(isinstance(m, str) and m for m in marks), "marks are nonempty strings")
    require(len(set(marks)) == len(marks), "a cell repeats a mark")
    require(type(doc["bundle_degree"]) is int, "the bundle degree is an integer")
    lines = doc["lines"]
    require(isinstance(lines, dict) and 1 <= len(lines) <= LIMITS["lines"], "a cell lists its lines")
    out = {}
    for k, v in lines.items():
        require(isinstance(v, dict) and set(v) == {"degree", "aligned"} and type(v["degree"]) is int
                and isinstance(v["aligned"], list) and set(v["aligned"]) <= set(marks)
                and len(set(v["aligned"])) == len(v["aligned"]), f"line {k} is {{degree, aligned marks}}")
        out[k] = (v["degree"], v["aligned"])
    require(doc["distinguished"] in out, "the distinguished line is not listed")
    return Presentation(doc["bundle_degree"], marks, out, doc["distinguished"])


def aligned_presentation(p, r):
    o, aligned = p.lines[p.distinguished]
    require(o == 0 and aligned == frozenset(p.marks), "the presentation is not aligned: the distinguished line "
            "must have degree 0 and meet every flag")
    require(p.degree == r, f"deg A = {p.degree} is not the defect {r}")
    lowest = p.bound()
    require(lowest == r, f"a supplied line gives defect {lowest}, below the claimed {r}")


def simple(p):
    """DEFECT section 1: a nonsplit aligned extension with p > deg A > 0 and distinct marks is simple."""
    require(len(set(p.marks)) == len(p.marks), "the five-cube reuses a mark")
    require(len(p.marks) > p.degree > 0, f"simplicity fails: p = {len(p.marks)}, deg A = {p.degree}")


def cube_faces(cube):
    """All faces of a cube with the sign of d = sum (-1)^(i-1) (modify_i - forget_i)."""
    out = []
    for i in range(len(cube.marks)):
        for side, sign in (("modify", 1), ("forget", -1)):
            out.append(((-1) ** i * sign, i, side, cube.face(i, side)))
    return out


def prepend(p, r, line, point, zeros):
    """Prepend a zero of the line to the cell; return the five-cube faces and their bounds."""
    aligned_presentation(p, r)
    require(line in p.lines and line != p.distinguished, "the prepended line is not a second supplied line")
    d, a = p.lines[line]
    require(d == 2 and not a, "the line must have degree two and meet no marked flag")
    require(isinstance(zeros, list) and len(zeros) == r - 2 and all(isinstance(z, str) for z in zeros),
            f"the zero divisor of the line in A has degree {r - 2}")
    require(point in zeros, f"{point} is not a zero of the line in A")
    require(point not in p.marks, f"{point} is a reused mark")
    lines = {k: (dd, aa | ({point} if k in (p.distinguished, line) else set())) for k, (dd, aa) in p.lines.items()}
    cube = Presentation(p.degree, (point,) + p.marks, lines, p.distinguished)
    simple(cube)
    faces, original = [], None
    for sign, i, side, face in cube_faces(cube):
        if i == 0 and side == "forget":
            require(face.same(p) and sign == -1, "the face forgetting the new point is not the cell with sign -1")
            original = face
            continue
        bound = face.bound()
        require(bound <= r - 1, f"the {side} face at {cube.marks[i]} keeps defect {bound}")
        faces.append({"sign": sign, "position": i + 1, "side": side, "mark": cube.marks[i], "defect_bound": bound,
                      "cell": face.json()})
    require(original is not None, "the original face is missing")
    return cube, faces


# --- two-pair reorientation -------------------------------------------------------------------

def two_pair(marks, fibres, reverse, point, zeros):
    require(isinstance(marks, list) and len(marks) == 4 and len(set(marks)) == 4, "four distinct marks")
    require(isinstance(fibres, list) and len(fibres) == 2 and all(isinstance(f, list) and len(f) == 3 for f in fibres),
            "two fibres of three points")
    (a, b, c), (d, e, f) = fibres
    require(a != b and d != e, "each pair needs two distinct marks")
    require(not set(fibres[0]) & set(fibres[1]), "the two fibres are not disjoint")
    require(sorted(marks) == sorted([a, b, d, e]), "the marks are not the two pairs")
    require(isinstance(reverse, list) and sorted(reverse) in (sorted([a, b]), sorted([d, e])),
            "the reversal must be one of the two pairs")
    keep, flip = ([a, b], [d, e]) if sorted(reverse) == sorted([d, e]) else ([d, e], [a, b])
    lines = {"O": (0, marks), "N": (1, keep), "P": (1, flip)}
    p = Presentation(3, marks, lines, "O")
    aligned_presentation(p, 3)
    for line in ("N", "P"):
        require(p.delta(line) == 3, "a fibre lift does not have defect three")
    q = p
    for x in flip:
        q = q.reverse(x)
    sign = (-1) ** len(flip)
    require(sign == 1, "the reorientation must use two reversals")
    new = q.lines["N"]
    require(new[1] == frozenset(marks), "the reversal does not align the lift at every mark")
    q = q.twist(-new[0])
    q.distinguished = "N"
    require(q.lines["P"] == (2, frozenset()), "the other lift does not become a degree-two line at no mark")
    for line in q.lines:
        require(q.delta(line) == p.delta(line), "reversal changed a defect")
    cube, faces = prepend(q, 3, "P", point, zeros)
    return sign, q, cube, faces


# --- fixed-pencil simplex reduction -----------------------------------------------------------

def canonical(order, marks):
    """Sorted tuple of distinct marks and the sign of the sorting permutation, or None."""
    if len(set(marks)) != len(marks):
        return None, 0
    idx = [order[m] for m in marks]
    inversions = sum(1 for i, j in combinations(range(len(idx)), 2) if idx[i] > idx[j])
    return tuple(sorted(marks, key=order.__getitem__)), (-1) ** inversions


def boundary(order, chain):
    out = {}
    for key, value in chain.items():
        for i in range(len(key)):
            face, sign = canonical(order, key[:i] + key[i + 1:])
            out[face] = out.get(face, 0) + (-1) ** i * sign * value
    return {k: v for k, v in out.items() if v}


def read_chain(order, rows, size, what):
    require(isinstance(rows, list) and len(rows) <= LIMITS["chain"], f"{what} is a list of [marks, coefficient]")
    out = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == 2 and isinstance(row[0], list) and len(row[0]) == size,
                f"{what} rows are [[{size} marks], coefficient]")
        require(all(m in order for m in row[0]), f"{what} uses a point outside the pencil")
        value = row[1]
        require(isinstance(value, (int, str)) and not isinstance(value, bool), "coefficients are integers or rationals")
        key, sign = canonical(order, list(row[0]))
        require(key is not None, f"{what} repeats a mark")
        out[key] = out.get(key, 0) + sign * Fraction(value)
    return {k: v for k, v in out.items() if v}


def fixed_pencil(doc):
    pencil = doc["pencil"]
    require(isinstance(pencil, dict) and set(pencil) == {"id", "evaluation", "fibres"}, "a pencil is {id, evaluation, "
            "fibres}")
    require(pencil["evaluation"] is False, "the fixed-pencil reduction is for nonevaluation pencils")
    fibres = pencil["fibres"]
    require(isinstance(fibres, list) and all(isinstance(f, list) and len(f) == 3 for f in fibres),
            "fibres are triples, repeats allowed")
    fibre_of, order = {}, {}
    for k, f in enumerate(fibres):
        for x in f:
            require(isinstance(x, str) and x, "points are nonempty strings")
            require(fibre_of.get(x, k) == k, f"{x} lies in two fibres")
            fibre_of[x] = k
            order.setdefault(x, len(order))
    require(len(order) <= LIMITS["points"], "too many points")
    occupied = lambda key: len({fibre_of[m] for m in key})  # noqa: E731
    a = read_chain(order, doc["chain"], 4, "the chain")
    b = boundary(order, a)
    surviving = {k: v for k, v in b.items() if occupied(k) == 3}
    result = {"pencil": pencil["id"], "terms": len(a), "max_fibres_in_chain": max(map(occupied, a), default=0),
              "boundary_rows": len(b)}
    if surviving:
        result.update({"status": "residual", "reason": "rows with three distinct fibres do not cancel separately",
                       "residual_rows": [[list(k), str(v)] for k, v in sorted(surviving.items(),
                                                                             key=lambda kv: [order[m] for m in kv[0]])]})
        return result
    filling = read_chain(order, doc["filling"], 4, "the filling")
    require(all(occupied(k) <= 2 for k in filling), "the filling uses a list on three fibres")
    require(boundary(order, filling) == b, "the filling does not have boundary b")
    c = {k: a.get(k, 0) - filling.get(k, 0) for k in set(a) | set(filling)}
    c = {k: v for k, v in c.items() if v}
    require(not boundary(order, c), "a - a' is not a cycle")
    p = doc["fresh_point"]
    require(isinstance(p, str) and p and all(p not in k for k in c), "the cone point is not fresh")
    order_p = dict(order)
    order_p.setdefault(p, -1)
    cone = {}
    for key, value in c.items():
        k, sign = canonical(order_p, [p] + list(key))
        cone[k] = cone.get(k, 0) + sign * value
    require(boundary(order_p, cone) == c, "the cone does not bound a - a'")
    patterns = {}
    for key in filling:
        sizes = tuple(sorted((sum(1 for m in key if fibre_of[m] == f) for f in {fibre_of[m] for m in key}),
                             reverse=True))
        require(sizes in ((2, 2), (3, 1)), f"unexpected fibre pattern {sizes}")
        patterns.setdefault(sizes, {})[key] = filling[key]
    remaining = patterns.get((3, 1), {})
    result.update({"status": "reduced", "filling_terms": len(filling), "max_fibres_in_filling":
                   max(map(occupied, filling), default=0), "cone_terms": len(cone),
                   "two_plus_two_removed": len(patterns.get((2, 2), {})),
                   "three_plus_one": [[list(k), str(v)] for k, v in sorted(remaining.items(),
                                                                          key=lambda kv: [order[m] for m in kv[0]])]})
    return result


# --- documents --------------------------------------------------------------------------------

def check(doc):
    require(isinstance(doc, dict) and doc.get("format") == FORMAT, "unknown witness format")
    rule = doc.get("rule")
    require(rule in GEOMETRIC, f"unknown rule {rule!r}")
    require(doc.get("source") == SOURCE, "the witness must cite the pinned DESCENT source")
    premises = doc.get("premises")
    require(isinstance(premises, list) and all(isinstance(p, str) for p in premises), "premises are strings")
    missing = [p for p in GEOMETRIC[rule] if p not in premises]
    require(not missing, f"the witness omits the premises {missing}")
    out = {"format": FORMAT, "rule": rule, "conditional_on": sorted(premises), "source": SOURCE}
    if rule in ("defect4_prepend", "evaluation_prepend"):
        require(set(doc) == {"format", "rule", "source", "premises", "defect", "cells"},
                "a prepend witness is {defect, cells, ...}")
        r = 4 if rule == "defect4_prepend" else 3
        require(doc["defect"] == r, f"{rule} works at defect {r}")
        cells = doc["cells"]
        require(isinstance(cells, list) and 1 <= len(cells) <= LIMITS["cells"], "cells is a nonempty list")
        corrected, rows = [], 0
        for entry in cells:
            require(isinstance(entry, dict) and set(entry) == {"cell", "coefficient", "line", "point", "zeros"},
                    "a prepend entry is {cell, coefficient, line, point, zeros}")
            coefficient = entry["coefficient"]
            require(type(coefficient) is int and coefficient, "the coefficient is a nonzero integer")
            p = read_presentation(entry["cell"])
            if rule == "evaluation_prepend":
                require(len(entry["zeros"]) == 1, "an evaluation line meets the distinguished line at one point")
            _, faces = prepend(p, r, entry["line"], entry["point"], entry["zeros"])
            rows += len(faces)
            corrected.append({"point": entry["point"], "removed": entry["cell"]["marks"], "coefficient": coefficient,
                              "added_faces": [dict(f, coefficient=coefficient * f["sign"]) for f in faces],
                              "max_added_defect": max(f["defect_bound"] for f in faces)})
        out.update({"status": "reduced", "defect": r, "corrections": len(corrected), "added_rows": rows,
                    "max_output_defect": max(c["max_added_defect"] for c in corrected), "terms": corrected})
        return out
    if rule == "two_pair_reorientation":
        require(set(doc) == {"format", "rule", "source", "premises", "marks", "fibres", "reverse", "point", "zeros"},
                "a reorientation witness is {marks, fibres, reverse, point, zeros, ...}")
        sign, q, _, faces = two_pair(doc["marks"], doc["fibres"], doc["reverse"], doc["point"], doc["zeros"])
        ramified = [k for k, f in enumerate(doc["fibres"]) if len(set(f)) < 3]
        out.update({"status": "reduced", "sign": sign, "evaluation_presentation": q.json(), "ramified_fibres": ramified,
                    "added_rows": len(faces), "max_output_defect": max(f["defect_bound"] for f in faces)})
        return out
    require(set(doc) == {"format", "rule", "source", "premises", "pencil", "chain", "filling", "fresh_point"},
            "a fixed-pencil witness is {pencil, chain, filling, fresh_point, ...}")
    out.update(fixed_pencil(doc))
    return out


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
        print((__doc__ or "usage: WITNESS.json").partition("\n")[0], file=sys.stderr)
        return 2
    try:
        out = check(strict_load(Path(argv[0]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(out, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
