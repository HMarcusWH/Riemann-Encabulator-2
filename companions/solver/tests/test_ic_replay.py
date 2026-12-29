"""Differential replay tests and offline measurements for the integral providers.

python -IB companions/solver/tests/test_ic_replay.py /path/to/encabulator-solver [old-binary]
"""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT/"companions/solver/examples/composition"
SPEC = spec_from_file_location("integral_replay", ROOT/"companions/discovery/integral_replay.py")
ic = module_from_spec(SPEC)
SPEC.loader.exec_module(ic)
c, v = ic.c, ic.v


def need(test, message):
    if not test:
        raise AssertionError(message)


def reject(call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except (ValueError, RuntimeError) as err:
        need("panicked" not in str(err), err)
        return
    raise AssertionError("an invalid change was accepted")


def sample(kind):
    request = c.read(EXAMPLES/(kind+".json"))
    return request["objects"][request["subject"]]


def causal(matrix):
    n = len(matrix)
    return dict(kind="causal_complex", objective="strong", assembly="product",
                cells=[[0, n, n]], bands=[matrix])


def late_pivot():
    # The only unit minor is the full cycle, det = 5264 - 5265.
    matrix = [["0"]*6 for _ in range(6)]
    for i, (a, b) in enumerate(zip([2, 2, 2, 2, 7, 47], [3, 3, 3, 3, 5, 13])):
        matrix[i][i] = str(a)
        matrix[i][(i+1) % 6] = str(b)
    return causal(matrix)


def check_modes(binary):
    for kind in v.IC:
        s = sample(kind)
        cert = ic.canonical(s, binary)
        canonical = ic.review(s, cert, "canonical", solver=binary)
        alternate = ic.review(s, cert, "mathematical")
        need(canonical["conclusion"] == alternate["conclusion"] == cert["conclusion"], kind)
        need(canonical != alternate and alternate["formal"] is False, kind)
        bad = deepcopy(cert)
        changed = deepcopy(s)
        if kind == "causal_complex":
            changed["bands"][0][0][0] = "-1"
            bad["conclusion"]["convergence"]["torsion"] = ["3"]
            reject(ic.review, dict(s, assembly="direct_sum"), cert, "mathematical")
            reject(ic.review, dict(s, objective="wrong_target"), cert, "mathematical")
        elif kind == "integral_tower":
            changed["period"][0] = "-2"
            bad["witness"]["image_divisors"] = []
        elif kind == "presented_map":
            changed["rhs"][1] = "4"
            bad["conclusion"]["kernel"]["torsion"] = ["3"]
        elif kind == "k_calculation":
            changed["goal"]["matrix"][0][0] = "2"
            bad["conclusion"]["higher_comparison"] = True
        elif kind == "graded_adapter":
            changed["radius"]["base"] = 3
            bad["conclusion"]["strong_convergence"] = False
        else:
            raise AssertionError(f"missing replay controls for {kind}")
        for mode, flags in (("canonical", {"solver":binary}), ("mathematical", {})):
            reject(ic.review, changed, cert, mode, **flags)
            reject(ic.review, s, bad, mode, **flags)

    s = causal([["1", "0"], ["0", "1"]])
    other = ic.canonical(s, binary)
    need(other["witness"]["selected"] == [0, 0], "first pivot")
    for item in other.values():
        item["selected"] = [1, 1]
    # The second coordinate is also a unit. Only the opt-in v2 equivalence
    # accepts it. The canonical v1 candidate and independent checker reject.
    reject(ic.review, s, other, "canonical", solver=binary)
    reject(v.load("check_ic").check, s, other)
    receipt = ic.review(s, other, "mathematical")
    need(receipt["conclusion"]["selected"] == [1, 1], "alternative pivot")
    q = c.read(EXAMPLES/"causal_complex.json")
    q["objects"]["subject"] = s
    native = c.backend(binary)
    candidate = native("composition", "solve", q)["candidate"]
    candidate["nodes"][0]["evidence"]["selected"] = [1, 1]
    candidate["nodes"][2]["evidence"]["selected"] = [1, 1]
    pins = {}
    for node in candidate["nodes"]:
        for edge in node["parents"]:
            edge["receipt_sha256"] = pins[edge["id"]]
        pins[node["id"]] = v.digest(node)
    reject(native, "composition", "check", dict(request=q, candidate=candidate))
    for pick in (None, [-1, 1], [True, 1], [1, 2], [1, 0],
                 dict(rows=[0, 0], columns=[0, 1]), dict(rows=[0, 1], columns=[1, 0])):
        bad = deepcopy(other)
        for obj in bad.values():
            obj["selected"] = pick
        reject(ic.review, s, bad, "mathematical")
    no_pivot = causal([["2", "0"], ["0", "2"]])
    unknown = ic.canonical(no_pivot, binary)
    need(ic.review(no_pivot, unknown, "canonical", solver=binary)["conclusion"]["status"] == "unknown",
         "unknown must stay unknown")
    reject(ic.review, no_pivot, unknown, "mathematical")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        for name, value in (("s", s), ("cert", other), ("expect", receipt)):
            (path/name).write_bytes(v.raw(value))
        args = [sys.executable, "-IB", ic.__file__, "--subject", path/"s", "--certificate", path/"cert",
                "--expect", path/"expect", "--equivalence", "mathematical"]
        need(json.loads(subprocess.check_output(args)) == receipt, "CLI receipt")
        (path/"s").write_bytes(v.raw(dict(s, assembly="completion")))
        need(subprocess.run(args, capture_output=True).returncode != 0, "source pin changed")


def timed(function, *args, **kwargs):
    samples = []
    for _ in range(5):
        start = perf_counter_ns()
        value = function(*args, **kwargs)
        samples.append((perf_counter_ns()-start)/1e6)
    return value, round(median(samples), 3)


def profile(binary, old=None):
    s = late_pivot()
    api = v.load("check_ic")
    cert, cold = timed(ic.canonical, s, binary)
    result = dict(native_solve=cold)
    if old:
        original, result["before_native_solve"] = timed(ic.canonical, s, old)
        need(original == cert, "changed v1 late pivot")
        # No scalar or block unit. Exercise the full 7 x 7 search.
        dense = causal([[str(2*(1+i*i+j+j*j*i)) for j in range(7)] for i in range(7)])
        dense["cells"] = [[0, 6, 6], [0, 1, 1]]
        a, result["before_dense"] = timed(ic.canonical, dense, old)
        b, result["dense"] = timed(ic.canonical, dense, binary)
        need(a == b and a["conclusion"]["status"] == "unknown", "changed v1 empty search")
    with patch.object(api, "automatic_pivot", wraps=api.automatic_pivot) as search:
        claim, result["v1_independent"] = timed(api.check, s, cert)
        need(search.call_count == 5, "v1 requires canonical selection")
        search.reset_mock()
        direct, result["v2_direct"] = timed(ic.review, s, cert, "mathematical")
        need(search.call_count == 0 and direct["conclusion"] == claim, "v2 direct witness")
    req = c.read(EXAMPLES/"causal_complex.json")
    req["objects"]["subject"] = s
    native = c.backend(binary)
    full, result["compose"] = timed(native, "composition", "solve", req)
    verified, result["replay"] = timed(native, "composition", "check",
                                       dict(request=req, candidate=full["candidate"]))
    small = deepcopy(req)
    small["limits"]["max_attempts"] = 2
    saved = native("composition", "solve", small)["checkpoint"]
    resumed, result["resume"] = timed(native, "composition", "continue", dict(request=req, checkpoint=saved))
    need(verified["conclusion"] == claim and resumed["candidate"] == full["candidate"]
         and resumed["work"] == full["work"], "resume changed canonical replay")
    try:
        import resource
        scale = 1024 if sys.platform == "darwin" else 1
        peak = dict(driver=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//scale,
                    child=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//scale)
    except ImportError:
        peak = None
    return dict(median_ms=result, peak_kib=peak, native_work=full["work"],
                native_replay=verified["replay_work"], independent_pivot_searches=dict(v1=1, v2_direct=0))


if __name__ == "__main__":
    solver = Path(sys.argv[1]).resolve()
    check_modes(solver)
    print(json.dumps(profile(solver, Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None),
                     sort_keys=True))
