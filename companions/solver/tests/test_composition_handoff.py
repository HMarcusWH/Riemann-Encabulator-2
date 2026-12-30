"""Round-trip every composition strategy and its authorized case projection.

python -IB companions/solver/tests/test_composition_handoff.py SOLVER LEAN
"""

from copy import deepcopy
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


common = runpy.run_path(str(Path(__file__).with_name("test_composition.py")))
BASE, ROOT, CASES = (common[k] for k in ("BASE", "ROOT", "CASES"))
c, v = common["c"], common["v"]
invoke, put, rejects = (common[k] for k in ("invoke", "put", "rejects"))
review = v.load("check_composition_handoff")


def question(contract):
    kind, strategy = contract["kind"], contract["strategy"]
    q = c.read(BASE / "composition.json" if kind == "rational_panels" else
               BASE / "composition" / (kind+".json"))
    if strategy=="projected_refutation":
        q = c.read(BASE.parent / "tests/alpha11/IF2-P.request.json")
    q["objective"]["required_rule"] = contract["rule"]
    q["policy"]["allowed_operations"] = contract["requires"]
    q["policy"]["preferred_strategies"] = [strategy]
    s = q["objects"][q["subject"]]
    if kind == "indexed_couple" and strategy in ("whole_limit", "entering", "exiting"):
        left, right = {
            "whole_limit": ([0, -1, 0], [0, 1, 0]),
            "entering": ([2, 1, 0], None),
            "exiting": (None, [-2, -1, 0]),
        }[strategy]
        s["target"] = "colimit" if strategy == "exiting" else "limit"
        s["couple"]["bars"] = [dict(module="Z", domain="N", degree=[0, 0, 0], left=left, right=right)]
    return q


def documents(root):
    return {name: c.read(root / (name+".json"))
            for name in ("handoff", "expectation", "verification", "case-request", "case-expected")
            if (root / (name+".json")).exists()}


def mutations(q, proof, files):
    for field in ("strategy", "rule", "theorem", "scope", "quantifiers", "allowed_assumptions"):
        altered = deepcopy(files)
        altered["handoff"]["contract"][field] = ["foreign"]
        rejects(review.check, q, proof, altered)
    for field in ("source_sha256", "checker_sha256", "verification_sha256",
                  "grading", "target", "formal", "hints"):
        altered = deepcopy(files)
        altered["handoff"][field] = "foreign"
        rejects(review.check, q, proof, altered)
    if "case-request" in files:
        for role in ("schedule", "hint"):
            altered = deepcopy(files)
            case = altered["case-request"]
            case["nodes"][-1]["parents"][0]["role"] = role
            altered["handoff"]["case_projection"]["case-request"] = v.digest(case)
            rejects(review.check, q, proof, altered)
        altered = deepcopy(files)
        del altered["case-expected"]
        rejects(review.check, q, proof, altered)
    for field in ("scope", "allowed_assumptions", "quantifiers"):
        altered = deepcopy(q)
        altered["objective"][field] = ["changed"]
        rejects(review.check, altered, dict(proof, request_sha256=v.digest(altered)), files)
    altered = deepcopy(proof)
    altered["candidate"]["nodes"][-1]["parents"][0]["role"] = "hint"
    forged = dict(files, handoff=dict(files["handoff"], proof_sha256=v.digest(altered)))
    rejects(review.check, q, altered, forged)
    altered = deepcopy(files)
    altered["verification"]["formal"] = True
    altered["handoff"]["verification_sha256"] = v.digest(altered["verification"])
    rejects(review.check, q, proof, altered)
    if "couple" in q["objects"][q["subject"]]:
        for field in ("target", "grading"):
            altered = deepcopy(q)
            s = altered["objects"][q["subject"]]
            if field == "target":
                s["target"] = "limit" if s["target"] == "colimit" else "colimit"
            else:
                s["couple"]["grading"] = "homological"
            rebound = dict(proof, request_sha256=v.digest(altered), subject_sha256=v.digest(s))
            rejects(review.check, altered, rebound, files)


