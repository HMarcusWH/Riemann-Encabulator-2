"""Alternate two trusted checkouts on fixed research workloads. No timing gates."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "qa/integration/tensor-transfer/plan.json"


def load(root, name):
    spec = spec_from_file_location(name, root / f"companions/discovery/{name}.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture():
    plan = json.loads(PLAN.read_bytes())
    node = plan["nodes"][0]
    goal = json.loads((PLAN.parent / node["goal"]["file"]).read_bytes())
    plan["nodes"] = [dict(node, id=f"test{i}", goal=dict(goal, thresholds=[str(i)] * len(goal["thresholds"])))
                     for i in range(32)]
    plan["roots"] = [n["id"] for n in plan["nodes"]]
    return plan


def run(root, work):
    case, tt = load(root, "research_case"), load(root, "tensor_transfer")
    plan = fixture()
    config = work / "plan.json"
    config.write_bytes(case.canonical(plan))
    expected = dict(format=case.EXPECTED, requested=plan["roots"], nodes={
        n["id"]: dict(adapter=n["adapter"], goal_sha256=sha256(case.canonical(n["goal"])).hexdigest(),
                      allowed_assumptions=[]) for n in plan["nodes"]})
    start = perf_counter_ns()
    manifest, _ = case.pack(config, work / "case")
    packed = perf_counter_ns()
    report = case.check_case(work / "case", expected)
    checked = perf_counter_ns()
    if sorted(report["established"]) != sorted(plan["roots"]):
        raise ValueError("the 32 independent goals were not all established")
    # Each checkout must name its own checker. Compare every other field,
    # including the content hashes of all goals, evidence and policies.
    for node in manifest["nodes"]:
        if node.pop("checker_sha256") != case.fingerprint(case.ADAPTERS[node["adapter"]].checkers):
            raise ValueError("checker fingerprint mismatch")
    times = dict(pack_32=packed - start, replay_32=checked - packed)
    for name, thresholds, options in [
        ("tradeoff", ["6", "7"], [["0", "1"], ["1", "0"]]),
        ("last_scenario", ["-11"] * 11 + ["1/7"], [["0"] * 12, ["1/3"] * 11 + ["-1/7"]]),
    ]:
        goal = dict(format=tt.judge.LIFTS, thresholds=thresholds, cells=[options] * 12)
        negative = dict(goal_sha256=tt.judge.digest(goal), choices=None)
        start = perf_counter_ns()
        result = tt.judge.check_lifts(goal, negative)
        times[name] = perf_counter_ns() - start
        if result != dict(status="no_common_lift", assignments=4096):
            raise ValueError((name, result))
    return times, sha256(case.canonical(manifest)).hexdigest()


def effort(root):
    tt = load(root, "tensor_transfer")
    goal = json.loads((ROOT / "companions/discovery/examples/gain-exclusion.json").read_bytes())
    goal["cap_from"] = 10**12
    gain, lift = {}, {}
    tail = tt.propose_gain(goal, gain)
    tt.judge.check_gain(goal, tail)
    forced = dict(format=tt.judge.LIFTS, thresholds=["1/2", "1"],
                  cells=[[["0", "0"], ["-1/24", "0"]]] * 11 + [[["0", "0"]]] * 20 + [[["1", "0"], ["0", "1"]]])
    answer = tt.propose_lifts(forced, lift)
    replay = tt.judge.check_lifts(forced, dict(goal_sha256=tt.judge.digest(forced), choices=None))
    if replay != dict(status="no_common_lift", assignments=4096) or (answer and answer["choices"] is not None):
        raise ValueError("incorrect forced-row replay")
    return dict(trials=gain["count"], start_index=tail["start_index"], visits=lift["count"],
                proposal="open" if answer is None else replay["status"])


def planner_trial(root):
    """Run in a fresh interpreter to isolate each checkout's tool registry."""
    sys.path.insert(0, str(root / "companions/mcp/src"))
    from encabulator_mcp import backends, laws, recurrence_planner

    backends.configure()
    if laws.ROOT.resolve() != root:
        raise ValueError("the active planner is outside the chosen source tree")
    key = "9cdeeeb393ddcdd0a48b70b8"
    source, taps, _, _ = laws._generation("08", key)
    recipe = dict(id=key, model=source[key], taps=taps[key], transform="support")
    models, references, _, _ = laws._generation("final", None)
    start = perf_counter_ns()
    rows = {k: recurrence_planner.native_plan_recurrence(v, 16, 32, source=recipe, fit_budget=32, compare=True)
            for k, v in models.items()}
    elapsed = perf_counter_ns() - start
    if len(rows) != 50 or any(v["comparison"]["outcome"] != "both" or v["taps"] != references[k]
                              for k, v in rows.items()):
        raise ValueError("planner or direct recurrence mismatch")
    return elapsed, sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def measure(roots, pairs, planner):
    samples, identity, reports = {}, None, None
    for root in roots:
        subprocess.run(["git", "-C", root, "diff", "--quiet", "HEAD"], check=True)
    for i in range(pairs + 1):
        times = [None, None]
        for j in (i % 2, 1 - i % 2):
            with TemporaryDirectory() as work:
                times[j], digest = run(roots[j], Path(work))
            if identity is not None and digest != identity:
                raise ValueError("case manifest changed across trials")
            identity = digest
            if planner:
                command = [sys.executable, "-IB", __file__, "--planner-trial", str(roots[j])]
                env = dict(os.environ, ENCABULATOR_SOURCE=str(roots[j]))
                times[j]["planner_50"], digest = json.loads(subprocess.check_output(command, env=env))
                if reports is not None and digest != reports:
                    raise ValueError("recurrence reports changed across trials")
                reports = digest
        if i:
            for name in times[0]:
                samples.setdefault(name, []).append([row[name] for row in times])
    revisions = [subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD^{tree}"], text=True).strip()
                 for root in roots]
    return dict(python=platform.python_version(), system=platform.system(), machine=platform.machine(),
                order=["baseline", "candidate"], trees=revisions, manifest_without_checker_pins_sha256=identity,
                planner_reports_sha256=reports, effort=[effort(root) for root in roots], samples_ns=samples,
                medians_ms={name: [round(median(series) / 1e6, 3) for series in zip(*values)]
                            for name, values in samples.items()})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--planner-trial"]:
        print(json.dumps(planner_trial(Path(sys.argv[2]))))
        sys.exit(0)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--pairs", type=int, default=6)
    parser.add_argument("--planner", action="store_true", help="also use the MCP dependencies and native bridge")
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error("at least one measured pair required")
    print(json.dumps(measure([args.baseline.resolve(), ROOT], args.pairs, args.planner), indent=2))
