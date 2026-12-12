"""Closed cell coverage and monotone restriction for uniform matrix positivity."""
import spectral


def _pencil(goal, interval):
    return {"kind": "spectral-inertia", "coefficients": goal["coefficients"], "interval": interval}


def _domain(goal):
    spectral._fields(goal, ("kind", "interval", "coefficients", "strict"))
    if goal["kind"] != "uniform-positive" or type(goal["strict"]) is not bool:
        raise ValueError("uniform-positive requires a boolean strict flag")
    return spectral._pencil(_pencil(goal, goal["interval"]))


def propose(goal):
    lo, hi, coeff = _domain(goal)
    return {"cells": [{"interval": goal["interval"],
                       "proof": spectral._propose_inertia(
                           _pencil(goal, goal["interval"]), lo, hi, coeff)}]}


def verify(goal, cert):
    lo, hi, coeff = _domain(goal)
    spectral._fields(cert, ("cells",))
    cells = cert["cells"]
    if type(cells) is not list or not 1 <= len(cells) <= 16:
        raise ValueError("one to sixteen ordered cells required")
    covered = lo
    checked_rows = set()
    for item in cells:
        spectral._fields(item, ("interval", "proof"))
        source = _pencil(goal, item["interval"])
        left, right = map(spectral._read, spectral._array(item["interval"], 2))
        spectral._require(left < right, "a nondegenerate compact interval is required")
        if left > covered or right <= covered or covered >= hi:
            raise ValueError("cell gap or redundant cell")
        profile = spectral._verify_inertia(source, item["proof"], left, right, coeff, checked_rows)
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