def roundtrip(tmp, solver, lean, out=None):
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from interface_observations import Observations
    observations = Observations("registry", 49)
    index = invoke("contracts")
    assert index == review.contracts()
    routes = index["routes"]
    assert {review.identity(row) for row in routes} == {review.identity(r) for r in v.REGISTRY["rules"]}
    assert len(routes) == 49
    assert len({r["kind"] for r in routes}) == 42
    assert len({r["rule"] for r in routes}) == 46
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    exported = set()
    for i, contract in enumerate(routes):
        q = question(contract)
        path, dest = put(tmp / f"{i}.json", q), tmp / str(i)
        formal = q["objective"].get("formal", False)
        child = contract["kind"] in ("lag_tail", "integral_moment_lift")
        flags = ["--lean", lean] if formal or child else []
        expected = invoke("expect", "--request", path, "--rule", contract["rule"],
                          "--strategy", contract["strategy"])
        expected_path = put(tmp / f"{i}.expected", expected)
        receipt = invoke("solve", "--request", path, "--solver", solver, "--out", dest, *flags)
        assert receipt.get("objective_met") is (contract["strategy"] != "projected_refutation"), (contract, receipt)
        proof = c.read(dest/"proof.json")
        files = documents(dest)
        manifest = files["handoff"]
        assert manifest["contract"] == contract and manifest["formal"] is formal
        assert manifest["hints"] == [contract["strategy"]] and files["expectation"] == expected
        check = ["check", "--request", path, "--proof", dest/"proof.json", "--expect", expected_path,
                 "--handoff", dest/"handoff.json"]
        assert invoke(*check, *flags) == receipt
        if flags:
            rejects(invoke, *check)
            if formal:
                rejects(review.check, q, dict(proof, formal_receipt=None), files)
            else:
                assert receipt["formal"] is False and child
                rejects(review.check, q, proof, files)
        elif contract["strategy"] in ("joint", "whole_limit", "crossing"):
            mutations(q, proof, files)
        if contract["case_eligible"]:
            exported.add(review.identity(contract))
            assert files["case-request"]["max_work"] == files["case-expected"]["max_work"] == q["limits"]["replay_work"]
            args = ["--expect", dest/"case-expected.json"]
            report = invoke("handoff", "--request", dest/"case-request.json", *args,
                            "--source-revision", revision, "--out", dest/"case", script=CASES)
            assert report["objectives"]["complete"]
            invoke("check", "--case", dest/"case", *args, "--require-objectives", script=CASES)
        else:
            assert not ({"case-request", "case-expected"} & files.keys())
        if contract["kind"] == "weil_export":
            assert [n["id"] for n in manifest["nodes"]] == ["source", "bracket", "matrix", "root"]
            assert manifest["nodes"][2]["parents"][0]["id"] == "bracket"
            disconnected = deepcopy(proof)
            disconnected["candidate"]["nodes"][2]["parents"] = []
            rejects(review.check, q, disconnected, files)
        if contract["strategy"] == "joint":
            # A changed budget or missing independent budget stops before packaging.
            for other in (None, True, q["limits"]["replay_work"] - 1):
                budget = deepcopy(files["case-expected"])
                if other is None:
                    budget.pop("max_work")
                else:
                    budget["max_work"] = other
                pin = put(tmp / "budget.json", budget)
                rejects(lambda: invoke("handoff", "--request", dest/"case-request.json", "--expect", pin,
                        "--source-revision", revision, "--out", tmp/"invalid", script=CASES))
                assert not (tmp/"invalid").exists()
            # A proof from another producer, including MCP, needs no solver for export.
            clone = tmp / "copied"
            assert invoke("handoff", "--request", path, "--proof", dest/"proof.json", "--out", clone) == receipt
            assert documents(clone) == files and c.read(clone/"proof.json") == proof
            put(dest/"request.json", dict(q, subject="other"))
            rejects(invoke, *check)
            put(dest/"request.json", q)
            changed = deepcopy(files["case-request"])
            changed["nodes"][-1]["objective"]["allowed_assumptions"] = ["unchecked"]
            put(dest/"case-request.json", changed)
            rejects(invoke, *check)
        observations.record("/".join(review.identity(contract)), "plan_then_review",
                            "forced_identity_or_explicit_missing_premise", q, receipt,
                            contract_sha256=v.digest(contract), proof_sha256=v.digest(proof),
                            objective_met=receipt["objective_met"], formal=formal, formal_child=child,
                            case_export=contract["case_eligible"])
        print("PASS", *review.identity(contract), flush=True)
    assert exported == review.CASES and len(exported) == 6
    observations.finish(out)
    print(f"PASS {len(routes)} original proofs, {len(exported)} scoped research-case projections")


def negative():
    q = c.read(BASE/"composition.json")
    q["objects"]["panels"]["rows"][1].update(coefficients=["1", "1"], rhs="2")
    result = c.solve(q, c.backend(sys.argv[1]))
    assert result["status"] == "checked" and not result["objective_met"]
    files = review.documents(q, result["proof"], result["verification"])
    assert files["handoff"]["case_projection"] == {}
    assert not ({"case-request", "case-expected"} & files.keys())
    assert review.check(q, result["proof"], files) == result["verification"]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver")
    parser.add_argument("lean")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        roundtrip(Path(work), args.solver, args.lean, args.out)
    negative()
