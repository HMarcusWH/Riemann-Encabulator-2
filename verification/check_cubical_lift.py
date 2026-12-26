"""B3 mixed-sum continuation with cold R1/R2 and a grouped R3 replay in the full cell basis.

    python3 -IB verification/check_cubical_lift.py GOAL.json EVIDENCE.json

The caller retains a B3 residual trace with its face table, identifications and
authorized premises. Every group is a list of [five-cell id, coefficient] pairs
in that basis. No projected relation or target matrix is accepted as input.
"""

from collections import Counter
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_cubical as cube
from check_enlargement import check_sequence
from check_pivot_trace import check_trace
from pivot_common import cli, doc, fields, linear, matrix, require


def accumulate(dst, pairs, factor=1):
    for k, v in pairs:
        dst[k] += factor*v


def columns(keys, images):
    where = {k: i for i, k in enumerate(keys)}
    return doc(len(keys), len(images), ((where[k], j, v) for j, image in enumerate(images)
                                        for k, v in image.items()))


def block_test(space, image):
    """Return all nonzero block sums. A non-C row makes this compression unavailable."""
    part = {k: v for k, v in image.items() if k[0] == "T"}
    if not all(cube.is_c(k) for k in part):
        return None
    if not part:
        return []
    _, slots, _ = cube.quadruple(space, part)
    require(slots is not None, "non-closed quadruple part")
    return [{"sum": s, "pairs": [list(p) for p in pairs], "total": str(sum(values))}
            for s, pairs, values in slots if sum(values)]


def prepare(goal):
    """Build the exact labelled R2 problem and d4 from the retained dictionary."""
    fields(goal, "trace groups old_columns")
    trace, groups = goal["trace"], goal["groups"]
    require(type(groups) is list and len(groups) <= 1024 and all(type(g) is list and g for g in groups)
            and sum(map(len, groups)) <= 10000, "expected at most 1024 groups and 10000 five-cells")
    old = linear.index(goal["old_columns"], len(groups)+1)
    summary = cube.check(trace)
    require(summary["status"] == "residual", "expected a retained B3 residual trace")
    space, authorized, cells = cube.read(trace)
    geometric, _ = cube.faces(space, cells, authorized, trace["face_maps"])
    ident, _ = cube.identify(space, cells, authorized, trace["identifications"])
    z = cube.canonical_chain(cells, cube.coefficients(cells, trace["input_cycle"], "cycle"))
    prefix = Counter()
    for phase in trace["phases"]:
        for step in phase["steps"]:
            accumulate(prefix, cube.coefficients(cells, step["columns"], "prefix"))

    def expand(entries):
        result = Counter()
        for cid, q in entries:
            key, sign, rec = cells[cid]
            require(rec["degree"] == 5 and key[0] in ("F", "T", "Q"), "unauthorized five-cell")
            accumulate(result, cube.boundary5(space, geometric, key).items(), sign*q)
        return ident.collect(result)

    residual = cube.subtract(z, expand(prefix.items()))
    require(residual and all(k[0] in cube.FORMAL for k in residual)
            and not cube.boundary4(space, residual), "unresolved geometric rows in the B3 prefix")
    images, sums, entries = [], [], []
    for j, group in enumerate(groups):
        terms = cube.coefficients(cells, group, f"group {j}")
        image = expand(terms)
        require(image and all(k[0] in cube.FORMAL for k in image), "zero column or uncancelled J face")
        require(not cube.boundary4(space, image), "added column does not satisfy d4 d5 = 0")
        images.append(image)
        sums.append(block_test(space, image))
        entries.append(terms)
    # Include every row touched by any extra group, even when absent from the target.
    rows = sorted(set(residual).union(*images))
    require(len(rows) <= 100000, "too many lifted rows")
    differential = [cube.boundary4(space, {key: 1}) for key in rows]
    J = columns(sorted(set().union(*differential)), differential)
    T = columns(rows, [residual])
    names = [cube.canonical(cube.jsonable(key)).decode() for key in rows]
    origins = [f"group-{j}" for j in range(len(groups))]

    def stage(end):
        return dict(rows=names, relations=origins[:end], targets=["remaining-four-cycle"],
                    S=columns(rows, images[:end]), T=T)

    stages, transitions = [stage(old)], []
    if old < len(groups):
        stages.append(stage(len(groups)))
        transitions.append(dict(rows=list(range(len(rows))), relations=list(range(old)), targets=[0],
                                added_relations=origins[old:]))
    seq = dict(stages=stages, transitions=transitions, stop_on_success=False)
    require(linear.product_is_zero(matrix(J), matrix(stages[-1]["S"])), "lifted J S is nonzero")
    require(linear.product_is_zero(matrix(J), matrix(T)), "lifted target is not closed")
    return seq, J, rows, summary, prefix, entries, sums, residual


