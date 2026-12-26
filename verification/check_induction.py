"""U9c. Validate a finite telescoping rule and its open proof obligations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pivot_common import cli, doc, fields, linear, require  # noqa: E402
from check_pivot_trace import check_trace  # noqa: E402

FORMAT = "encabulator/reduction-obligations-v1"
RULE = "path/difference-two-v1"
STATEMENT = ("∀ w i : Nat, ((List.range w).map (fun j => "
             "pathDelta (j+1) i - pathDelta j i)).sum = pathDelta w i - pathDelta 0 i")
GOAL = {"domain": "Nat", "rule": RULE, "coordinates": "e_w-e_0", "grammar": ["pad", "shift"],
        "statement": STATEMENT}
NODES = {
    "coverage": ("every natural is 0, 1 or n+2", []),
    "base0": ("T_0=0", []),
    "base1": ("T_1=r_0", []),
    "padding": ("embed each old basis vector with two trailing zeros", []),
    "substitution": ("the two new relation labels are n and n+1", ["padding"]),
    "identity": ("T_(n+2)=pad(T_n)+r_n+r_(n+1)", ["substitution"]),
    "measure": ("w is a natural", []),
    "decrease": ("n<n+2", ["measure"]),
    "conclusion": (STATEMENT, ["coverage", "base0", "base1", "identity", "decrease"]),
}


def path_goal(w):
    names = [f"r{i}" for i in range(w)]
    entries = [(i+d, i, 2*d-1) for i in range(w) for d in (0,1)]
    return dict(rows=[f"e{i}" for i in range(w+1)], origins=names, rank=0, S=doc(w+1, w, entries),
                target=[[0,"-1"],[w,"1"]] if w else [], J=None, phases=["tail"],
                order=[[0,i] for i in range(w+1)], base=w, children={}, max_support=w, max_denominator=1)


def check_obligations(goal, evidence):
    require(goal == GOAL, "unsupported quantified target or mismatched statement")
    fields(evidence, "format rule source measure encoding bases branch obligations seeds")
    require(evidence["format"] == FORMAT and evidence["rule"] == RULE, "unknown rule format")
    require(evidence["encoding"] == "original" and evidence["measure"] == "w:Nat",
            "expected original coordinates and a natural measure")
    require(isinstance(evidence["source"], str) and len(evidence["source"]) == 40
            and all(c in "0123456789abcdef" for c in evidence["source"]), "bad source pin")
    require(linear.canonical(evidence["bases"]) == linear.canonical([0,1]), "base coverage")
    expected = {"guard":"n+2", "child":"n", "pad":2, "shifts":[0,1],
                "coefficients":["1","1"], "decrease":2, "direction":"equality"}
    require(linear.canonical(evidence["branch"]) == linear.canonical(expected),
            "unsupported recursive branch, padding or decrease")
    nodes = evidence["obligations"]
    expected_nodes = [{"id":k, "goal":s, "parents":parents} for k,(s,parents) in NODES.items()]
    require(nodes == expected_nodes, "missing or changed proof obligation")
    seeds = evidence["seeds"]
    require(isinstance(seeds, list) and 4 <= len(seeds) <= 64, "need consecutive even and odd seeds")
    for w, seed in enumerate(seeds):
        fields(seed, "width proof")
        require(linear.index(seed["width"]) == w, "seed coverage")
        checked = check_trace(path_goal(w), seed["proof"])
        require(checked["coefficients"] == [[i,"1"] for i in range(w)], "bad seed coefficients")
    # These traces establish only the listed widths. Only the pinned Lean driver
    # can issue a kernel result, never a flag or receipt supplied as evidence.
    return dict(finite_checked=list(range(len(seeds))), source_generated=False, kernel_instance=False,
                kernel_general_conditional=False, kernel_general_closed=False, open=list(NODES))


if __name__ == "__main__":
    cli(check_obligations)
