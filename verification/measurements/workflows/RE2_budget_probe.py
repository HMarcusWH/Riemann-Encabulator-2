"""Run with python3 -IBS RE2_budget_probe.py /path/to/trusted/RE2.
Read-only. Executes the checkout's Python checkers. No native solver or Lean.
Compare the archived v1 preference with the new v2 policy on the same operands.
"""
import json
import runpy
import sys
from pathlib import Path
from copy import deepcopy


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main(root):
    check = runpy.run_path(str(root / "verification/check_composition.py"))
    solver, linear = [check["load"](p) for p in ("check_solver", "check_linear")]
    digest = check["digest"]
    req = json.loads((root / "companions/solver/examples/composition.json").read_bytes())
    req["limits"]["max_attempts"] = 2

    def options(request):
        subject = check["validate"](request)
        return [r for r in check["options"](request, subject) if not r["missing"]]

    candidates = options(req)
    chosen = next(r for r in candidates if r["strategy"] == "direct")
    require(chosen["nodes"] == 1 and chosen["rule"] == "q_sparse", "fixture has changed")
    subject = check["validate"](req)
    goal = check["questions"](req, subject, chosen)["root"]
    keys, mat, (rhs,), _ = solver.compile_rows(goal)
    # The original full system is u+v=1, v=1. Use u=0, v=1.
    cert = dict(solution=[[1, "1"]], witness=None)
    leaf = dict(format="encabulator/linear-certificate-v1", kind="solve",
                certificate=cert, matrix_sha256=linear.Matrix(mat).digest(),
                rhs_sha256=linear.sha256(linear.sparse_text(linear.vector(rhs, mat["rows"]))))
    ev = dict(format="encabulator/relation-member-v1", goal_sha256=digest(goal),
              row_keys_sha256=digest(keys), leaf=leaf)
    node = dict(id="root", method="q_sparse", goal_sha256=digest(goal), parents=[], evidence=ev)
    proof = dict(format="encabulator/composition-proof-v1", request_sha256=digest(req),
                 subject_sha256=digest(subject), registry_sha256=digest(check["REGISTRY"]),
                 checker_sha256=check["checker_identity"](subject["kind"]),
                 plan_sha256=digest(chosen), formal_receipt=None,
                 candidate=dict(rule="q_sparse", strategy="direct", nodes=[node]))
    receipt = check["check"](req, proof)
    require(receipt["objective_met"] is True and receipt["conclusion"]["member"] is True,
            "direct evidence did not establish membership")
    bad = deepcopy(proof)
    bad["candidate"]["nodes"][0]["evidence"]["leaf"]["certificate"]["solution"] = [[0, "1"]]
    forced = deepcopy(req)
    forced["objective"]["required_rule"] = "same_coefficients_v1"
    hinted = deepcopy(req)
    hinted["policy"]["preferred_strategies"] = ["direct"]
    require(all(r["strategy"] != "direct" for r in options(forced)), "required rule violated")
    rejected = []
    for name, request, evidence in [("wrong vector", req, bad), ("different objective", forced, proof)]:
        try:
            check["check"](request, evidence)
        except ValueError:
            rejected.append(name)
        else:
            raise RuntimeError("unexpected acceptance of " + name)
    def order(request):
        return [(r["strategy"], r["estimate"]["min_attempts"]) for r in options(request)]
    current = deepcopy(req)
    current["policy"]["version"] = 2
    require(order(req)[0] == ("joint", 3), "legacy preference changed")
    require(order(current)[0] == ("direct", 1), "missed affordable route")
    print(json.dumps(dict(max_attempts=2, v1_order=order(req), v2_order=order(current), preferred_direct=order(hinted),
                          forced_joint=order(forced), checked_direct=receipt, rejected=rejected,
                          caveat="This tests planning and proof replay. No native solver timing or execution."),
                     indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve())
