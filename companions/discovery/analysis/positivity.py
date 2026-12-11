"""Closed cell coverage and monotone restriction for uniform matrix positivity."""
import spectral


def _pencil(goal, interval):
    return {"kind": "spectral-inertia", "coefficients": goal["coefficients"], "interval": interval}


def _domain(goal):
    spectral._fields(goal, ("kind", "interval", "coefficients", "strict"))
    if goal["kind"] != "uniform-positive" or type(goal["strict"]) is not bool:
        raise ValueError("uniform-positive requires a boolean strict flag")
    lo, hi, _ = spectral._pencil(_pencil(goal, goal["interval"]))
    return lo, hi


def propose(goal):
    _domain(goal)
    return {"cells": [{"interval": goal["interval"],
                       "proof": spectral.propose(_pencil(goal, goal["interval"]))}]}


def verify(goal, cert):
    lo, hi = _domain(goal)
    spectral._fields(cert, ("cells",))
    cells = cert["cells"]
    if type(cells) is not list or not 1 <= len(cells) <= 16:
        raise ValueError("one to sixteen ordered cells required")
    covered = lo
    for item in cells:
        spectral._fields(item, ("interval", "proof"))
        source = _pencil(goal, item["interval"])
        left, right, _ = spectral._pencil(source)
        if left > covered or right <= covered or covered >= hi:
            raise ValueError("cell gap or redundant cell")
        profile = spectral.verify(source, item["proof"])
        for record in profile["endpoints"] + profile["exceptional"] + profile["openCells"]:
            _, negative, zero = record["inertia"]
            if negative or (goal["strict"] and zero):
                raise ValueError("positivity fails on this certified cell")
        covered = right
    if covered < hi:
        raise ValueError("uncovered right endpoint")
    return {"status": "established", "interval": goal["interval"], "strict": goal["strict"],
            "coverage_cells": len(cells)}


def samples():
    return [{"kind": "uniform-positive", "interval": ["-3", "3"], "strict": False,
             "coefficients": [[["0", "0"], ["0", "1"]], [["0", "1"], ["1", "0"]],
                              [["1", "0"], ["0", "0"]]]}]
