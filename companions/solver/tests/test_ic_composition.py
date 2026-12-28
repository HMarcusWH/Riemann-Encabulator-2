"""Offline integral composition checks. Pass paths to encabulator-solver and Lean."""
from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[3]
SPEC = spec_from_file_location("composition", ROOT / "companions/discovery/composition.py")
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
v = c.v
KINDS = ("presented_map", "integral_tower", "causal_complex")


def example(kind):
    return c.read(ROOT / "companions/solver/examples/composition" / (kind + ".json"))


def subject(req):
    return req["objects"][req["subject"]]


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def rejects(error, call, *args, contains="", **kwargs):
    try:
        call(*args, **kwargs)
    except error as exc:
        require("panicked" not in str(exc) and contains in str(exc), str(exc))
    else:
        raise AssertionError(f"{call.__name__} should have raised {error.__name__}")


def checked(req, native, expected="certified", lean=None):
    """Check all three views of the same proof, keeping arithmetic and formal status separate."""
    answer = c.solve(req, native, lean=lean)
    require(answer["status"] == "checked" and not answer["missing"], answer["missing"])
    proof = answer["proof"]
    candidate = proof["candidate"]
    claim = candidate["nodes"][-1]["evidence"]
    report = v.check(req, proof, lean=lean)
    require(report == answer["verification"] and report["status"] == "verified", report)
    require(report["request_sha256"] == v.digest(req) and report["proof_sha256"] == v.digest(proof),
            "receipt binding")
    require(report["scope"] == req["objective"]["scope"] and report["assumptions"] == [], report)
    require(report["conclusion"] == claim and claim["status"] == expected, claim)
    require(answer["objective_met"] is report["objective_met"] is (expected == "certified"), claim)
    replay = native("composition", "check", dict(request=req, candidate=candidate))
    require(replay["status"] == "checked" and replay["conclusion"] == claim, replay)
    require(replay["formal"] is False and
            replay["requires_lean"] is report["formal"] is req["objective"]["formal"], replay)
    return proof, claim


def reject_resealed(req, native, proof):
    """Update every transitive parent receipt so stale digests cannot explain rejection."""
    pins = {}
    candidate = proof["candidate"]
    for node in candidate["nodes"]:
        for edge in node["parents"]:
            edge["receipt_sha256"] = pins[edge["id"]]
        pins[node["id"]] = v.digest(node)
    rejects(ValueError, v.check, req, proof)
    rejects(RuntimeError, native, "composition", "check", dict(request=req, candidate=candidate))


def examples(native):
    for kind in KINDS:
        req = example(kind)
        plan = c.plan(req, native)
        choice, = plan["alternatives"]
        graph = c.expectations(req, choice)
        proof, claim = checked(req, native)
        require(not plan["missing"] and graph["checker_sha256"] == proof["checker_sha256"], kind)
        nodes = proof["candidate"]["nodes"]
        require([node["id"] for node in nodes] == ["local", "residual", "root"], kind)
        require({node["id"]: node["goal_sha256"] for node in nodes} == graph["goals"], kind)
        bad = deepcopy(proof)
        local = bad["candidate"]["nodes"][0]["evidence"]
        if kind == "presented_map":
            require(claim["member"] and claim["image_index"] == "2" and
                    claim["retained_columns"] == [0, 1] and claim["kernel"]["torsion"] == ["6"]
                    and claim["section_status"] == "not_surjective", claim)
            local["response"]["solution"][0] = "2"
        elif kind == "integral_tower":
            require(claim["derived_zero"] and claim["limit_order"] == "3" and
                    claim["stable_after_periods"] == 2 and local["image_divisors"] == ["1", "2", "4"],
                    claim)
            local["product"] = "3"
        else:
            require(claim["compression"] and claim["convergence"] == dict(
                delay=1, smith=["2"], kernel_free=0, cokernel_free=0, torsion=["2"], head_free=1,
                complete=True, re_zero=True, w_zero=True, strong=True), claim)
            local["adj"][0][0][0] = "0"
        reject_resealed(req, native, bad)
        bad = deepcopy(proof)
        bad["candidate"]["nodes"][-1]["parents"].pop()
        reject_resealed(req, native, bad)
        bad = deepcopy(proof)
        bad["candidate"]["nodes"][-1]["evidence"]["status"] = "unknown"
        reject_resealed(req, native, bad)
        rejects(ValueError, v.check, req, dict(proof, checker_sha256="0" * 64))

    req = example("presented_map")
    subject(req)["rhs"] = ["1", "2"]
    _, claim = checked(req, native, "obstructed")
    require(claim["member"] is False, claim)

    req = example("causal_complex")
    subject(req)["assembly"] = "direct_sum"
    # C=A gives a polynomial projection onto the repeated torsion of 2z.
    proof, claim = checked(req, native, "obstructed")
    require(claim["pivot_obstruction"] == "infinite_inverse" and not claim["compression"], claim)
    require(claim["obstruction"] == "incomplete_target" and claim["convergence"] is None, claim)
    require(claim["projected_target"]["torsion"] == ["2"], claim)
    for field in ("correction", "residual"):
        bad = deepcopy(proof)
        bad["candidate"]["nodes"][1]["evidence"]["projection"][field][0][0][0] = "5"
        reject_resealed(req, native, bad)
    subject(req)["objective"] = "compression"
    _, claim = checked(req, native, "obstructed")
    require(claim["obstruction"] == "infinite_inverse" and "projected_target" not in claim, claim)
    subject(req)["objective"] = "strong"
    subject(req)["bands"][1][1][0] = "0"
    _, claim = checked(req, native, "unknown")
    require(claim["obstruction"] == "infinite_inverse" and not claim["compression"], claim)
    req = example("causal_complex")
    subject(req)["bands"][1][1][0] = "0"
    _, claim = checked(req, native, "unknown")
    require(claim["compression"], claim)


