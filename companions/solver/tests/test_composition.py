"""Exercise request binding, interruption, proof export and independent replay."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT/"companions/solver/examples"
SCRIPT = ROOT/"companions/discovery/composition.py"
CASES = SCRIPT.with_name("research_case.py")
SPEC = spec_from_file_location("composition", SCRIPT)
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
v = c.v
if not __debug__:
    raise RuntimeError("Enable assertions for qualification")


def rejects(func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError):
        return
    raise AssertionError("an invalid change was accepted")


def invoke(*args, script=SCRIPT):
    env = {k: val for k, val in os.environ.items() if not k.startswith("ENCABULATOR_")}
    if "ENCABULATOR_LEAN_DIAGNOSTICS" in os.environ:
        env["ENCABULATOR_LEAN_DIAGNOSTICS"] = os.environ["ENCABULATOR_LEAN_DIAGNOSTICS"]
    p = subprocess.run([sys.executable, "-IB", script, *args], env=env, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode())
    return json.loads(p.stdout)


def put(path, obj):
    path.write_bytes(v.raw(obj))
    return path


def detached_plans(native):
    q = c.read(BASE/"composition/integral_schur.json")
    proof = c.solve(q, native)["proof"]
    plan = c.plan(q, native)
    choice = plan["alternatives"][0]
    choice["slots"][-1]["parents"].clear()
    forged = deepcopy(proof)
    forged["candidate"]["nodes"][-1]["parents"].clear()
    forged.update(registry_sha256=v.digest(v.REGISTRY),
                  plan_sha256=v.digest(v.options(q, v.validate(q))[0]))
    rejects(v.check, q, forged)
    assert v.check(q, proof)["objective_met"]
    # An edited derived goal must not redirect a future source binding.
    for kind in ("filtered_family", "indexed_couple", "integral_schur", "dual_action"):
        req = c.read(BASE/("composition/"+kind+".json"))
        original = v.digest(req)
        s = v.validate(req)
        goals = v.questions(req, s, v.options(req, s)[0])
        if kind == "integral_schur":
            goals["root"]["source"]["weights"].clear()
        elif kind == "dual_action":
            goals["root"]["objective"]["quantifiers"].clear()
        else:
            goals["root"]["data"]["couple"]["bars"].clear()
        assert v.digest(req) == original and v.digest(v.REGISTRY) == plan["registry_sha256"]
    print("PASS edited plans and projections cannot alter the accepted proof graph")


def integrity(native):
    q = c.read(BASE/"composition.json")
    result = c.solve(q, native)
    assert result["objective_met"] and result["trace"][0]["event"] == "rebind"
    proof = result["proof"]
    assert c.history(q, proof) == ["joint"]
    nodes = proof["candidate"]["nodes"]
    assert len(nodes) == 3 and all(
        n["evidence"]["leaf"]["certificate"]["solution"] == [[1,"1"]] for n in nodes)
    # A true first row with a different witness and a resealed child.
    changed = deepcopy(proof)
    bad = changed["candidate"]["nodes"]
    bad[0]["evidence"]["leaf"]["certificate"]["solution"] = [[0,"1"]]
    bad[2]["parents"][0]["receipt_sha256"] = v.digest(bad[0])
    rejects(v.check, q, changed)
    rejects(native, "composition", "check", dict(request=q, candidate=changed["candidate"]))
    for key in ("request_sha256", "checker_sha256", "registry_sha256", "subject_sha256", "plan_sha256"):
        rejects(v.check, q, dict(proof, **{key: "0"*64}))
    for mutation in (nodes[1:], nodes+[nodes[-1]], [nodes[1],nodes[0],nodes[2]],
                     [*nodes[:2],dict(nodes[2], parents=nodes[2]["parents"][::-1])]):
        rejects(v.check, q, dict(proof, candidate=dict(proof["candidate"], nodes=mutation)))
    for role in ("schedule", "hint", "unknown"):
        altered = deepcopy(proof)
        altered["candidate"]["nodes"][2]["parents"][0]["role"] = role
        rejects(v.check, q, altered)
    for name in ("ring", "variables", "rows", "unknown", "quantifiers", "allowed_assumptions",
                 "required_rule", "allow_experimental", "subject"):
        changed = deepcopy(q)
        s, obj = changed["objects"]["panels"], changed["objective"]
        if name == "ring":
            s["ring"] = "Z"
        elif name == "variables":
            s["variables"].reverse()
        elif name == "rows":
            s["rows"].reverse()
        elif name == "unknown":
            s["producer"] = "unregistered"
        elif name == "quantifiers":
            obj["quantifiers"].reverse()
        elif name == "allowed_assumptions":
            obj[name] = ["suppose"]
        elif name == "required_rule":
            obj[name] = "q_sparse"
        elif name == "allow_experimental":
            changed["policy"][name] = True
        else:
            changed["objects"]["extra"] = s
        resealed = dict(proof, request_sha256=v.digest(changed), subject_sha256=v.digest(s))
        rejects(v.check, changed, resealed)
        if name not in ("required_rule","variables","rows"):
            rejects(native, "composition", "plan", changed)
    # The complete system can refute the requested existence. A mandated
    # positive tuple cannot use that refutation to close the route.
    no = deepcopy(q)
    no["objects"]["panels"]["rows"][1].update(coefficients=["1","1"], rhs="2")
    failed = c.solve(no, native)
    assert failed["status"] == "checked" and not failed["objective_met"]
    assert failed["verification"]["conclusion"]["member"] is False
    assert [r["event"] for r in failed["trace"]] == ["blocked","reuse","selected"]
    rejects(c.history, no, failed["proof"])
    no["objective"]["required_rule"] = "same_coefficients_v1"
    assert c.solve(no, native)["status"] == "open"
    for field in ("replay_work", "construct_work"):
        tiny = dict(q, limits=dict(q["limits"], **{field: 1}))
        assert c.solve(tiny, native)["proof"] is None
    rejects(c.decode, b'{"a":1,"a":2}')
    rejects(c.decode, b'{"a":0.0}')
    print("PASS rational tuple, resealed witness, bindings, policy, budget and separator controls")


def recovery(tmp, solver):
    q = c.read(BASE/"composition.json")
    first = tmp/"first"
    origin = tmp/"in.json"
    previous = None
    for attempts in (1, 3, 4):
        q["limits"]["max_attempts"] = attempts
        put(origin, q)
        target = tmp/str(attempts)
        mode = ["resume", "--case", previous, "--receipt", first] if previous else ["solve"]
        receipt = invoke(*mode, "--request", origin, "--solver", solver, "--out", target)
        if attempts < 4:
            assert receipt["status"] == "open" and not (target/"proof.json").exists()
            put(first, receipt)
            checkpoint = c.read(target/"checkpoint.json")
            assert len(checkpoint["leaves"]) == attempts
            changed = deepcopy(checkpoint)
            changed["work"]["attempts"] = 0
            put(target/"checkpoint.json", changed)
            rejects(c.resume, target, receipt, q)
            put(target/"checkpoint.json", checkpoint)
            redirects = deepcopy(q)
            redirects["objects"]["panels"]["variables"].reverse()
            rejects(c.resume, target, receipt, redirects)
        else:
            assert receipt["objective_met"]
            assert c.read(target/"proof.json") == c.solve(q,c.backend(solver))["proof"]
        previous = target
    print("PASS interrupted before and after finding the global binding, independent receipt and portable resume")


def deliver(tmp, solver, lean):
    cases = [BASE/"composition.json", *sorted((BASE/"composition").glob("*.json"))]
    for path in cases:
        req = c.read(path)
        root = tmp/path.stem
        formal = req["objective"].get("formal")
        child = req["objects"][req["subject"]]["kind"] in ("lag_tail", "integral_moment_lift")
        flags = ["--lean", lean] if formal or child else []
        if child:
            opened = invoke("solve", "--request", path, "--solver", solver, "--out", tmp/(path.stem+"-missing"))
            assert opened["status"]=="open" and opened["missing"]==["formal_child"]
        receipt = invoke("solve", "--request", path, "--solver", solver, "--out", root, *flags)
        assert receipt["objective_met"] and receipt["formal"] == bool(formal), receipt
        proof = c.read(root/"proof.json")
        choice = proof["candidate"]
        expect = invoke("expect", "--request", path, "--rule", choice["rule"], "--strategy", choice["strategy"])
        assert expect == c.read(root/"expectation.json")
        # Fresh process, no native tool path or producer required.
        check = ["check", "--request", path, "--proof", root/"proof.json", "--expect", root/"expectation.json"]
        assert invoke(*check, *flags) == receipt
        if formal or child:
            rejects(invoke, *check)
        if formal:
            bad = deepcopy(proof)
            formal_record = bad["formal_receipt"]
            if "proof" in formal_record:
                formal_record["proof"] += "\n#check True"
            else:
                # The simultaneous and source translators regenerate their proof.
                # Alter the binding while keeping the digest well formed.
                key = "proof_sha256" if "proof_sha256" in formal_record else "declaration"
                assert key in formal_record
                formal_record[key] = ("0" * 64 if key == "proof_sha256" else "RE2.Foreign.other")
            assert bad != proof
            try:
                v.check(req, bad, lean=lean)
            except ValueError:
                pass
            else:
                raise AssertionError(f"altered formal receipt accepted for {path.name}")
        else:
            bad = deepcopy(proof)
            bad["candidate"]["nodes"][-1]["evidence"]["extra"] = True
            rejects(v.check, req, bad, lean=lean if child else None)
        if (root/"case-request.json").exists():
            args = ["--expect", root/"case-expected.json"]
            revision = subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip()
            report = invoke("handoff", "--request", root/"case-request.json", *args,
                            "--source-revision", revision, "--out", root/"case", script=CASES)
            assert report["objectives"]["complete"]
            invoke("check", "--case", root/"case", *args, "--require-objectives", script=CASES)
        print("PASS", path.stem, choice["rule"], receipt["proof_sha256"], flush=True)


if __name__ == "__main__":
    detached_plans(c.backend(sys.argv[1]))
    integrity(c.backend(sys.argv[1]))
    with tempfile.TemporaryDirectory() as work:
        recovery(Path(work), sys.argv[1])
        deliver(Path(work), *sys.argv[1:])
