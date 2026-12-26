"""R3 · Verify grouped descent and recursive flattening against an independent goal.

    python3 -IB verification/check_pivot_trace.py GOAL.json EVIDENCE.json

Rows have a finite phase and a natural level. Earlier phases have higher
priority. A child is an independently specified smaller-rank problem whose
flattened relation and base columns are embedded in the parent's original S.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pivot_common import cli, doc, fields, labels, linear, matrix, require, sparse  # noqa: E402
from pivot_common import embedded, injection  # noqa: E402


def add(out, index, value):
    out[index] = out.get(index, 0) + value
    if not out[index]:
        del out[index]


def flatten(S, target, coeff):
    """Check R1 with g=0 on the unprojected union of relation and base columns."""
    m, n = S.rows, S.columns
    T = matrix(doc(m, 1, ((i, 0, v) for i, v in target.items())))
    X = doc(n, 1, ((i, 0, v) for i, v in coeff.items()))
    return linear.check_reduction(S, T, dict(I=[], X=X, Y=doc(0, m), C=doc(0, 1)))


def node(goal, proof, depth, remaining):
    require(depth < 32, "trace nesting limit")
    fields(goal, "rows origins rank S target J phases order base children max_support max_denominator")
    fields(proof, "steps base children")
    S = matrix(goal["S"])
    rows = labels(goal["rows"], S.rows, "rows")
    origins = labels(goal["origins"], S.columns, "origins")
    rank = linear.index(goal["rank"])
    base = linear.index(goal["base"], S.columns + 1)
    target = sparse(goal["target"], S.rows)
    if goal["J"] is not None:
        J = matrix(goal["J"])
        require(J.columns == S.rows and not any(J.apply([target.get(i, 0) for i in range(S.rows)])),
                "target not closed")
        require(linear.product_is_zero(J, S), "J S nonzero")
    phases = labels(goal["phases"], len(goal["phases"]), "phases")
    require(len(goal["order"]) == S.rows, "one level per row")
    priority = []
    for pair in goal["order"]:
        require(isinstance(pair, list) and len(pair) == 2, "order is [phase,level]")
        priority.append((-linear.index(pair[0], len(phases)), linear.index(pair[1])))
    children = goal["children"]
    require(isinstance(children, dict) and isinstance(proof["children"], dict)
            and children.keys() == proof["children"].keys(), "missing or extra child")
    require(isinstance(proof["steps"], list), "steps must be a list")
    pending = set(children)
    rem, flat, cols = target.copy(), {}, linear.by_column(S)
    for k, step in enumerate(proof["steps"]):
        remaining[0] -= 1
        require(remaining[0] >= 0, "step budget exhausted")
        fields(step, "phase coefficients children")
        where = f"step {k}, phase {step['phase']}"
        require(rem, f"{where}: extra step")
        row = max(rem, key=priority.__getitem__)
        before = priority[row]
        require(step["phase"] == phases[-before[0]], f"{where}: expected {phases[-before[0]]}")
        group = sparse(step["coefficients"], base)
        require(isinstance(step["children"], list), f"{where}: children must be a list")
        for child in step["children"]:
            require(isinstance(child, str) and child in pending, f"{where}: unknown or repeated child")
            pending.remove(child)
            link = children[child]
            fields(link, "goal rows columns phase")
            sub = link["goal"]
            require(link["phase"] == step["phase"] and linear.index(sub["rank"]) < rank,
                    f"{where}: wrong phase or rank for {child}")
            answer, child_S = node(sub, proof["children"][child], depth + 1, remaining)
            injection(sub["rows"], rows, link["rows"], "child rows")
            injection(sub["origins"], origins[:base], link["columns"], "child columns")
            embedded(child_S, S, link["rows"], link["columns"], "child")
            for j, v in answer.items():
                add(group, link["columns"][j], v)
        for j, v in group.items():
            add(flat, j, v)
            for i, a in cols.get(j, ()):
                add(rem, i, -a*v)
        after = max((priority[i] for i in rem), default=None)
        require(after is None or after < before,
                f"{where}: row {rows[row]}, {before} did not decrease to {after}")
    require(not pending, "unvisited child")
    for j, v in sparse(proof["base"], S.columns).items():
        require(j >= base, "base coefficient outside allowed suffix")
        add(flat, j, v)
    require(len(flat) <= linear.index(goal["max_support"]), "support bound")
    bound = linear.index(goal["max_denominator"])
    require(all(v.denominator <= bound for v in flat.values()), "denominator bound")
    flatten(S, target, flat)
    return flat, S


def check_trace(goal, evidence):
    remaining = [100_000]
    flat, _ = node(goal, evidence, 0, remaining)
    return dict(checked=True, steps=100_000-remaining[0], residual_dimension=0,
                coefficients=[[j, str(v)] for j, v in sorted(flat.items())])


if __name__ == "__main__":
    cli(check_trace)