def cyclic_oracle(modulus, period):
    """Enumerate finite image subgroups directly, without using the solver's gcd recurrence."""
    image = set(range(modulus))
    strict = 0
    while True:
        smaller = image
        for multiplier in period:
            smaller = {(multiplier * x) % modulus for x in smaller}
        if smaller == image:
            return strict, str(len(image))
        require(smaller < image, "descending subgroup chain")
        strict += 1
        image = smaller


def tower_grid(native):
    moduli = [0, 2, 4, 6, 9, 12, 25]
    periods = [[0], [1], [-1], [2, 1], [-2, 3], [3, 0], [-3, 1], [2, 2]]
    for modulus, period in product(moduli, periods):
        req = example("integral_tower")
        subject(req).update(modulus=str(modulus), period=list(map(str, period)))
        p = prod(period)
        if modulus:
            steps, order = cyclic_oracle(modulus, period)
        elif p == 0:
            steps, order = 1, "1"
        elif abs(p) == 1:
            steps, order = 0, "0"  # Free rank one.
        else:
            steps, order = None, "1"
        ml = steps is not None
        status = "certified" if ml else "obstructed"
        proof, claim = checked(req, native, status)
        require(claim == dict(status=status, mittag_leffler=ml, stable_after_periods=steps,
                              limit_order=order, derived_zero=ml), (modulus, period, claim))
        residual = proof["candidate"]["nodes"][1]["evidence"]
        # On the free nonunit tower the alternating defect would force (1-p²)x = 1.
        obstruction = None if ml else dict(difference=["1", "0"], coefficient=str(1 - p*p))
        require(residual["nonzero_class"] == obstruction, (modulus, period, residual))
        if not ml:
            residual["nonzero_class"] = None
            reject_resealed(req, native, proof)
    return len(moduli) * len(periods)


def opened(req, native, reason, lean=None):
    result = c.solve(req, native, lean=lean)
    require(result["status"] == "open" and result["missing"] == [reason], (reason, result["missing"]))
    require(result["objective_met"] is False and result["proof"] is None and
            result["verification"] is None, reason)


def guards(native, lean):
    for kind in KINDS:
        req = example(kind)
        op = req["policy"]["allowed_operations"].pop()
        opened(req, native, op)
        req = example(kind)
        req["objective"]["formal"] = True
        opened(req, native, "formal_instance", lean)
    for field, cap, reason in [
        ("max_attempts", 1, "max_attempts"), ("max_nodes", 2, "max_nodes"),
        ("max_depth", 2, "max_depth"), ("construct_work", 128, "budget"),
        ("max_bits", 128, "budget"), ("replay_work", 1, "replay_work"),
    ]:
        req = example("integral_tower")
        req["limits"][field] = cap
        opened(req, native, reason)
    for field, cap in [("replay_work", 32768), ("max_result_bytes", 512)]:
        req = example("integral_tower")
        req["limits"][field] = cap
        rejects(OverflowError, c.solve, req, native)
    for field, value in [("modulus", "1"), ("period", []), ("objective", "invented")]:
        req = example("integral_tower")
        subject(req)[field] = value
        rejects(ValueError, c.plan, req, native)
        rejects(RuntimeError, native, "composition", "plan", req)


def formal(native, lean):
    req = example("causal_complex")
    req["objective"]["formal"] = True
    subject(req)["objective"] = "compression"
    opened(req, native, "formal_checker")
    for field, value in [("cells", [[0, 2, 2]]), ("assembly", "direct_sum")]:
        unsupported = deepcopy(req)
        subject(unsupported)[field] = value
        opened(unsupported, native, "formal_instance", lean)
    nonunit = deepcopy(req)
    subject(nonunit)["bands"][0][0][0] = "2"
    opened(nonunit, native, "invertible_pivot", lean)

    proof, claim = checked(req, native, lean=lean)
    receipt = proof["formal_receipt"]
    require(claim["compression"] and receipt["format"] == "encabulator/causal-schur-lean-v1" and
            receipt["declaration"] == "RE2.Compression.CausalInstance.transport" and
            receipt["formal_convergence"] is False and
            "theorem prefix_compatible" in receipt["proof"] and
            receipt["checked"]["Submitted"]["theorems"] > 0, "Lean instance")
    rejects(ValueError, v.check, req, proof)
    bad = deepcopy(proof)
    receipt = bad["formal_receipt"]
    receipt["proof"] += "\n#check True"
    receipt["proof_sha256"] = sha256(receipt["proof"].encode()).hexdigest()
    rejects(ValueError, v.check, req, bad, lean=lean, contains="causal formal receipt")

    # Challenge the generated inverse law directly in Lean, bypassing arithmetic preflight.
    candidate = deepcopy(proof["candidate"])
    candidate["nodes"][0]["evidence"]["adj"][0][0][0] = "0"
    rejects(ValueError, v.load("check_composition_causal").certify, subject(req), candidate,
            lean, contains="Submitted rejected by Lean")


def main(solver, lean):
    native = c.backend(solver)
    examples(native)
    guards(native, lean)
    count = tower_grid(native)
    formal(native, lean)
    print(f"IC composition passed: three rules, {count} tower cases, guards, replay and Lean tamper checks")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
