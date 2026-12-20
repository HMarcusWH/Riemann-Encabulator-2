"""Dévissage engine for rational Beilinson–Soulé vanishing (characteristic 0).

Representation (abstract model, type 4 in the README taxonomy): a cell is
(field_class, q, p) and stands for the statement  H^p(F, Q(q)) = 0  for EVERY
field F in the class.  Rules are the proved implications of proofs/*.md:

  W0     weight 0:  H^p(F,Q(0)) = 0 for p != 0                   (Kahn p.365)
  W1     weight 1:  H^p(F,Q(1)) = 0 for p != 1                   (Kahn p.365)
  BOREL  number fields: H^p = 0 for p <= 0, q >= 1               (Borel–Beilinson; Déglise (1.2.vanish))
  LINE   V(k(t),q,p) <= V(k,q,p) & V(L,q-1,p-1) for all finite L/k        (Lemma L1)
  CURVE  V(FG_{d+1},q,p) <= V(FG_d,q,p) & V(FG_d,q-1,p-1)
                              & V(FG_d,q-1,p-2) & H1(d,q,p)               (Theorem H step)
  DESC   V(F,q,p) <= V(M,q,p) for M/F finite                               (transfer)

Field classes:
  NF        number fields (delta = 1)
  PT{m}     k(t_1..t_m), k a number field (delta = m+1); finite extensions of PT{m} lie in FG{m+1}
  FS{m}     subfields F with [M:F] < inf for some M in PT{m} (e.g. geometrically rational varieties)
  FG{d}     all finitely generated fields with delta = d
H1(d,q,p) is the open atom  Hom(M_1(C), Q(q)[p]) = 0  for all curves C over all fields of
delta = d.  No atom is ever assumed true unless passed in `assume`.

The engine computes the least fixpoint of the rules and, for each unproved target cell,
the set of open H1 atoms whose truth would prove it (one level of explanation).
A cell proved here is a theorem about the real objects ONLY through the bridge lemmas
cited in each rule; the engine itself certifies bookkeeping, not mathematics.
"""
from __future__ import annotations

import itertools
import json
import sys

QMAX, PMIN, DMAX = 5, -4, 4


def cells():
    classes = ["NF"] + [f"PT{m}" for m in range(1, DMAX)] + [f"FS{m}" for m in range(1, DMAX)] + [
        f"FG{d}" for d in range(1, DMAX + 1)
    ]
    # Each CURVE step reads degree p-2 one level down, so track 2*DMAX extra degrees
    # (finite-truncation edge effect found in the first run; see research-log.md).
    for c, q, p in itertools.product(classes, range(0, QMAX + 1), range(PMIN - 2 * DMAX - 2, 1)):
        yield (c, q, p)


def finite_ext_class(c: str) -> str:
    """Class containing all finite extensions of members of c."""
    if c == "NF":
        return "NF"
    if c.startswith("PT"):
        return f"FG{int(c[2:]) + 1}"
    raise ValueError(c)


def saturate(assume=frozenset()):
    proved: dict = {}

    def V(c, q, p):
        if q < 0 or p > 0:
            return True  # outside the tracked region: not used as a vanishing input
        return (c, q, p) in proved

    changed = True
    while changed:
        changed = False
        for cell in cells():
            if cell in proved:
                continue
            c, q, p = cell
            why = None
            if q == 0 and p != 0:
                why = "W0"
            elif q == 1 and p != 1:
                why = "W1"
            elif q >= 1 and p <= 0 and (c == "NF" or c == "FG1"):
                why = "BOREL"
            elif c.startswith("PT") and q >= 1:
                m = int(c[2:])
                base = "NF" if m == 1 else f"PT{m - 1}"
                fin = finite_ext_class(base)
                if V(base, q, p) and V(fin, q - 1, p - 1):
                    why = f"LINE[{base},{fin}]"
            elif c.startswith("FS"):
                if V(f"PT{c[2:]}", q, p):
                    why = f"DESC[PT{c[2:]}]"
            elif c.startswith("FG") and q >= 2:
                d = int(c[2:]) - 1
                lo = f"FG{d}"
                if (
                    V(lo, q, p)
                    and V(lo, q - 1, p - 1)
                    and V(lo, q - 1, p - 2)
                    and ((d, q, p) in assume)
                ):
                    why = f"CURVE[{lo}]+H1({d},{q},{p})"
            if why:
                proved[cell] = why
                changed = True
    return proved


def known(c, q, p):
    """Base facts valid at every degree (not limited by the truncation window)."""
    return (q == 0 and p != 0) or (q == 1 and p != 1) or (c in ("NF", "FG1") and q >= 1 and p <= 0)


def needed_atoms(cell, proved, depth=6):
    """Open H1 atoms on which an unproved cell hinges (minimal over the rule tree)."""
    c, q, p = cell
    if cell in proved or q < 0 or p > 0 or known(c, q, p):
        return set()
    if depth == 0:
        return {("?", c, q, p)}
    out = set()
    if c.startswith("PT"):
        m = int(c[2:])
        base = "NF" if m == 1 else f"PT{m - 1}"
        fin = finite_ext_class(base)
        out |= needed_atoms((base, q, p), proved, depth - 1)
        out |= needed_atoms((fin, q - 1, p - 1), proved, depth - 1)
    elif c.startswith("FS"):
        out |= needed_atoms((f"PT{c[2:]}", q, p), proved, depth - 1)
    elif c.startswith("FG"):
        d = int(c[2:]) - 1
        lo = f"FG{d}"
        out.add(("H1", d, q, p))
        for sub in [(lo, q, p), (lo, q - 1, p - 1), (lo, q - 1, p - 2)]:
            out |= needed_atoms(sub, proved, depth - 1)
    return out


def report(assume=frozenset()):
    proved = saturate(assume)
    table = {}
    for c in sorted({x[0] for x in cells()}):
        row = {}
        for q in range(1, QMAX + 1):
            bs = all((c, q, p) in proved for p in range(PMIN, 1))
            weak = all((c, q, p) in proved for p in range(PMIN, 0))
            row[q] = "BS" if bs else ("weak" if weak else "open")
        table[c] = row
    frontier = {}
    for c in table:
        for q in range(1, QMAX + 1):
            if table[c][q] != "BS":
                atoms = set()
                for p in range(PMIN, 1):
                    atoms |= needed_atoms((c, q, p), proved)
                frontier[f"{c},q={q}"] = sorted(
                    {f"H1(delta={a[1]},q={a[2]},p={a[3]})" for a in atoms if a[0] == "H1"}
                )
                break
    return {"region": {"qmax": QMAX, "pmin": PMIN, "dmax": DMAX}, "table": table, "first_open": frontier,
            "proved_count": len(proved)}


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "unconditional"
    assume = frozenset()
    if mode == "assume-h1-delta1":
        # Conditional run: assume H1 atoms for curves over number fields (delta(E)=1), all q,p.
        assume = frozenset((1, q, p) for q in range(0, QMAX + 1) for p in range(PMIN - 2 * DMAX - 2, 1))
    elif mode == "assume-h1-all":
        assume = frozenset((d, q, p) for d in range(1, DMAX + 1) for q in range(0, QMAX + 1)
                           for p in range(PMIN - 2 * DMAX - 2, 1))
    print(json.dumps({"mode": mode, **report(assume)}, indent=1, sort_keys=True))
