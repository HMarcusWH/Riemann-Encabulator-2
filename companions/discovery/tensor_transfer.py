"""Bounded proposals for two research cases. The separate checker owns admission."""
from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path

_spec = spec_from_file_location("_transfer_check", Path(__file__).resolve().parents[2]
                                / "verification/check_tensor_transfer.py")
judge = module_from_spec(_spec)
_spec.loader.exec_module(judge)


def propose_gain(goal, meter=None):
    cap, eps, polys = judge.progression(goal)
    size = max(map(len, polys))
    lanes, initial, final, charge, *slacks = [list(p) + [0]*(size-len(p)) for p in polys]
    gap = [j - h - c - (cap + eps)*n for n, h, j, c in zip(lanes, initial, final, charge)]
    lanes[0] -= 1

    if meter is not None:
        meter.update(unit="tail_trials", count=0)

    def trial(index):
        if meter is not None:
            meter["count"] += 1
        first = goal["origin"] + goal["stride"] * index
        if first < goal["cap_from"]:
            return None
        rows = []
        for polynomial in (lanes, gap, *slacks):
            values = []
            for j in range(size):
                s = first + j * goal["stride"]
                value = 0
                for c in reversed(polynomial):
                    value = value * s + c
                values.append(value)
            row = []
            while values:
                if values[0] < 0:
                    return None
                row.append(str(values[0]))
                values = [b-a for a, b in zip(values, values[1:])]
            rows.append(row)
        return dict(goal_sha256=judge.digest(goal), start_index=index, newton=rows)

    # A shift by one replaces each forward difference by itself plus the
    # next one. Once all are nonnegative, every later index also works.
    # Start on the first scale on which the cap is available. Retain the
    # successful endpoint so bisection need not build its witness twice.
    stride = goal["stride"]
    hi = max(0, (goal["cap_from"] - goal["origin"] + stride - 1) // stride)
    lo = hi - 1
    while (best := trial(hi)) is None:
        if hi == judge.MAX_INDEX:
            return None
        lo, hi = hi, min(judge.MAX_INDEX, 2 * hi + 1)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        candidate = trial(mid)
        if candidate is None:
            lo = mid
        else:
            hi, best = mid, candidate
    return best


def propose_lifts(goal, meter=None):
    targets, cells = judge.lift_data(goal)
    # Pay each forced contribution once. This keeps the original ordering
    # among real choices and makes every internal search node branch at
    # least twice. With N assignments the full tree now has <= 2*N-1 nodes.
    width = len(cells)
    positions = [i for i, cell in enumerate(cells) if len(cell) > 1]
    if len(positions) != width:
        fixed = [cell[0] for cell in cells if len(cell) == 1]
        cells = [cells[i] for i in positions]
        targets = [t - sum(col) for t, col in zip(targets, zip(*fixed))]
    # Row-wise maxima bound unmade choices. They can disprove a partial
    # assignment but cannot certify one common choice across scenarios.
    suffix = [[0] * len(targets)]
    for cell in reversed(cells):
        suffix.append([a + max(col) for a, col in zip(suffix[-1], zip(*cell))])
    if meter is not None:
        meter.update(unit="partial_assignments_visited", count=0)
    stack = [((), targets)]
    for _ in range(20_000):
        if not stack:
            if prod(map(len, cells)) <= judge.MAX_ENUM:
                return dict(goal_sha256=judge.digest(goal), choices=None)
            return None
        choices, remaining = stack.pop()
        if meter is not None:
            meter["count"] += 1
        k = len(choices)
        if any(x > bound for x, bound in zip(remaining, suffix[len(cells)-k])):
            continue
        if k == len(cells):
            full = [0] * width
            for i, selected in zip(positions, choices, strict=True):
                full[i] = selected
            return dict(goal_sha256=judge.digest(goal), choices=full)
        for i in reversed(range(len(cells[k]))):
            stack.append((choices + (i,), [a-b for a, b in zip(remaining, cells[k][i])]))
    return None
