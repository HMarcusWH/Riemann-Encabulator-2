"""Regenerate formal compression entirely from integer data and test rejection.

Run with paths to encabulator-solver and Lean 4.37.1. The source verifier
never relies on the native producer's verdict or a user's Lean source.
"""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
spec = spec_from_file_location("composition", ROOT / "companions/discovery/composition.py")
c = module_from_spec(spec)
spec.loader.exec_module(c)
v = c.v
formal = v.load("check_composition_schur")
example = c.read(ROOT / "companions/solver/examples/composition/integral_schur.json")
if not __debug__:
    raise RuntimeError("Enable assertions for qualification")


def controls(lean, q, proof):
    def reject(f, reason):
        try:
            f()
        except ValueError as exc:
            assert reason in str(exc), exc
        else:
            raise AssertionError("incorrect proof accepted")

    reject(lambda: v.check(q, proof), "formal checker unavailable")
    forged = deepcopy(proof)
    forged["formal_receipt"]["proof"] += "\n#check True"
    reject(lambda: v.check(q, forged, lean=lean), "changed integral formal receipt")
    # Challenge the translation in isolation, bypassing arithmetic preflight.
    # This never compiles a received proof. Only integers in a fixed local
    # fixture change, and the trusted renderer constructs all terms.
    for field in ("homotopy", "torsion", "filtration", "obstruction"):
        s = deepcopy(q["objects"][q["subject"]])
        candidate = deepcopy(proof["candidate"])
        nodes = [n["evidence"] for n in candidate["nodes"]]
        if field == "homotopy":
            nodes[1]["homotopy"][0][0][0] = "-1"
        elif field == "torsion":
            nodes[2]["reduced"]["differentials"][0][0][0] = "1"
        elif field == "filtration":
            s["index"]["absolute"][1][0] = 1
        else:
            s["rhs"] = ["0", "2"]
        reject(lambda: formal.certify(s, candidate, lean), "Submitted rejected by Lean")
    # Mutating a returned receipt in the same interpreter must not change
    # either the verification pins or the cached transitive axiom audit.
    metadata = proof["formal_receipt"]
    metadata["checked"]["Boardman"]["axioms"].append("caller_edit")
    reject(lambda: v.check(q, proof, lean=lean), "changed integral formal receipt")
    metadata["checked"]["Boardman"]["axioms"].pop()
    metadata["modules"]["Boardman"] = "0" * 64
    assert formal.PINS["Boardman"] != "0" * 64
    reject(lambda: v.check(q, proof, lean=lean), "changed integral formal receipt")
    print("PASS compiler absent, altered receipt, isolated metadata and four kernel refusals", flush=True)


def qualify(solver, lean):
    native = c.backend(solver)
    q = deepcopy(example)
    q["objective"]["formal"] = True
    assert c.solve(q, native)["missing"] == ["formal_checker"]
    for mode in ("direct_sum", "product", "completion"):
        q["objects"][q["subject"]]["index"]["assembly"] = mode
        ans = c.solve(q, native, lean=lean)
        assert ans["status"] == "checked" and ans["objective_met"]
        proof = ans["proof"]
        receipt = proof["formal_receipt"]
        verified = v.check(q, proof, lean=lean)
        assert verified == ans["verification"] and verified["formal"]
        assert verified["conclusion"]["reduced"]["differentials"] == [[["2"]]]
        assert receipt["modules"].keys() == set(formal.MODULES)
        checked = native("composition", "check", dict(request=q, candidate=proof["candidate"]))
        assert not checked["formal"] and checked["requires_lean"]
        print("PASS", mode, receipt["checked"]["Submitted"], flush=True)
        if mode == "direct_sum":
            controls(lean, q, proof)

    for w, ds, j, rhs in [
        (
            [[0], [0, 0], [0, 0], [0]],
            [[["-1"], ["1"]], [["1", "1"], ["2", "2"]], [["2", "-1"]]],
            1,
            ["1", "2"],
        ),
        ([[0, 0, 0], [0, 0]], [[["2", "3", "4"], ["4", "6", "8"]]], 0, ["0", "2"]),
        ([[], []], [[]], 0, []),
        ([[], [0]], [[[]]], 0, ["1"]),
        ([[0], []], [[]], 0, []),
        ([[0], [0]], [[["1"]]], 0, ["2"]),
        ([[0], [0]], [[["-2"]]], 0, ["1"]),
        ([[-1, 3], [-1, 3]], [[["1", "0"], [str(10**100), "1"]]], 0, None),
    ]:
        q["objects"][q["subject"]].update(
            index=None, weights=w, differentials=ds, degree=j, pivot=None, rhs=rhs
        )
        ans = c.solve(q, native, lean=lean)
        assert ans["status"] == "checked" and ans["verification"]["formal"]
        assert ans["objective_met"] is (ans["verification"]["conclusion"]["cancelled"] > 0)
    print("PASS eight finite cases including empty groups, adjacent maps and free obstruction")


if __name__ == "__main__":
    qualify(*sys.argv[1:])