def operands(goal):
    """Return (R2 goal, d4) for a cold proposer. Replay always reconstructs both."""
    return prepare(goal)[:2]


def check_lift(goal, evidence):
    cube.exact(evidence, ("certificates",), optional=("gap", "descent"), what="lift evidence")
    seq, J, rows, summary, flat, groups, sums, residual = prepare(goal)
    stage, certs = seq["stages"][-1], evidence["certificates"]
    r2 = check_sequence(seq, {"certificates": certs})
    old = goal["old_columns"]

    def bs(values):
        if any(values):
            return False
        return None if None in values else True

    out = dict(checked=True, scope=summary["scope"], conditional_on=summary["conditional_on"],
               goal_sha256=cube.digest(goal), r2=r2, old_BS_zero=bs(sums[:old]), BS_zero=bs(sums),
               column_block_totals=sums, route="full_original_basis", gap=None)
    if "gap" in evidence:
        require(type(evidence["gap"]) is dict and evidence["gap"].get("kind") == "gap", "expected a gap certificate")
        out["gap"] = linear.check(evidence["gap"], J, stage["S"])["gap"]
    if r2["stages"][-1]["residual_dimension"]:
        require("descent" not in evidence, "no completed descent for a nonzero residual")
        require(out["gap"] != 0, "a separated target contradicts a zero gap")
        # A B1 separator describes only the original block space. The new dual
        # annihilates the enlarged space, including every lower and exterior row.
        return dict(out, status="residual", residual=summary["residual"],
                    remainder=cube.chain_json(residual), missing_premise=summary["missing_premise"],
                    open_obligations=[summary["missing_premise"]], separator=certs[-1]["certificate"]["Y"])
    coeff = linear.reduction_combination(certs[-1]["certificate"], [Fraction(1)])
    require(coeff is not None, "nonzero remainder in full basis")
    sparse = [[i, str(v)] for i, v in enumerate(coeff) if v]
    phases = ["orbit_blocks", "lower_chain"]
    trace_goal = dict(rows=stage["rows"], origins=stage["relations"], rank=0, S=stage["S"], J=J,
                      target=[[i, v] for i, _, v in stage["T"]["entries"]], phases=phases,
                      order=[[int(key[0] == "F"), 0] for key in rows], base=len(groups),
                      children={}, max_support=len(groups), max_denominator=max(x.denominator for x in coeff))
    phase = phases[int(all(key[0] == "F" for key in residual))]
    one_step = dict(steps=[dict(phase=phase, coefficients=sparse, children=[])], base=[], children={})
    r3 = check_trace(trace_goal, evidence.get("descent", one_step))
    require(r3["coefficients"] == sparse, "R3 coefficients differ from the checked R1 lift")
    for group, value in zip(groups, coeff, strict=True):
        accumulate(flat, group, value)
    chain = [[cid, str(q)] for cid, q in sorted(flat.items()) if q]
    # Re-expand original five-cells, including the already consumed B3 prefix.
    verified = cube.check(dict(goal["trace"], phases=[], claim=dict(status="flat", chain=chain)))
    require(verified["conditional_on"] == summary["conditional_on"], "changed geometric premises")
    return dict(out, status="reduced", descent=r3, chain=chain, flattened=verified["flattened"])


if __name__ == "__main__":
    cli(check_lift)
